/*
 * mmap_query - Standalone navmesh point checker for Zeppelin terrain validator (F-170)
 *
 * Loads AzerothCore mmap files and checks whether world coordinates are on
 * walkable navmesh. Designed to be called from Python via subprocess.
 *
 * Usage:
 *   mmap_query <mmaps_dir>
 *
 * Reads lines from stdin:
 *   <mapId> <x> <y> <z>
 *
 * Outputs one line per input:
 *   <mapId> <x> <y> <z> <ON_MESH|OFF_MESH> <dist> <zDiff> <meshX> <meshY> <meshZ> <slopeAngle>
 *     <rawDist> <rawX> <rawY> <rawZ>
 *
 * mesh* = nearest poly no steeper than 40 deg (widens to 30 yd past cliff faces);
 * raw*  = plain nearest walkable poly within 5 yd, any slope (what a player can stand on).
 *
 * Path mode (ACF-244 rare patrols: AC pathfinds each waypoint leg, and a leg the server cannot path
 * becomes a straight line through the hills):
 *   PATH <mapId> <x1> <y1> <z1> <x2> <y2> <z2>
 *   -> PATH <COMPLETE|PARTIAL|NONE> <n> <x y z> * n      (straight-path corners, WoW coords)
 *
 * Core path mode (ACI-525): the points the worldserver itself walks for that leg. A copy of
 * PathGenerator::BuildPolyPath + FindSmoothPath (74 polys, 74 points, 4 yd steps, a ground/water/magma
 * creature). PATH can say COMPLETE while the core gives up and draws a straight line:
 *   SMOOTH <mapId> <x1> <y1> <z1> <x2> <y2> <z2>
 *   -> SMOOTH <OK|SHORTCUT|NOPATH> <n> <x y z> * n       (z before the core's NormalizePath snap)
 *
 * Send "QUIT" or EOF to exit.
 *
 * Build:
 *   ./build.sh
 */

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <string>
#include <unordered_map>
#include <unordered_set>

#include "DetourNavMesh.h"
#include "DetourNavMeshQuery.h"
#include "DetourCommon.h"
#include "DetourAlloc.h"

// ── Constants from AzerothCore ──────────────────────────────────────────────

#define MMAP_MAGIC   0x4d4d4150  // 'MMAP'
#define MMAP_VERSION 20  // AC f839009e9 (core sync 2026-10-18); header layout unchanged from 19
#define SIZE_OF_GRIDS 533.3333f
#define MAX_QUERY_SEARCH_NODES 65535

// ── Structs matching AC binary format ───────────────────────────────────────

#pragma pack(push, 1)
struct MmapTileRecastConfig {
    float    walkableSlopeAngle;
    uint8_t  walkableRadius;
    uint8_t  walkableHeight;
    uint8_t  walkableClimb;
    uint8_t  padding0;
    uint32_t vertexPerMapEdge;
    uint32_t vertexPerTileEdge;
    uint32_t tilesPerMapEdge;
    float    baseUnitDim;
    float    cellSizeHorizontal;
    float    cellSizeVertical;
    float    maxSimplificationError;
};

struct MmapTileHeader {
    uint32_t mmapMagic;
    uint32_t dtVersion;
    uint32_t mmapVersion;
    uint32_t size;
    char     usesLiquids;
    char     padding[3];
    MmapTileRecastConfig recastConfig;
};
#pragma pack(pop)

// ── Custom allocator (matches AC) ───────────────────────────────────────────

void* dtCustomAlloc(size_t size, dtAllocHint) {
    return new unsigned char[size];
}

void dtCustomFree(void* ptr) {
    delete[] static_cast<unsigned char*>(ptr);
}

// ── Map data holder ─────────────────────────────────────────────────────────

struct MapData {
    dtNavMesh*      navMesh  = nullptr;
    dtNavMeshQuery* query    = nullptr;
    std::unordered_set<uint64_t> loadedTiles;

    ~MapData() {
        if (query)   dtFreeNavMeshQuery(query);
        if (navMesh) dtFreeNavMesh(navMesh);
    }
};

// ── Globals ─────────────────────────────────────────────────────────────────

static std::string g_mmapsDir;
static std::unordered_map<uint32_t, MapData*> g_maps;

// ── Tile coordinate helpers ─────────────────────────────────────────────────

// WoW world coords -> grid tile index (matching AC's MMapMgr)
static void worldToGrid(float x, float y, int& gx, int& gy) {
    // AC formula: grid = 32 - (coord / SIZE_OF_GRIDS)
    gx = static_cast<int>(32.0f - x / SIZE_OF_GRIDS);
    gy = static_cast<int>(32.0f - y / SIZE_OF_GRIDS);
}

static uint64_t packTile(int x, int y) {
    return (static_cast<uint64_t>(static_cast<uint32_t>(x)) << 32) |
            static_cast<uint64_t>(static_cast<uint32_t>(y));
}

// ── Load map header (.mmap file) ────────────────────────────────────────────

static MapData* loadMapData(uint32_t mapId) {
    auto it = g_maps.find(mapId);
    if (it != g_maps.end())
        return it->second;

    char path[512];
    snprintf(path, sizeof(path), "%s/%03u.mmap", g_mmapsDir.c_str(), mapId);

    FILE* f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "WARN: Cannot open %s\n", path);
        g_maps[mapId] = nullptr;
        return nullptr;
    }

    dtNavMeshParams params;
    if (fread(&params, sizeof(dtNavMeshParams), 1, f) != 1) {
        fprintf(stderr, "WARN: Failed to read params from %s\n", path);
        fclose(f);
        g_maps[mapId] = nullptr;
        return nullptr;
    }
    fclose(f);

    dtNavMesh* mesh = dtAllocNavMesh();
    if (!mesh || dtStatusFailed(mesh->init(&params))) {
        fprintf(stderr, "WARN: Failed to init navmesh for map %u\n", mapId);
        if (mesh) dtFreeNavMesh(mesh);
        g_maps[mapId] = nullptr;
        return nullptr;
    }

    dtNavMeshQuery* query = dtAllocNavMeshQuery();
    if (!query || dtStatusFailed(query->init(mesh, MAX_QUERY_SEARCH_NODES))) {
        fprintf(stderr, "WARN: Failed to init query for map %u\n", mapId);
        if (query) dtFreeNavMeshQuery(query);
        dtFreeNavMesh(mesh);
        g_maps[mapId] = nullptr;
        return nullptr;
    }

    MapData* data = new MapData();
    data->navMesh = mesh;
    data->query = query;
    g_maps[mapId] = data;
    return data;
}

// ── Load a single tile (.mmtile file) ───────────────────────────────────────

static bool loadTile(MapData* mapData, uint32_t mapId, int gx, int gy) {
    uint64_t key = packTile(gx, gy);
    if (mapData->loadedTiles.count(key))
        return true;  // already loaded

    char path[512];
    snprintf(path, sizeof(path), "%s/%03u%02d%02d.mmtile",
             g_mmapsDir.c_str(), mapId, gx, gy);

    FILE* f = fopen(path, "rb");
    if (!f) {
        // No tile file = no navmesh for this grid (water, empty, etc.)
        mapData->loadedTiles.insert(key);  // mark as attempted
        return false;
    }

    MmapTileHeader header;
    if (fread(&header, sizeof(MmapTileHeader), 1, f) != 1) {
        fclose(f);
        mapData->loadedTiles.insert(key);
        return false;
    }

    if (header.mmapMagic != MMAP_MAGIC || header.mmapVersion != MMAP_VERSION) {
        fprintf(stderr, "WARN: Bad header in %s (magic=0x%x ver=%u)\n",
                path, header.mmapMagic, header.mmapVersion);
        fclose(f);
        mapData->loadedTiles.insert(key);
        return false;
    }

    // Allocate with Detour allocator so it can manage the memory
    unsigned char* data = static_cast<unsigned char*>(
        dtAlloc(header.size, DT_ALLOC_PERM));
    if (!data) {
        fclose(f);
        mapData->loadedTiles.insert(key);
        return false;
    }

    if (fread(data, header.size, 1, f) != 1) {
        dtFree(data);
        fclose(f);
        mapData->loadedTiles.insert(key);
        return false;
    }
    fclose(f);

    dtTileRef tileRef = 0;
    dtStatus status = mapData->navMesh->addTile(
        data, header.size, DT_TILE_FREE_DATA, 0, &tileRef);

    if (dtStatusFailed(status)) {
        dtFree(data);
        mapData->loadedTiles.insert(key);
        return false;
    }

    mapData->loadedTiles.insert(key);
    return true;
}

// ── Check a single point against navmesh ────────────────────────────────────

static void checkPoint(uint32_t mapId, float x, float y, float z) {
    MapData* mapData = loadMapData(mapId);
    if (!mapData) {
        printf("%u %.4f %.4f %.4f OFF_MESH -1.00\n", mapId, x, y, z);
        return;
    }

    // Load the tile for this position (and neighbors for border cases)
    int gx, gy;
    worldToGrid(x, y, gx, gy);
    loadTile(mapData, mapId, gx, gy);
    // Load adjacent tiles in case point is near a border
    loadTile(mapData, mapId, gx - 1, gy);
    loadTile(mapData, mapId, gx + 1, gy);
    loadTile(mapData, mapId, gx, gy - 1);
    loadTile(mapData, mapId, gx, gy + 1);

    // WoW (x,y,z) -> Detour (y,z,x) coordinate swizzle
    float point[3] = { y, z, x };
    float extents[3] = { 5.0f, 5.0f, 5.0f };  // search box half-extents (yards)
    float closestPoint[3];
    dtPolyRef polyRef = 0;
    dtQueryFilter filter;

    dtStatus status = mapData->query->findNearestPoly(
        point, extents, &filter, &polyRef, closestPoint);

    if (dtStatusFailed(status) || polyRef == 0) {
        printf("%u %.4f %.4f %.4f OFF_MESH -1.00 0.00 %.4f %.4f %.4f 0.0\n",
               mapId, x, y, z, x, y, z);
        return;
    }

    // Helper: compute slope angle of a polygon in degrees
    auto calcSlope = [&](dtPolyRef ref) -> float {
        const dtMeshTile* t = nullptr;
        const dtPoly* p = nullptr;
        if (dtStatusFailed(mapData->navMesh->getTileAndPolyByRef(ref, &t, &p)))
            return 0.0f;
        if (p->vertCount < 3)
            return 0.0f;

        const float* v0 = &t->verts[p->verts[0] * 3];
        const float* v1 = &t->verts[p->verts[1] * 3];
        const float* v2 = &t->verts[p->verts[2] * 3];

        float e1[3] = { v1[0]-v0[0], v1[1]-v0[1], v1[2]-v0[2] };
        float e2[3] = { v2[0]-v0[0], v2[1]-v0[1], v2[2]-v0[2] };

        float nx = e1[1]*e2[2] - e1[2]*e2[1];
        float ny = e1[2]*e2[0] - e1[0]*e2[2];
        float nz = e1[0]*e2[1] - e1[1]*e2[0];
        float len = sqrtf(nx*nx + ny*ny + nz*nz);

        if (len < 0.0001f) return 0.0f;
        float cosAngle = fabsf(ny) / len;
        if (cosAngle > 1.0f) cosAngle = 1.0f;
        return acosf(cosAngle) * (180.0f / 3.14159265f);
    };

    float slopeAngle = calcSlope(polyRef);
    float rawDist = dtVdist(point, closestPoint);
    float rawPoint[3];
    dtVcopy(rawPoint, closestPoint);

    // If nearest poly is too steep (cliff face), search wider for a flat surface
    const float MAX_SLOPE = 40.0f;
    if (slopeAngle > MAX_SLOPE) {
        // Try progressively wider search extents
        float wideExtents[] = { 10.0f, 15.0f, 20.0f, 30.0f };
        dtPolyRef bestRef = 0;
        float bestPoint[3] = {};
        float bestDist = 9999.0f;
        float bestSlope = slopeAngle;

        for (float ext : wideExtents) {
            float searchExt[3] = { ext, ext, ext };

            // findNearestPoly only returns one result, but we can use
            // queryPolygons to get multiple candidates
            const int MAX_POLYS = 128;
            dtPolyRef polys[MAX_POLYS];
            int polyCount = 0;

            dtStatus qs = mapData->query->queryPolygons(
                point, searchExt, &filter, polys, &polyCount, MAX_POLYS);

            if (dtStatusFailed(qs) || polyCount == 0)
                continue;

            for (int i = 0; i < polyCount; i++) {
                float slope = calcSlope(polys[i]);
                if (slope > MAX_SLOPE)
                    continue;  // still too steep

                // Get closest point on this flat poly
                float cp[3];
                bool posOverPoly = false;
                dtStatus cs = mapData->query->closestPointOnPoly(
                    polys[i], point, cp, &posOverPoly);
                if (dtStatusFailed(cs))
                    continue;

                float d = dtVdist(point, cp);
                if (d < bestDist) {
                    bestDist = d;
                    bestRef = polys[i];
                    dtVcopy(bestPoint, cp);
                    bestSlope = slope;
                }
            }

            // Found a flat surface — stop widening
            if (bestRef != 0)
                break;
        }

        // Use the flat surface if found
        if (bestRef != 0) {
            polyRef = bestRef;
            dtVcopy(closestPoint, bestPoint);
            slopeAngle = bestSlope;
        }
    }

    float dist = dtVdist(point, closestPoint);
    // closestPoint is in Detour coords (y,z,x) — index 1 is the Z (height)
    float meshZ = closestPoint[1];
    float spawnZ = z;
    float zDiff = spawnZ - meshZ;

    // Swizzle closestPoint back from Detour (y,z,x) to WoW (x,y,z)
    float meshX = closestPoint[2];
    float meshY = closestPoint[0];

    // ON_MESH if 3D distance is small AND vertical gap is small
    bool onMesh = (dist <= 3.0f) && (fabsf(zDiff) <= 3.0f);
    const char* result = onMesh ? "ON_MESH" : "OFF_MESH";
    printf("%u %.4f %.4f %.4f %s %.2f %.2f %.4f %.4f %.4f %.1f %.2f %.4f %.4f %.4f\n",
           mapId, x, y, z, result, dist, zDiff, meshX, meshY, meshZ, slopeAngle,
           rawDist, rawPoint[2], rawPoint[0], rawPoint[1]);
}

// ── Main ────────────────────────────────────────────────────────────────────

// ── Path between two points (findPath + findStraightPath) ──────────────────

static void findPathCmd(uint32_t mapId, float x1, float y1, float z1, float x2, float y2, float z2) {
    MapData* mapData = loadMapData(mapId);
    if (!mapData) { printf("PATH NONE 0\n"); return; }
    int ax, ay, bx, by;
    worldToGrid(x1, y1, ax, ay);
    worldToGrid(x2, y2, bx, by);
    for (int gx = std::min(ax, bx) - 1; gx <= std::max(ax, bx) + 1; ++gx)
        for (int gy = std::min(ay, by) - 1; gy <= std::max(ay, by) + 1; ++gy)
            loadTile(mapData, mapId, gx, gy);
    float s[3] = { y1, z1, x1 }, e[3] = { y2, z2, x2 };
    float ext[3] = { 5.0f, 10.0f, 5.0f }, sp[3], ep[3];
    dtQueryFilter filter;
    dtPolyRef sr = 0, er = 0;
    mapData->query->findNearestPoly(s, ext, &filter, &sr, sp);
    mapData->query->findNearestPoly(e, ext, &filter, &er, ep);
    if (!sr || !er) { printf("PATH NONE 0\n"); return; }
    static dtPolyRef polys[4096];
    int npolys = 0;
    dtStatus st = mapData->query->findPath(sr, er, sp, ep, &filter, polys, &npolys, 4096);
    if (dtStatusFailed(st) || npolys == 0) { printf("PATH NONE 0\n"); return; }
    bool partial = dtStatusDetail(st, DT_PARTIAL_RESULT) || polys[npolys - 1] != er;
    static float pts[2048 * 3];
    int npts = 0;
    mapData->query->findStraightPath(sp, ep, polys, npolys, pts, nullptr, nullptr, &npts, 2048);
    printf("PATH %s %d", partial ? "PARTIAL" : "COMPLETE", npts);
    for (int i = 0; i < npts; ++i)
        printf(" %.2f %.2f %.2f", pts[i * 3 + 2], pts[i * 3], pts[i * 3 + 1]);
    printf("\n");
}

// ── The core's own smooth path (PathGenerator.cpp; keep in step with it) ─────

static const int CORE_MAX_PATH = 74;      // MAX_PATH_LENGTH and MAX_POINT_PATH_LENGTH
static const float CORE_STEP = 4.0f;      // SMOOTH_PATH_STEP_SIZE
static const float CORE_SLOP = 0.3f;      // SMOOTH_PATH_SLOP

static bool coreInRange(const float* a, const float* b, float r, float h) {
    float dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
    return dx * dx + dz * dz < r * r && fabsf(dy) < h;
}

static int coreFixupCorridor(dtPolyRef* path, int npath, const dtPolyRef* visited, int nvisited) {
    int fp = -1, fv = -1;
    for (int i = npath - 1; i >= 0 && fp < 0; --i)
        for (int j = nvisited - 1; j >= 0; --j)
            if (path[i] == visited[j]) { fp = i; fv = j; }
    if (fp < 0) return npath;
    int req = nvisited - fv, orig = std::min(fp + 1, npath), size = std::max(0, npath - orig);
    if (req + size > CORE_MAX_PATH) size = CORE_MAX_PATH - req;
    if (size) memmove(path + req, path + orig, size * sizeof(dtPolyRef));
    for (int i = 0; i < req; ++i) path[i] = visited[nvisited - 1 - i];
    return req + size;
}

// PathGenerator::BuildCornerPath + SetMeshHeight (ACI-569): used when the smooth path ran out of points, which mostly means
// that it bounced around a corner. Returns the number of points, or CORE_MAX_PATH when this way is too long as well.
// SMOOTH_OLD_CORE=1 in the environment = the core before that fix.
static int coreCornerPath(dtNavMeshQuery* q, const float* s, const float* e, const dtPolyRef* polys, int npolys, float* out) {
    float c[CORE_MAX_PATH * 3], pts[CORE_MAX_PATH * 3];
    int nc = 0, n = 0;
    dtStatus st = q->findStraightPath(s, e, polys, npolys, c, nullptr, nullptr, &nc, CORE_MAX_PATH);
    if (dtStatusFailed(st) || dtStatusDetail(st, DT_BUFFER_TOO_SMALL) || nc < 2) return CORE_MAX_PATH;
    dtVcopy(&pts[3 * n++], c);
    for (int i = 1; i < nc; ++i) {
        const float *a = &c[(i - 1) * 3], *b = &c[i * 3];
        int steps = std::max(1, (int)ceilf(dtVdist(a, b) / CORE_STEP));
        if (n + steps >= CORE_MAX_PATH) return CORE_MAX_PATH;
        for (int k = 1; k <= steps; ++k) {
            float* p = &pts[3 * n++];
            dtVlerp(p, a, b, float(k) / float(steps));
            if (k == steps && i + 1 == nc) continue;
            float best = 1e30f, h;
            for (int j = 0; j < npolys; ++j)
                if (dtStatusSucceed(q->getPolyHeight(polys[j], p, &h)) && fabsf(h - p[1]) < fabsf(best - p[1])) best = h;
            if (best < 1e29f) p[1] = best;
            p[1] += 0.5f;
        }
    }
    memcpy(out, pts, n * 3 * sizeof(float));
    return n;
}

static void smoothPathCmd(uint32_t mapId, float x1, float y1, float z1, float x2, float y2, float z2) {
    MapData* mapData = loadMapData(mapId);
    if (!mapData) { printf("SMOOTH NOPATH 0\n"); return; }
    int ax, ay, bx, by;
    worldToGrid(x1, y1, ax, ay);
    worldToGrid(x2, y2, bx, by);
    for (int gx = std::min(ax, bx) - 1; gx <= std::max(ax, bx) + 1; ++gx)
        for (int gy = std::min(ay, by) - 1; gy <= std::max(ay, by) + 1; ++gy)
            loadTile(mapData, mapId, gx, gy);
    dtNavMeshQuery* q = mapData->query;
    dtQueryFilter filter;
    filter.setIncludeFlags(0x01 | 0x02 | 0x08);   // NAV_GROUND | NAV_MAGMA | NAV_WATER
    filter.setExcludeFlags(0);
    float s[3] = { y1, z1, x1 }, e[3] = { y2, z2, x2 }, cs[3], ce[3];
    auto nearest = [&](const float* p, float* cp) {
        for (float h : { 5.0f, 50.0f }) {
            float ext[3] = { 3.0f, h, 3.0f };
            dtPolyRef r = 0;
            if (dtStatusSucceed(q->findNearestPoly(p, ext, &filter, &r, cp)) && r) return r;
        }
        return dtPolyRef(0);
    };
    dtPolyRef sr = nearest(s, cs), er = nearest(e, ce);
    auto straight = [&](const char* why) {
        printf("SMOOTH %s 2 %.2f %.2f %.2f %.2f %.2f %.2f\n", why, x1, y1, z1, x2, y2, z2);
    };
    if (!sr || !er) { straight("NOPATH"); return; }
    if (dtVdist(ce, e) > 7.0f || dtVdist(cs, s) > 7.0f) {
        float cp[3];
        if (dtStatusSucceed(q->closestPointOnPoly(er, e, cp, nullptr))) dtVcopy(e, cp);
    }
    dtPolyRef polys[CORE_MAX_PATH];
    int npolys = 0;
    if (sr == er) { polys[0] = sr; npolys = 1; }
    else if (dtStatusFailed(q->findPath(sr, er, s, e, &filter, polys, &npolys, CORE_MAX_PATH)) || !npolys) {
        straight("NOPATH"); return;
    }
    const int full = npolys;
    dtPolyRef corridor[CORE_MAX_PATH];
    memcpy(corridor, polys, sizeof(corridor));
    float it[3], tgt[3], out[CORE_MAX_PATH * 3];
    int n = 0;
    bool failed = false;
    if (npolys > 1) {
        if (dtStatusFailed(q->closestPointOnPolyBoundary(polys[0], s, it)) ||
            dtStatusFailed(q->closestPointOnPolyBoundary(polys[npolys - 1], e, tgt))) { straight("NOPATH"); return; }
    } else { dtVcopy(it, s); dtVcopy(tgt, e); }
    dtVcopy(&out[3 * n++], it);
    while (npolys && n < CORE_MAX_PATH) {
        float sp[9], steer[3];
        unsigned char fl[3];
        dtPolyRef rf[3];
        int ns = 0, k = 0;
        if (dtStatusFailed(q->findStraightPath(it, tgt, polys, npolys, sp, fl, rf, &ns, 3)) || !ns) break;
        while (k < ns && coreInRange(&sp[k * 3], it, CORE_SLOP, 1000.0f)) ++k;
        if (k >= ns) break;
        dtVcopy(steer, &sp[k * 3]);
        steer[1] = it[1];
        bool end = (fl[k] & DT_STRAIGHTPATH_END) != 0;
        float d[3], mv[3], res[3];
        dtVsub(d, steer, it);
        float len = sqrtf(dtVdot(d, d));
        len = end && len < CORE_STEP ? 1.0f : CORE_STEP / len;
        dtVmad(mv, it, d, len);
        dtPolyRef vis[16];
        int nv = 0;
        if (dtStatusFailed(q->moveAlongSurface(polys[0], it, mv, &filter, res, vis, &nv, 16))) { failed = true; break; }
        npolys = coreFixupCorridor(polys, npolys, vis, nv);
        q->getPolyHeight(polys[0], res, &res[1]);
        res[1] += 0.5f;
        dtVcopy(it, res);
        if (end && coreInRange(it, steer, CORE_SLOP, 1.0f)) {
            dtVcopy(&out[3 * n++], tgt);
            break;
        }
        dtVcopy(&out[3 * n++], it);
    }
    if (full == 1 && n == 1 && !failed) dtVcopy(&out[3 * n++], e);
    if (failed || n < 2) { straight("NOPATH"); return; }
    if (n >= CORE_MAX_PATH && !getenv("SMOOTH_OLD_CORE")) n = coreCornerPath(q, s, e, corridor, full, out);
    if (n >= CORE_MAX_PATH) { straight("SHORTCUT"); return; }
    printf("SMOOTH OK %d", n);
    for (int i = 0; i < n; ++i) printf(" %.2f %.2f %.2f", out[i * 3 + 2], out[i * 3], out[i * 3 + 1]);
    printf("\n");
}

int main(int argc, char* argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage: mmap_query <mmaps_dir>\n");
        return 1;
    }

    g_mmapsDir = argv[1];

    // Set custom allocator before any Detour operations
    dtAllocSetCustom(dtCustomAlloc, dtCustomFree);

    // Disable stdout buffering for interactive use
    setvbuf(stdout, nullptr, _IOLBF, 0);

    char line[256];
    while (fgets(line, sizeof(line), stdin)) {
        // Trim newline
        size_t len = strlen(line);
        if (len > 0 && line[len - 1] == '\n') line[len - 1] = '\0';

        if (strcmp(line, "QUIT") == 0 || strcmp(line, "quit") == 0)
            break;

        uint32_t mapId;
        float x, y, z;
        if (strncmp(line, "PATH ", 5) == 0) {
            float x2, y2, z2;
            if (sscanf(line + 5, "%u %f %f %f %f %f %f", &mapId, &x, &y, &z, &x2, &y2, &z2) == 7)
                findPathCmd(mapId, x, y, z, x2, y2, z2);
            else
                printf("PATH NONE 0\n");
            continue;
        }
        if (strncmp(line, "SMOOTH ", 7) == 0) {
            float x2, y2, z2;
            if (sscanf(line + 7, "%u %f %f %f %f %f %f", &mapId, &x, &y, &z, &x2, &y2, &z2) == 7)
                smoothPathCmd(mapId, x, y, z, x2, y2, z2);
            else
                printf("SMOOTH NOPATH 0\n");
            continue;
        }
        if (sscanf(line, "%u %f %f %f", &mapId, &x, &y, &z) != 4) {
            fprintf(stderr, "WARN: Bad input: %s\n", line);
            continue;
        }

        checkPoint(mapId, x, y, z);
    }

    // Cleanup
    for (auto& pair : g_maps)
        delete pair.second;

    return 0;
}
