/*
 * Copyright (C) 2026 The Android Open Source Project
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

#include <manymesh/Clusterizer.h>

#include <meshoptimizer.h>

#include <algorithm>
#include <array>
#include <cstring>
#include <functional>
#include <limits>
#include <map>
#include <queue>
#include <unordered_map>
#include <utility>
#include <vector>

namespace filament {
namespace manymesh {

namespace {

// meshopt_buildMeshlets stores micro-indices in a byte, which caps the vertex count of a
// cluster below 256, and refuses more than 512 triangles per cluster.
constexpr size_t MAX_MESHLET_VERTICES = 255;
constexpr size_t MAX_MESHLET_TRIANGLES = 512;

ClusterSet clusterizeSingle(Mesh const& mesh, ClusterizeOptions const& options,
        uint32_t materialId = UINT32_MAX, uint32_t submeshId = UINT32_MAX) {
    ClusterSet result;
    result.maxVertices = options.maxVertices;
    result.maxTriangles = options.maxTriangles;

    if (mesh.empty()) {
        return result;
    }

    size_t const maxVertices = std::clamp<size_t>(options.maxVertices, 1, MAX_MESHLET_VERTICES);
    size_t const maxTriangles = std::clamp<size_t>(options.maxTriangles, 1, MAX_MESHLET_TRIANGLES);

    float const* const positions = &mesh.positions[0].x;
    size_t const vertexCount = mesh.positions.size();
    size_t const vertexStride = sizeof(math::float3);

    size_t const bound = meshopt_buildMeshletsBound(mesh.indices.size(), maxVertices, maxTriangles);

    std::vector<meshopt_Meshlet> meshlets(bound);
    std::vector<unsigned int> meshletVertices(bound * maxVertices);
    std::vector<unsigned char> meshletTriangles(bound * maxTriangles * 3);

    std::vector<unsigned int> reorderedIndices;
    unsigned int const* inputIndices = mesh.indices.data();
    if (options.buildMode == ClusterBuildMode::CacheScan) {
        reorderedIndices.resize(mesh.indices.size());
        meshopt_optimizeVertexCache(reorderedIndices.data(), mesh.indices.data(), mesh.indices.size(),
                vertexCount);
        inputIndices = reorderedIndices.data();
    } else if (options.buildMode == ClusterBuildMode::OverdrawGreedy) {
        reorderedIndices.resize(mesh.indices.size());
        meshopt_optimizeOverdraw(reorderedIndices.data(), mesh.indices.data(), mesh.indices.size(),
                positions, vertexCount, vertexStride, 1.05f);
        inputIndices = reorderedIndices.data();
    } else if (options.buildMode == ClusterBuildMode::SpatialScan) {
        reorderedIndices.resize(mesh.indices.size());
        meshopt_spatialSortTriangles(reorderedIndices.data(), mesh.indices.data(),
                mesh.indices.size(), positions, vertexCount, vertexStride);
        inputIndices = reorderedIndices.data();
    } else if (options.buildMode == ClusterBuildMode::ContourScan) {
        // Build a deterministic adjacency walk. A shared edge receives a larger score when its
        // two incident normals disagree under many directions on a fixed Fibonacci sphere;
        // boundary edges are always important. The scan builder then keeps high-score connected
        // regions together, reducing the chance that a high-contrast seam becomes a cluster lock.
        size_t const triangleCount = mesh.indices.size() / 3;
        std::vector<math::float3> normals(triangleCount);
        for (size_t t = 0; t < triangleCount; ++t) {
            uint32_t const a = mesh.indices[t * 3 + 0];
            uint32_t const b = mesh.indices[t * 3 + 1];
            uint32_t const c = mesh.indices[t * 3 + 2];
            normals[t] = cross(mesh.positions[b] - mesh.positions[a],
                    mesh.positions[c] - mesh.positions[a]);
            float const n = length(normals[t]);
            if (n > 1e-12f) {
                normals[t] /= n;
            }
        }
        using Edge = std::pair<uint32_t, uint32_t>;
        std::map<Edge, std::vector<uint32_t>> edgeTriangles;
        std::vector<std::vector<uint32_t>> neighbors(triangleCount);
        for (uint32_t t = 0; t < triangleCount; ++t) {
            for (uint32_t e = 0; e < 3; ++e) {
                uint32_t const a = mesh.indices[size_t(t) * 3 + e];
                uint32_t const b = mesh.indices[size_t(t) * 3 + (e + 1) % 3];
                edgeTriangles[{ std::min(a, b), std::max(a, b) }].push_back(t);
            }
        }
        std::vector<float> score(triangleCount, 0.0f);
        constexpr uint32_t directions = 32;
        constexpr float golden = 2.39996322972865332f;
        std::array<math::float3, directions> sphere{};
        for (uint32_t i = 0; i < directions; ++i) {
            float const y = 1.0f - 2.0f * (float(i) + 0.5f) / float(directions);
            float const r = std::sqrt(std::max(0.0f, 1.0f - y * y));
            float const a = golden * float(i);
            sphere[i] = { r * std::cos(a), y, r * std::sin(a) };
        }
        for (auto const& [edge, incident] : edgeTriangles) {
            (void) edge;
            if (incident.size() == 1) {
                score[incident[0]] += 1.0f;
            } else if (incident.size() == 2) {
                uint32_t const a = incident[0];
                uint32_t const b = incident[1];
                neighbors[a].push_back(b);
                neighbors[b].push_back(a);
                float crossings = 0.0f;
                for (math::float3 const& direction: sphere) {
                    float const sa = dot(normals[a], direction);
                    float const sb = dot(normals[b], direction);
                    crossings += (sa * sb < 0.0f) ? 1.0f : 0.0f;
                }
                float const weight = crossings / float(directions);
                score[a] += weight;
                score[b] += weight;
            }
        }
        std::vector<uint8_t> visited(triangleCount, 0);
        reorderedIndices.reserve(mesh.indices.size());
        for (size_t seedCount = 0; seedCount < triangleCount;) {
            uint32_t seed = UINT32_MAX;
            for (uint32_t t = 0; t < triangleCount; ++t) {
                if (!visited[t] && (seed == UINT32_MAX || score[t] > score[seed])) {
                    seed = t;
                }
            }
            if (seed == UINT32_MAX) {
                break;
            }
            std::vector<uint32_t> pending = { seed };
            while (!pending.empty()) {
                uint32_t const t = pending.back();
                pending.pop_back();
                if (visited[t]) {
                    continue;
                }
                visited[t] = 1;
                ++seedCount;
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 0]);
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 1]);
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 2]);
                std::sort(neighbors[t].begin(), neighbors[t].end(),
                        [&score](uint32_t a, uint32_t b) { return score[a] > score[b]; });
                for (uint32_t neighbor: neighbors[t]) {
                    if (!visited[neighbor]) {
                        pending.push_back(neighbor);
                    }
                }
            }
        }
        inputIndices = reorderedIndices.data();
    } else if (options.buildMode == ClusterBuildMode::AffinityScan) {
        // Region-grow by shared-edge affinity instead of by triangle risk. Smooth, long
        // edges receive the highest priority, so a cluster boundary is less likely to pin
        // a high-curvature transition. This only changes leaf order; the existing scan
        // builder still enforces the vertex/triangle limits and all later topology gates.
        size_t const triangleCount = mesh.indices.size() / 3;
        std::vector<math::float3> normals(triangleCount);
        for (size_t t = 0; t < triangleCount; ++t) {
            uint32_t const a = mesh.indices[t * 3 + 0];
            uint32_t const b = mesh.indices[t * 3 + 1];
            uint32_t const c = mesh.indices[t * 3 + 2];
            normals[t] = cross(mesh.positions[b] - mesh.positions[a],
                    mesh.positions[c] - mesh.positions[a]);
            float const n = length(normals[t]);
            if (n > 1e-12f) {
                normals[t] /= n;
            }
        }
        using Edge = std::pair<uint32_t, uint32_t>;
        std::map<Edge, std::vector<uint32_t>> edgeTriangles;
        for (uint32_t t = 0; t < triangleCount; ++t) {
            for (uint32_t e = 0; e < 3; ++e) {
                uint32_t const a = mesh.indices[size_t(t) * 3 + e];
                uint32_t const b = mesh.indices[size_t(t) * 3 + (e + 1) % 3];
                edgeTriangles[{ std::min(a, b), std::max(a, b) }].push_back(t);
            }
        }
        std::vector<std::vector<std::pair<float, uint32_t>>> neighbors(triangleCount);
        std::vector<float> seedAffinity(triangleCount, 0.0f);
        for (auto const& [edge, incident]: edgeTriangles) {
            if (incident.size() != 2) {
                continue;
            }
            uint32_t const a = incident[0];
            uint32_t const b = incident[1];
            float const cosine = std::clamp(dot(normals[a], normals[b]), -1.0f, 1.0f);
            float const edgeLength = length(mesh.positions[edge.second] - mesh.positions[edge.first]);
            float const affinity = 0.5f * (cosine + 1.0f) * edgeLength;
            neighbors[a].push_back({ affinity, b });
            neighbors[b].push_back({ affinity, a });
            seedAffinity[a] += affinity;
            seedAffinity[b] += affinity;
        }
        std::vector<uint8_t> visited(triangleCount, 0);
        reorderedIndices.reserve(mesh.indices.size());
        for (size_t visitedCount = 0; visitedCount < triangleCount;) {
            uint32_t seed = UINT32_MAX;
            for (uint32_t t = 0; t < triangleCount; ++t) {
                if (!visited[t] && (seed == UINT32_MAX ||
                        seedAffinity[t] > seedAffinity[seed])) {
                    seed = t;
                }
            }
            if (seed == UINT32_MAX) {
                break;
            }
            std::priority_queue<std::pair<float, uint32_t>> pending;
            pending.push({ std::numeric_limits<float>::max(), seed });
            while (!pending.empty()) {
                auto const [priority, t] = pending.top();
                (void) priority;
                pending.pop();
                if (visited[t]) {
                    continue;
                }
                visited[t] = 1;
                ++visitedCount;
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 0]);
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 1]);
                reorderedIndices.push_back(mesh.indices[size_t(t) * 3 + 2]);
                for (auto const& [affinity, neighbor]: neighbors[t]) {
                    if (!visited[neighbor]) {
                        pending.push({ affinity, neighbor });
                    }
                }
            }
        }
        inputIndices = reorderedIndices.data();
    }

    size_t meshletCount = 0;
    if (options.buildMode == ClusterBuildMode::CacheScan) {
        meshletCount = meshopt_buildMeshletsScan(meshlets.data(), meshletVertices.data(),
                meshletTriangles.data(), inputIndices, mesh.indices.size(), vertexCount,
                maxVertices, maxTriangles);
    } else if (options.buildMode == ClusterBuildMode::SpatialScan ||
            options.buildMode == ClusterBuildMode::ContourScan ||
            options.buildMode == ClusterBuildMode::AffinityScan) {
        // Spatial sorting is paired with the scan builder intentionally. The scan builder
        // consumes triangle order directly, so this creates spatially coherent leaves instead
        // of merely perturbing the input to the greedy builder (which is often a no-op).
        meshletCount = meshopt_buildMeshletsScan(meshlets.data(), meshletVertices.data(),
                meshletTriangles.data(), inputIndices, mesh.indices.size(), vertexCount,
                maxVertices, maxTriangles);
    } else {
        meshletCount = meshopt_buildMeshlets(meshlets.data(), meshletVertices.data(),
                meshletTriangles.data(), inputIndices, mesh.indices.size(),
                positions, vertexCount, vertexStride,
                maxVertices, maxTriangles, options.coneWeight);
    }

    meshlets.resize(meshletCount);

    result.clusters.reserve(meshletCount);
    for (meshopt_Meshlet const& meshlet : meshlets) {
        meshopt_Bounds const bounds = meshopt_computeMeshletBounds(
                &meshletVertices[meshlet.vertex_offset],
                &meshletTriangles[meshlet.triangle_offset],
                meshlet.triangle_count,
                positions, vertexCount, vertexStride);

        Cluster cluster;

        // Expand meshoptimizer's byte-sized micro-indices into plain indices into the mesh
        // vertex buffer. Consumers of this library never have to know about the indirection.
        cluster.indices.resize(meshlet.triangle_count * 3);
        for (size_t i = 0; i < cluster.indices.size(); ++i) {
            cluster.indices[i] = meshletVertices[meshlet.vertex_offset
                    + meshletTriangles[meshlet.triangle_offset + i]];
        }

        cluster.bounds.center = { bounds.center[0], bounds.center[1], bounds.center[2] };
        cluster.bounds.radius = bounds.radius;
        cluster.cone.apex = { bounds.cone_apex[0], bounds.cone_apex[1], bounds.cone_apex[2] };
        cluster.cone.axis = { bounds.cone_axis[0], bounds.cone_axis[1], bounds.cone_axis[2] };
        cluster.cone.cutoff = bounds.cone_cutoff;
        cluster.materialId = materialId;
        cluster.submeshId = submeshId;

        result.clusters.push_back(std::move(cluster));
    }

    return result;
}

struct Chart {
    std::vector<uint32_t> indices;
    uint32_t materialId = UINT32_MAX;
    uint32_t submeshId = UINT32_MAX;
};

struct EdgeAttributeKey {
    uint32_t a = 0;
    uint32_t b = 0;
    uint32_t materialId = 0;
    uint32_t submeshId = 0;

    bool operator==(EdgeAttributeKey const& other) const noexcept {
        return a == other.a && b == other.b
                && materialId == other.materialId && submeshId == other.submeshId;
    }
};

struct EdgeAttributeKeyHash {
    size_t operator()(EdgeAttributeKey const& key) const noexcept {
        uint64_t const vertices = (uint64_t(key.a) << 32) | uint64_t(key.b);
        return std::hash<uint64_t>()(vertices)
                ^ (std::hash<uint32_t>()(key.materialId) << 1)
                ^ (std::hash<uint32_t>()(key.submeshId) << 2);
    }
};

// Splits triangles into connected components using edge adjacency within the same material
// and submesh. Importers duplicate vertices at UV and normal seams, so those seams become
// component boundaries here. Material and submesh boundaries are boundaries even when the
// importer shares vertices across them. Clustering each component independently keeps all
// attribute boundaries on cluster borders, where the border lock protects them.
uint32_t floatBits(float value) noexcept {
    uint32_t bits = 0;
    std::memcpy(&bits, &value, sizeof(bits));
    return bits;
}

using ChartVertexKey = std::array<uint32_t, 5>;

ChartVertexKey chartVertexKey(Mesh const& mesh, uint32_t vertex) noexcept {
    math::float3 const position = mesh.positions[vertex];
    ChartVertexKey key = {
        floatBits(position.x == 0.0f ? 0.0f : position.x),
        floatBits(position.y == 0.0f ? 0.0f : position.y),
        floatBits(position.z == 0.0f ? 0.0f : position.z),
        0,
        0,
    };
    if (mesh.hasUVs() && vertex < mesh.uvs.size()) {
        key[3] = floatBits(mesh.uvs[vertex].x == 0.0f ? 0.0f : mesh.uvs[vertex].x);
        key[4] = floatBits(mesh.uvs[vertex].y == 0.0f ? 0.0f : mesh.uvs[vertex].y);
    }
    return key;
}

std::vector<Chart> splitCharts(Mesh const& mesh, bool mergeNormalSeams) {
    std::vector<Chart> charts;
    if (mesh.indices.empty()) {
        return charts;
    }

    size_t const triangleCount = mesh.triangleCount();
    std::vector<uint32_t> parent(triangleCount);
    for (uint32_t t = 0; t < triangleCount; ++t) {
        parent[t] = t;
    }

    auto find = [&parent](uint32_t t) {
        while (parent[t] != t) {
            parent[t] = parent[parent[t]];
            t = parent[t];
        }
        return t;
    };

    auto unite = [&parent, &find](uint32_t a, uint32_t b) {
        a = find(a);
        b = find(b);
        if (a != b) {
            parent[b] = a;
        }
    };

    auto materialAt = [&mesh](size_t triangle) {
        return mesh.hasMaterialIds() ? mesh.materialIds[triangle] : 0u;
    };
    auto submeshAt = [&mesh](size_t triangle) {
        return mesh.hasSubmeshIds() ? mesh.submeshIds[triangle] : 0u;
    };

    std::map<ChartVertexKey, uint32_t> canonicalVertices;
    std::vector<uint32_t> chartVertex(mesh.positions.size());
    for (uint32_t vertex = 0; vertex < mesh.positions.size(); ++vertex) {
        if (!mergeNormalSeams) {
            chartVertex[vertex] = vertex;
            continue;
        }
        ChartVertexKey const key = chartVertexKey(mesh, vertex);
        auto const [it, inserted] = canonicalVertices.emplace(key, vertex);
        chartVertex[vertex] = inserted ? vertex : it->second;
    }

    std::unordered_map<EdgeAttributeKey, uint32_t, EdgeAttributeKeyHash> firstTriangle;
    firstTriangle.reserve(triangleCount * 3);
    for (size_t t = 0; t < triangleCount; ++t) {
        uint32_t const vertices[3] = {
            mesh.indices[t * 3 + 0], mesh.indices[t * 3 + 1], mesh.indices[t * 3 + 2] };
        for (int e = 0; e < 3; ++e) {
            uint32_t const first = chartVertex[vertices[e]];
            uint32_t const second = chartVertex[vertices[(e + 1) % 3]];
            uint32_t const a = std::min(first, second);
            uint32_t const b = std::max(first, second);
            EdgeAttributeKey const key = {
                a, b, materialAt(t), submeshAt(t)
            };
            auto const [it, inserted] = firstTriangle.emplace(key, uint32_t(t));
            if (!inserted) {
                unite(uint32_t(t), it->second);
            }
        }
    }

    std::vector<int32_t> chartOfRoot(triangleCount, -1);
    for (size_t t = 0; t < triangleCount; ++t) {
        uint32_t const root = find(uint32_t(t));
        int32_t chart = chartOfRoot[root];
        if (chart < 0) {
            chart = int32_t(charts.size());
            chartOfRoot[root] = chart;
            charts.emplace_back();
            charts.back().materialId = materialAt(t);
            charts.back().submeshId = submeshAt(t);
        }
        std::vector<uint32_t>& indices = charts[size_t(chart)].indices;
        size_t const i = t * 3;
        indices.push_back(mesh.indices[i + 0]);
        indices.push_back(mesh.indices[i + 1]);
        indices.push_back(mesh.indices[i + 2]);
    }

    return charts;
}

} // anonymous namespace

ClusterSet clusterize(Mesh const& mesh, ClusterizeOptions const& options) {
    ClusterSet result;
    result.maxVertices = options.maxVertices;
    result.maxTriangles = options.maxTriangles;

    if (mesh.empty()) {
        return result;
    }

    if (!options.splitCharts) {
        return clusterizeSingle(mesh, options);
    }

    std::vector<Chart> const charts = splitCharts(mesh, options.mergeNormalSeams);
    if (charts.empty()) {
        return result;
    }

    std::vector<int32_t> localOfGlobal(mesh.positions.size(), -1);
    std::vector<uint32_t> localToGlobal;

    for (Chart const& chart : charts) {
        Mesh local;
        local.indices = chart.indices;
        local.positions.reserve(chart.indices.size());
        localToGlobal.clear();

        for (uint32_t& index : local.indices) {
            uint32_t const global = index;
            int32_t& localIndex = localOfGlobal[global];
            if (localIndex < 0) {
                localIndex = int32_t(localToGlobal.size());
                localToGlobal.push_back(global);
                local.positions.push_back(mesh.positions[global]);
            }
            index = uint32_t(localIndex);
        }

        ClusterSet const localClusters = clusterizeSingle(local, options,
                chart.materialId, chart.submeshId);
        for (Cluster cluster : localClusters.clusters) {
            for (uint32_t& index : cluster.indices) {
                index = localToGlobal[index];
            }
            result.clusters.push_back(std::move(cluster));
        }

        for (uint32_t global : localToGlobal) {
            localOfGlobal[global] = -1;
        }
    }

    return result;
}

} // namespace manymesh
} // namespace filament
