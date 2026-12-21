#!/bin/bash
#
# Zeppelin Docker Build Script
# Builds the AzerothCore Docker images and tags them as :latest_local (the tag the UNRAID
# container templates run). No Docker Compose needed (ACI-089, 2026-12-12): each image is one
# BuildKit build of a target in apps/docker/Dockerfile, with the same context, args and tags
# docker-compose.yml used.
#
# Usage: ./build.sh                     build every image (AzerothCore + wowchat)
#        ./build.sh worldserver         build only the named image(s)
#        ./build.sh wowchat             only the WoWChat Discord bridge (ACF-246): built from
#                                       Zeppelin-Tools/wowchat (forge zpak tool-wowchat) as
#                                       zeppelin/wowchat:latest_local
#
# Needs BuildKit (the Dockerfile uses RUN --mount for ccache and the .git bind):
#   - `docker buildx` when the plugin is installed, else
#   - DOCKER_BUILDKIT=1 docker build (Docker CLIs older than 23 have BuildKit built in).
# UNRAID keeps root's home in RAM, so a CLI plugin installed under /root/.docker is gone after a
# reboot. To keep buildx, put the docker-buildx binary in Zeppelin-Tools/docker-cli-plugins/; this
# script installs it into /root/.docker/cli-plugins on every run.
#
# Compile (Zeppelin, 2026-12-20, ops build-cost survey): the C++ compile no longer runs inside the
# BuildKit build. build.sh builds the Dockerfile's "toolchain" image, compiles in a plain `docker run`
# with host folders mounted, then builds the runtime images from the result (Dockerfile stage
# "prebuilt", DIST_STAGE=prebuilt). Why: the compile cache and build dir must live outside docker.img
# (Nasus: 125 GB loop file, has overflowed), the old BuildKit ccache mount was wiped by the 8-hour
# builder prune, and the old -j nproc+1 ran outside every container cap.
#   ZEP_CORE_BUILD_JOBS   parallel compile jobs (default 6; ~1.5-2 GB RAM each)
#   ZEP_CORE_BUILD_MEM    memory cap of the compile container (default 10g, plenty for 6 clang jobs; OOM fails the build, not the host)
#   ZEP_CORE_BUILD_CGROUP parent cgroup of the compile container (default /claude when the host has it = Nasus:
#                         the shared Claude pool, soft 16G / hard 18G for all Claude containers plus builds;
#                         "none" = no parent). A `docker run` through the host socket is otherwise OUTSIDE that pool.
#   ZEP_CORE_BUILD_CPUS   cpuset of the compile container (default 1,2,3,13,14,15 with the /claude pool = Nasus'
#                         Docker cores; cores 4-11/16-23 belong to WIN11; "none" = any core)
#   ZEP_CORE_BUILD_CACHE  host folder for ccache/ + build/ (default Zeppelin-Core/var/zep-cache; 5 GB ccache, compressed)
#   ZEP_CORE_COMPILE      host (default) | buildkit (old path: compile inside the BuildKit build, -j capped too;
#                         only the cgroup parent is passed, NO memory cap of its own: unsafe on Nasus)
#   ZEP_IMAGE_SAVE        folder: also `docker save` the built images there (gzip), to ship to another host
# Host-agnostic: run this script on whichever machine has Docker and a Zeppelin-Core checkout; the
# server host then takes the images via ZEP_IMAGE_SAVE + `docker load` (or a registry push).
#
# After the build, recreate the container (a restart keeps the old image): UNRAID Docker tab ->
# ac-worldserver -> Edit -> Apply.
#

set -e
set -o pipefail   # a failed build must not fall through to tagging (tee hid the exit code before)

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Auto-detect paths
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZEPPELIN_CRAFT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ZEPPELIN_CORE="$(cd "$ZEPPELIN_CRAFT/../Zeppelin-Core" && pwd)"
ZEPPELIN_TOOLS="$(cd "$ZEPPELIN_CRAFT/.." && pwd)/Zeppelin-Tools"
LOG="$ZEPPELIN_CORE/build.log"

# image name -> Dockerfile target (as in docker-compose.yml; worldserver first, the others then
# reuse its compiled build stage from the layer cache)
IMAGES=(worldserver authserver db-import client-data tools wowchat)
declare -A TARGETS=([worldserver]=worldserver [authserver]=authserver [db-import]=db-import [client-data]=client-data [tools]=tools [wowchat]=wowchat)

if [ $# -gt 0 ]; then
    for image in "$@"; do
        if [ -z "${TARGETS[$image]}" ]; then
            echo -e "${RED}ERROR: unknown image '$image' (known: ${IMAGES[*]})${NC}"
            exit 1
        fi
    done
    IMAGES=("$@")
fi

# Build args docker-compose.yml passed (its defaults; there is no .env in Zeppelin-Core)
BUILD_JOBS="${ZEP_CORE_BUILD_JOBS:-6}"
BUILD_MEM="${ZEP_CORE_BUILD_MEM:-10g}"
if [ -d /sys/fs/cgroup/claude ]; then POOL_DEFAULT=/claude; CPUS_DEFAULT=1,2,3,13,14,15; else POOL_DEFAULT=none; CPUS_DEFAULT=none; fi
BUILD_CGROUP="${ZEP_CORE_BUILD_CGROUP:-$POOL_DEFAULT}"
BUILD_CPUS="${ZEP_CORE_BUILD_CPUS:-$CPUS_DEFAULT}"
RUN_LIMITS=(--memory "$BUILD_MEM" --memory-swap "$BUILD_MEM")
[ "$BUILD_CGROUP" != "none" ] && RUN_LIMITS+=(--cgroup-parent "$BUILD_CGROUP")
[ "$BUILD_CPUS" != "none" ] && RUN_LIMITS+=(--cpuset-cpus "$BUILD_CPUS")
BUILD_CACHE="${ZEP_CORE_BUILD_CACHE:-$ZEPPELIN_CORE/var/zep-cache}"
COMPILE_MODE="${ZEP_CORE_COMPILE:-host}"
DIST_DIR="$ZEPPELIN_CORE/var/zep-dist"   # must stay inside the build context (.dockerignore re-includes it)
TOOLCHAIN_IMAGE="zeppelin/ac-toolchain:local"
BUILD_ARGS=(
    --build-arg "USER_ID=${DOCKER_USER_ID:-1000}"
    --build-arg "GROUP_ID=${DOCKER_GROUP_ID:-1000}"
    --build-arg "DOCKER_USER=${DOCKER_USER:-acore}"
    --build-arg "CBUILD_JOBS=$BUILD_JOBS"
)
if [ "$COMPILE_MODE" = "host" ]; then
    BUILD_ARGS+=(--build-arg "DIST_STAGE=prebuilt")
elif [ "$COMPILE_MODE" = "buildkit" ]; then
    # RUN steps join the pool when the builder honours --cgroup-parent; there is no memory cap here
    [ "$BUILD_CGROUP" != "none" ] && BUILD_ARGS+=(--cgroup-parent "$BUILD_CGROUP")
    echo -e "${RED}WARNING: ZEP_CORE_COMPILE=buildkit has no memory cap of its own - unsafe on Nasus${NC}"
elif [ "$COMPILE_MODE" != "buildkit" ]; then
    echo -e "${RED}ERROR: ZEP_CORE_COMPILE must be host or buildkit (got '$COMPILE_MODE')${NC}"
    exit 1
fi

echo -e "${CYAN}=== Zeppelin Docker Build ===${NC}"
echo -e "Zeppelin-Core: ${ZEPPELIN_CORE}"
echo -e "Zeppelin-Craft: ${ZEPPELIN_CRAFT}"
echo -e "Images: ${IMAGES[*]}"
echo -e "Compile: $COMPILE_MODE, -j $BUILD_JOBS, limits ${RUN_LIMITS[*]} (host mode), cache $BUILD_CACHE"
echo ""

# Verify Zeppelin-Core exists
if [ ! -f "$ZEPPELIN_CORE/apps/docker/Dockerfile" ]; then
    echo -e "${RED}ERROR: apps/docker/Dockerfile not found in $ZEPPELIN_CORE${NC}"
    exit 1
fi

# Step 0: pick a BuildKit builder
PLUGIN_STORE="$ZEPPELIN_TOOLS/docker-cli-plugins/docker-buildx"
PLUGIN_DIR="${HOME:-/root}/.docker/cli-plugins"
if ! docker buildx version >/dev/null 2>&1 && [ -x "$PLUGIN_STORE" ]; then
    echo -e "${YELLOW}Installing docker-buildx from $PLUGIN_STORE...${NC}"
    mkdir -p "$PLUGIN_DIR"
    cp "$PLUGIN_STORE" "$PLUGIN_DIR/docker-buildx"
    chmod +x "$PLUGIN_DIR/docker-buildx"
fi

if docker buildx version >/dev/null 2>&1; then
    BUILDER=(docker buildx build --load)
    echo -e "Builder: $(docker buildx version)"
else
    BUILDER=(docker build)
    export DOCKER_BUILDKIT=1
    echo -e "Builder: docker build with DOCKER_BUILDKIT=1 (no buildx plugin)"
fi
echo ""

# Step 0b: Clean up dangling images and build cache
echo -e "${YELLOW}Cleaning up dangling images...${NC}"
DANGLING_COUNT=$(docker images -f "dangling=true" -q | wc -l)
if [ "$DANGLING_COUNT" -gt 0 ]; then
    echo -e "  Found $DANGLING_COUNT dangling image(s)"
    docker image prune -f
else
    echo -e "  No dangling images found"
fi

# Clean old acore build layers (images with no tag from previous builds)
echo -e "${YELLOW}Cleaning up orphaned acore images...${NC}"
ORPHANED=$(docker images --format "{{.Repository}}:{{.Tag}} {{.ID}}" | grep "acore/ac-wotlk" | grep "<none>" | awk '{print $2}' || true)
if [ -n "$ORPHANED" ]; then
    echo "$ORPHANED" | xargs -r docker rmi -f 2>/dev/null || true
    echo -e "  Cleaned orphaned acore images"
else
    echo -e "  No orphaned acore images found"
fi

# Clean Docker build cache older than 8 hours (keeps recent cache for faster rebuilds). In host
# compile mode the compile cache is not in Docker's storage, so this only drops old layers; the old
# BuildKit ccache mount (exec.cachemount) is dropped as well, since only the buildkit mode uses it.
echo -e "${YELLOW}Cleaning build cache older than 8 hours...${NC}"
docker builder prune -f --filter "until=8h" 2>&1 | tail -1 || true
if [ "$COMPILE_MODE" = "host" ]; then
    docker builder prune -f --filter "type=exec.cachemount" 2>&1 | tail -1 || true
fi

# Clean orphaned volumes (not attached to any container)
echo -e "${YELLOW}Cleaning orphaned volumes...${NC}"
docker volume prune -f 2>&1 | tail -1 || true

# Leftover :master tags from the old compose-based script
for image in "${IMAGES[@]}"; do
    docker rmi -f "acore/ac-wotlk-$image:master" >/dev/null 2>&1 || true
done
echo ""

# Ensure all .sh files have execute permission (UNRAID/SMB can strip these)
echo -e "${YELLOW}Fixing script permissions...${NC}"
find "$ZEPPELIN_CORE" -name "*.sh" -exec chmod +x {} +

# Step 1: Build each image straight to :latest_local
cd "$ZEPPELIN_CORE"
: > "$LOG"

NEEDS_CORE=0
for image in "${IMAGES[@]}"; do
    case "$image" in worldserver|authserver|db-import|tools) NEEDS_CORE=1 ;; esac
done

# Step 1a (host compile mode): compile once in the toolchain image, cache + build dir on the host
if [ "$COMPILE_MODE" = "host" ] && [ "$NEEDS_CORE" = 1 ]; then
    echo -e "${YELLOW}Building toolchain image $TOOLCHAIN_IMAGE...${NC}" | tee -a "$LOG"
    if ! "${BUILDER[@]}" -f apps/docker/Dockerfile --target toolchain -t "$TOOLCHAIN_IMAGE" . 2>&1 | tee -a "$LOG"; then
        echo -e "${RED}BUILD FAILED: toolchain image (see $LOG)${NC}" | tee -a "$LOG"
        exit 1
    fi
    mkdir -p "$BUILD_CACHE/ccache" "$BUILD_CACHE/build" "$DIST_DIR"
    echo -e "${YELLOW}Compiling AzerothCore (-j $BUILD_JOBS, ${RUN_LIMITS[*]})...${NC}" | tee -a "$LOG"
    # Same cmake line as the Dockerfile's build stage; the sources are mounted read-only.
    if ! docker run --rm "${RUN_LIMITS[@]}" \
        -e CCACHE_DIR=/ccache -e CCACHE_MAXSIZE=5G -e CCACHE_COMPRESS=true -e CCACHE_COMPRESSLEVEL=1 \
        -e CCACHE_SLOPPINESS=pch_defines,time_macros,include_file_mtime -e CCACHE_COMPILERCHECK=content \
        -e CCACHE_CPP2=true -e GIT_DISCOVERY_ACROSS_FILESYSTEM=1 \
        -v "$ZEPPELIN_CORE/CMakeLists.txt:/azerothcore/CMakeLists.txt:ro" \
        -v "$ZEPPELIN_CORE/conf:/azerothcore/conf:ro" \
        -v "$ZEPPELIN_CORE/deps:/azerothcore/deps:ro" \
        -v "$ZEPPELIN_CORE/src:/azerothcore/src:ro" \
        -v "$ZEPPELIN_CORE/modules:/azerothcore/modules:ro" \
        -v "$ZEPPELIN_CORE/.git:/azerothcore/.git:ro" \
        -v "$BUILD_CACHE/ccache:/ccache" \
        -v "$BUILD_CACHE/build:/azerothcore/build" \
        -v "$DIST_DIR:/azerothcore/env/dist" \
        -w /azerothcore/build "$TOOLCHAIN_IMAGE" bash -c '
            set -e
            git config --global --add safe.directory /azerothcore
            cmake /azerothcore -G Ninja \
                -DCMAKE_INSTALL_PREFIX=/azerothcore/env/dist -DAPPS_BUILD=all -DTOOLS_BUILD=all \
                -DSCRIPTS=static -DMODULES=static -DWITH_WARNINGS=ON -DCMAKE_BUILD_TYPE=RelWithDebInfo \
                -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang \
                -DCMAKE_CXX_COMPILER_LAUNCHER=ccache -DCMAKE_C_COMPILER_LAUNCHER=ccache \
                -DBoost_USE_STATIC_LIBS=ON
            cmake --build . --config RelWithDebInfo -j '"$BUILD_JOBS"'
            cmake --install . --config RelWithDebInfo
            ccache -s' 2>&1 | tee -a "$LOG"; then
        echo -e "${RED}BUILD FAILED: compile (see $LOG)${NC}" | tee -a "$LOG"
        exit 1
    fi
fi
for image in "${IMAGES[@]}"; do
    if [ "$image" = "wowchat" ]; then
        # ACF-246: own Dockerfile in its own repo, not the AzerothCore multi-target one
        echo -e "${YELLOW}Building zeppelin/wowchat from $ZEPPELIN_TOOLS/wowchat...${NC}" | tee -a "$LOG"
        if ! "${BUILDER[@]}" -t "zeppelin/wowchat:latest_local" "$ZEPPELIN_TOOLS/wowchat" 2>&1 | tee -a "$LOG"; then
            echo -e "${RED}BUILD FAILED: zeppelin/wowchat (see $LOG)${NC}" | tee -a "$LOG"
            exit 1
        fi
        echo -e "zeppelin/wowchat: Built" | tee -a "$LOG"
        continue
    fi
    echo -e "${YELLOW}Building acore/ac-wotlk-$image (target ${TARGETS[$image]})...${NC}" | tee -a "$LOG"
    if ! "${BUILDER[@]}" \
        -f apps/docker/Dockerfile \
        --target "${TARGETS[$image]}" \
        "${BUILD_ARGS[@]}" \
        -t "acore/ac-wotlk-$image:latest_local" \
        . 2>&1 | tee -a "$LOG"; then
        echo -e "${RED}BUILD FAILED: acore/ac-wotlk-$image (see $LOG)${NC}" | tee -a "$LOG"
        exit 1
    fi
    echo -e "acore/ac-wotlk-$image: Built" | tee -a "$LOG"
done

# Step 1b: optionally export the images for another host (docker load -i <file>)
if [ -n "${ZEP_IMAGE_SAVE:-}" ]; then
    mkdir -p "$ZEP_IMAGE_SAVE"
    for image in "${IMAGES[@]}"; do
        if [ "$image" = "wowchat" ]; then ref="zeppelin/wowchat:latest_local"; else ref="acore/ac-wotlk-$image:latest_local"; fi
        echo -e "${YELLOW}Saving $ref to $ZEP_IMAGE_SAVE...${NC}" | tee -a "$LOG"
        docker save "$ref" | gzip -1 > "$ZEP_IMAGE_SAVE/${ref//[\/:]/_}.tar.gz"
    done
fi

# Step 2: Final cleanup of any dangling images from build
echo -e "${YELLOW}Final cleanup of build artifacts...${NC}"
docker image prune -f >/dev/null 2>&1 || true

echo ""
echo -e "${GREEN}=== Build Complete ===${NC}" | tee -a "$LOG"
echo -e "Build log: $LOG"
echo ""
echo -e "Tagged images:"
for image in "${IMAGES[@]}"; do
    if [ "$image" = "wowchat" ]; then
        echo -e "  - zeppelin/wowchat:latest_local  (UNRAID wowchat template: Repository = zeppelin/wowchat:latest_local)"
    else
        echo -e "  - acore/ac-wotlk-$image:latest_local"
    fi
done
echo ""
echo -e "${CYAN}Next: recreate the container (UNRAID Docker tab -> ac-worldserver -> Edit -> Apply); a restart keeps the old image.${NC}"

echo ""
echo -e "${CYAN}Docker disk usage:${NC}"
docker system df
