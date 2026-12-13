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
BUILD_ARGS=(
    --build-arg "USER_ID=${DOCKER_USER_ID:-1000}"
    --build-arg "GROUP_ID=${DOCKER_GROUP_ID:-1000}"
    --build-arg "DOCKER_USER=${DOCKER_USER:-acore}"
)

echo -e "${CYAN}=== Zeppelin Docker Build ===${NC}"
echo -e "Zeppelin-Core: ${ZEPPELIN_CORE}"
echo -e "Zeppelin-Craft: ${ZEPPELIN_CRAFT}"
echo -e "Images: ${IMAGES[*]}"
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

# Clean Docker build cache older than 8 hours (keeps recent cache for faster rebuilds)
echo -e "${YELLOW}Cleaning build cache older than 8 hours...${NC}"
docker builder prune -f --filter "until=8h" 2>&1 | tail -1 || true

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
