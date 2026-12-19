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

#include "Parallel.h"

#include <manymesh/LodGraph.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstring>
#include <functional>
#include <iterator>
#include <limits>
#include <map>
#include <numeric>
#include <queue>
#include <set>
#include <unordered_map>
#include <utility>
#include <vector>

namespace filament {
namespace manymesh {

namespace {

struct GeneratedVertexKey {
    uint32_t positionSource = 0;
    int32_t position[3] = {};
    int32_t normal[3] = {};
    int32_t uv[2] = {};
    int32_t ao = 0;

    bool operator==(GeneratedVertexKey const& other) const noexcept {
        return positionSource == other.positionSource && position[0] == other.position[0] &&
               position[1] == other.position[1] && position[2] == other.position[2] &&
               normal[0] == other.normal[0] && normal[1] == other.normal[1] &&
               normal[2] == other.normal[2] && uv[0] == other.uv[0] && uv[1] == other.uv[1] &&
               ao == other.ao;
    }
};

struct GeneratedVertexKeyHash {
    size_t operator()(GeneratedVertexKey const& key) const noexcept {
        uint64_t hash = uint64_t(key.positionSource) * 0x9E3779B185EBCA87ull;
        auto mix = [&hash](uint64_t value) {
            hash ^= value + 0x9E3779B97F4A7C15ull + (hash << 6) + (hash >> 2);
        };
        mix(uint64_t(uint32_t(key.position[0])));
        mix(uint64_t(uint32_t(key.position[1])));
        mix(uint64_t(uint32_t(key.position[2])));
        mix(uint64_t(uint32_t(key.normal[0])));
        mix(uint64_t(uint32_t(key.normal[1])));
        mix(uint64_t(uint32_t(key.normal[2])));
        mix(uint64_t(uint32_t(key.uv[0])));
        mix(uint64_t(uint32_t(key.uv[1])));
        mix(uint64_t(uint32_t(key.ao)));
        return size_t(hash);
    }
};

using BoundaryEdge = std::pair<uint32_t, uint32_t>;

std::set<BoundaryEdge> boundaryEdgeSet(std::vector<uint32_t> const& indices) {
    std::map<BoundaryEdge, uint32_t> use;
    for (size_t i = 0; i + 2 < indices.size(); i += 3) {
        uint32_t const vertices[3] = { indices[i], indices[i + 1], indices[i + 2] };
        for (int edge = 0; edge < 3; ++edge) {
            uint32_t const a = vertices[edge];
            uint32_t const b = vertices[(edge + 1) % 3];
            use[{ std::min(a, b), std::max(a, b) }] += 1;
        }
    }
    std::set<BoundaryEdge> result;
    for (auto const& [edge, count]: use) {
        if (count == 1) {
            result.insert(edge);
        }
    }
    return result;
}

bool preservesBoundaryEdges(std::vector<uint32_t> const& source,
        std::vector<uint32_t> const& candidate) {
    return boundaryEdgeSet(source) == boundaryEdgeSet(candidate);
}

std::set<BoundaryEdge> canonicalBoundaryEdgeSet(std::vector<uint32_t> const& indices,
        std::vector<uint32_t> const& positionIds) {
    std::vector<uint32_t> canonical = indices;
    for (uint32_t& vertex: canonical) {
        if (vertex < positionIds.size()) {
            vertex = positionIds[vertex];
        }
    }
    return boundaryEdgeSet(canonical);
}

bool preservesCanonicalBoundaryEdges(std::vector<uint32_t> const& source,
        std::vector<uint32_t> const& candidate, std::vector<uint32_t> const& positionIds) {
    return canonicalBoundaryEdgeSet(source, positionIds) ==
            canonicalBoundaryEdgeSet(candidate, positionIds);
}

int32_t quantizeGeneratedAttribute(float value) { return int32_t(std::lround(value * 65536.0f)); }

GeneratedVertexKey generatedVertexKey(GeneratedVertex const& vertex) {
    GeneratedVertexKey key;
    // positionSource is a build-time lock hint, not part of the rendered vertex. Two corners
    // with the same position, normal and UV are interchangeable to the GPU, so share them.
    key.position[0] = quantizeGeneratedAttribute(vertex.position.x);
    key.position[1] = quantizeGeneratedAttribute(vertex.position.y);
    key.position[2] = quantizeGeneratedAttribute(vertex.position.z);
    key.normal[0] = quantizeGeneratedAttribute(vertex.normal.x);
    key.normal[1] = quantizeGeneratedAttribute(vertex.normal.y);
    key.normal[2] = quantizeGeneratedAttribute(vertex.normal.z);
    key.uv[0] = quantizeGeneratedAttribute(vertex.uv.x);
    key.uv[1] = quantizeGeneratedAttribute(vertex.uv.y);
    key.ao = quantizeGeneratedAttribute(vertex.ao);
    return key;
}

struct PositionKey {
    uint32_t x = 0;
    uint32_t y = 0;
    uint32_t z = 0;

    bool operator==(PositionKey const& other) const noexcept {
        return x == other.x && y == other.y && z == other.z;
    }
};

struct PositionKeyHash {
    size_t operator()(PositionKey const& key) const noexcept {
        uint64_t hash = uint64_t(key.x) * 0x9E3779B185EBCA87ull;
        hash ^= uint64_t(key.y) + 0x9E3779B97F4A7C15ull + (hash << 6) + (hash >> 2);
        hash ^= uint64_t(key.z) + 0x9E3779B97F4A7C15ull + (hash << 6) + (hash >> 2);
        return size_t(hash);
    }
};

PositionKey positionKey(math::float3 position) noexcept {
    float const x = position.x == 0.0f ? 0.0f : position.x;
    float const y = position.y == 0.0f ? 0.0f : position.y;
    float const z = position.z == 0.0f ? 0.0f : position.z;
    PositionKey key;
    std::memcpy(&key.x, &x, sizeof(float));
    std::memcpy(&key.y, &y, sizeof(float));
    std::memcpy(&key.z, &z, sizeof(float));
    return key;
}

uint32_t resolvePositionId(std::vector<uint32_t> const& positionIds, uint32_t vertex) noexcept {
    uint32_t result = vertex;
    for (size_t guard = 0; guard < positionIds.size() && result < positionIds.size(); ++guard) {
        uint32_t const next = positionIds[result];
        if (next == result) {
            break;
        }
        result = next;
    }
    return result;
}

/**
 * Appends one level's generated vertices to the graph-wide buffer and rewrites that level's
 * local index range to the global ids.
 *
 * Every simplification unit starts with the same graph vertex count, so its generated ids are
 * `baseVertexCount + local`. Deduplicating them globally is important: adjacent units and
 * successive hierarchy levels frequently invent the exact same chart corner, and sharing it
 * keeps the single vertex buffer used by a mixed-level cut bounded.
 */
void appendGeneratedVerticesToGraph(LodGraph* graph, Mesh* mesh,
        std::vector<GeneratedVertex> const& generated, uint32_t baseVertexCount,
        std::unordered_map<GeneratedVertexKey, uint32_t, GeneratedVertexKeyHash>* lookup,
        std::unordered_map<PositionKey, uint32_t, PositionKeyHash>* positions,
        std::vector<uint32_t>* positionIds, std::vector<uint32_t>* indices) {
    if (generated.empty()) {
        return;
    }
    bool const hasNormals = mesh->hasNormals();
    bool const hasUVs = mesh->hasUVs();
    bool const hasAO = mesh->hasAO();
    std::vector<uint32_t> localToGlobal;
    localToGlobal.reserve(generated.size());

    for (GeneratedVertex const& source: generated) {
        GeneratedVertex vertex = source;
        vertex.positionSource = resolvePositionId(*positionIds, source.positionSource);
        vertex.position =
                source.hasPosition ? source.position : mesh->positions[vertex.positionSource];
        vertex.hasPosition = true;
        GeneratedVertexKey const key = generatedVertexKey(vertex);
        auto const inserted = lookup->emplace(key, graph->vertexCount);
        if (inserted.second) {
            graph->generatedVertices.push_back(vertex);
            mesh->positions.push_back(vertex.position);
            if (hasNormals) {
                mesh->normals.push_back(vertex.normal);
            }
            if (hasUVs) {
                mesh->uvs.push_back(vertex.uv);
            }
            if (hasAO) {
                mesh->ao.push_back(vertex.ao);
            }
            PositionKey const positionKeyValue = positionKey(vertex.position);
            auto const positionInserted = positions->emplace(positionKeyValue, graph->vertexCount);
            positionIds->push_back(positionInserted.first->second);
            graph->vertexCount += 1;
        }
        localToGlobal.push_back(inserted.first->second);
    }

    for (uint32_t& index: *indices) {
        if (index < baseVertexCount) {
            continue;
        }
        size_t const local = size_t(index - baseVertexCount);
        if (local < localToGlobal.size()) {
            index = localToGlobal[local];
        }
    }
}

Sphere mergeSpheres(Sphere const& a, Sphere const& b) {
    math::float3 const delta = b.center - a.center;
    float const distance = length(delta);
    if (a.radius >= distance + b.radius) {
        return a;
    }
    if (b.radius >= distance + a.radius) {
        return b;
    }
    if (!(distance > 1e-6f)) {
        Sphere result = a;
        result.radius = std::max(a.radius, b.radius);
        return result;
    }
    float const radius = (a.radius + b.radius + distance) * 0.5f;
    Sphere result;
    result.center = a.center + delta * ((radius - a.radius) / distance);
    result.radius = radius;
    return result;
}

Cone mergeCones(Cone const& a, Cone const& b) {
    Cone result;
    result.apex = (a.apex + b.apex) * 0.5f;
    math::float3 const axis = a.axis + b.axis;
    float const axisLength = length(axis);
    result.axis = axisLength > 1e-6f ? axis / axisLength : a.axis;
    result.cutoff = std::min(a.cutoff, b.cutoff);
    return result;
}

struct TileProjection {
    math::float3 eye{};
    math::float3 forward{ 0.0f, 0.0f, -1.0f };
    math::float3 right{ 1.0f, 0.0f, 0.0f };
    math::float3 up{ 0.0f, 1.0f, 0.0f };
    float focal = 1.0f;
    float near = 0.01f;
    uint32_t tileSize = 16;
    uint32_t columns = 0;
    uint32_t rows = 0;
    bool valid = false;
};

struct TileRect {
    int32_t x0 = 0;
    int32_t y0 = 0;
    int32_t x1 = -1;
    int32_t y1 = -1;
};

TileProjection makeTileProjection(ViewCamera const& camera, uint32_t tileSize) {
    TileProjection projection;
    if (tileSize == 0 || camera.screenWidth == 0 || camera.screenHeight == 0) {
        return projection;
    }
    math::float3 const forwardVector = camera.target - camera.eye;
    float const forwardLength = length(forwardVector);
    if (!(forwardLength > 1e-6f)) {
        return projection;
    }
    math::float3 const forward = forwardVector / forwardLength;
    math::float3 const rightVector = cross(forward, camera.up);
    float const rightLength = length(rightVector);
    if (!(rightLength > 1e-6f)) {
        return projection;
    }
    projection.eye = camera.eye;
    projection.forward = forward;
    projection.right = rightVector / rightLength;
    projection.up = cross(projection.right, projection.forward);
    projection.focal = float(camera.screenHeight) /
            (2.0f * std::max(std::tan(camera.fovY * 0.5f), 1e-4f));
    projection.near = std::max(camera.near, 1e-4f);
    projection.tileSize = tileSize;
    projection.columns = (camera.screenWidth + tileSize - 1) / tileSize;
    projection.rows = (camera.screenHeight + tileSize - 1) / tileSize;
    projection.valid = true;
    return projection;
}

TileRect projectTileRect(Sphere const& sphere, TileProjection const& projection) {
    TileRect rect;
    if (!projection.valid || projection.columns == 0 || projection.rows == 0) {
        return rect;
    }
    math::float3 const delta = sphere.center - projection.eye;
    float const depth = dot(delta, projection.forward);
    if (depth <= projection.near) {
        rect.x0 = 0;
        rect.y0 = 0;
        rect.x1 = int32_t(projection.columns) - 1;
        rect.y1 = int32_t(projection.rows) - 1;
        return rect;
    }
    float const centerX = float(projection.columns * projection.tileSize) * 0.5f +
            dot(delta, projection.right) * projection.focal / depth;
    float const centerY = float(projection.rows * projection.tileSize) * 0.5f -
            dot(delta, projection.up) * projection.focal / depth;
    float const radius = sphere.radius * projection.focal / depth;
    int32_t const maxX = int32_t(projection.columns) - 1;
    int32_t const maxY = int32_t(projection.rows) - 1;
    rect.x0 = std::clamp(int32_t(std::floor((centerX - radius) / projection.tileSize)), 0, maxX);
    rect.y0 = std::clamp(int32_t(std::floor((centerY - radius) / projection.tileSize)), 0, maxY);
    rect.x1 = std::clamp(int32_t(std::floor((centerX + radius) / projection.tileSize)), 0, maxX);
    rect.y1 = std::clamp(int32_t(std::floor((centerY + radius) / projection.tileSize)), 0, maxY);
    if (rect.x1 < rect.x0 || rect.y1 < rect.y0) {
        return {};
    }
    return rect;
}

bool projectTilePoint(math::float3 const& point, TileProjection const& projection,
        float* x, float* y) {
    math::float3 const delta = point - projection.eye;
    float const depth = dot(delta, projection.forward);
    if (depth <= projection.near) {
        return false;
    }
    float const screenWidth = float(projection.columns * projection.tileSize);
    float const screenHeight = float(projection.rows * projection.tileSize);
    *x = screenWidth * 0.5f + dot(delta, projection.right) * projection.focal / depth;
    *y = screenHeight * 0.5f - dot(delta, projection.up) * projection.focal / depth;
    return true;
}

TileRect projectTriangleTileRect(math::float3 const& a, math::float3 const& b,
        math::float3 const& c, TileProjection const& projection) {
    TileRect rect;
    float x[3] = {};
    float y[3] = {};
    if (!projectTilePoint(a, projection, &x[0], &y[0]) ||
            !projectTilePoint(b, projection, &x[1], &y[1]) ||
            !projectTilePoint(c, projection, &x[2], &y[2])) {
        rect.x0 = 0;
        rect.y0 = 0;
        rect.x1 = int32_t(projection.columns) - 1;
        rect.y1 = int32_t(projection.rows) - 1;
        return rect;
    }
    float const minX = std::min({ x[0], x[1], x[2] });
    float const maxX = std::max({ x[0], x[1], x[2] });
    float const minY = std::min({ y[0], y[1], y[2] });
    float const maxY = std::max({ y[0], y[1], y[2] });
    int32_t const maxTileX = int32_t(projection.columns) - 1;
    int32_t const maxTileY = int32_t(projection.rows) - 1;
    rect.x0 = std::clamp(int32_t(std::floor(minX / projection.tileSize)), 0, maxTileX);
    rect.y0 = std::clamp(int32_t(std::floor(minY / projection.tileSize)), 0, maxTileY);
    rect.x1 = std::clamp(int32_t(std::floor(maxX / projection.tileSize)), 0, maxTileX);
    rect.y1 = std::clamp(int32_t(std::floor(maxY / projection.tileSize)), 0, maxTileY);
    if (rect.x1 < rect.x0 || rect.y1 < rect.y0) {
        return {};
    }
    return rect;
}

uint64_t tileCostForMembers(LodGraph const& graph, std::vector<uint32_t> const& members,
        std::vector<TileProjection> const& projections,
        std::vector<math::float3> const* positions, bool triangleAware) {
    uint64_t total = 0;
    for (TileProjection const& projection: projections) {
        std::vector<uint8_t> occupied(size_t(projection.columns) * projection.rows, 0);
        for (uint32_t member: members) {
            std::vector<uint32_t> const& indices = graph.nodes[member].indices;
            if (!triangleAware || positions == nullptr) {
                TileRect const rect = projectTileRect(graph.nodes[member].bounds, projection);
                for (int32_t y = rect.y0; y <= rect.y1; ++y) {
                    for (int32_t x = rect.x0; x <= rect.x1; ++x) {
                        occupied[size_t(y) * projection.columns + size_t(x)] = 1;
                    }
                }
                continue;
            }
            for (size_t i = 0; i + 2 < indices.size(); i += 3) {
                if (indices[i] >= positions->size() || indices[i + 1] >= positions->size() ||
                        indices[i + 2] >= positions->size()) {
                    continue;
                }
                TileRect const rect = projectTriangleTileRect((*positions)[indices[i]],
                        (*positions)[indices[i + 1]], (*positions)[indices[i + 2]], projection);
                for (int32_t y = rect.y0; y <= rect.y1; ++y) {
                    for (int32_t x = rect.x0; x <= rect.x1; ++x) {
                        occupied[size_t(y) * projection.columns + size_t(x)] = 1;
                    }
                }
            }
        }
        total += uint64_t(std::count(occupied.begin(), occupied.end(), uint8_t(1)));
    }
    return total;
}

std::vector<std::vector<uint32_t>> groupNodes(LodGraph const& graph,
        std::vector<uint32_t> const& current, uint32_t clustersPerNode, size_t vertexCount,
        std::vector<math::float3> const* positions,
        std::vector<uint32_t> const* positionIds, std::vector<int32_t>* lastOwner,
        std::vector<uint32_t>* touchedOwners, LodGroupingOptions const& grouping,
        Mesh const* qualityMesh, SimplifyOptions const* qualityOptions, float qualityRatio) {
    std::vector<std::vector<uint32_t>> groups;
    if (current.empty() || clustersPerNode <= 1) {
        for (uint32_t node: current) {
            groups.push_back({ node });
        }
        return groups;
    }

    size_t const count = current.size();
    std::vector<std::vector<uint32_t>> neighbors(count);
    std::vector<uint32_t> vertices;
    for (size_t c = 0; c < count; ++c) {
        LodGraphNode const& node = graph.nodes[current[c]];
        vertices.clear();
        vertices.reserve(node.indices.size());
        for (uint32_t vertex: node.indices) {
            if (positionIds != nullptr && vertex < positionIds->size()) {
                vertex = (*positionIds)[vertex];
            }
            if (vertex < vertexCount) {
                vertices.push_back(vertex);
            }
        }
        std::sort(vertices.begin(), vertices.end());
        vertices.erase(std::unique(vertices.begin(), vertices.end()), vertices.end());
        for (uint32_t vertex: vertices) {
            int32_t const previous = (*lastOwner)[vertex];
            if (previous < 0) {
                touchedOwners->push_back(vertex);
            }
            if (previous >= 0 && size_t(previous) != c) {
                neighbors[c].push_back(uint32_t(previous));
                neighbors[size_t(previous)].push_back(uint32_t(c));
            }
            (*lastOwner)[vertex] = int32_t(c);
        }
    }
    for (uint32_t vertex: *touchedOwners) {
        (*lastOwner)[vertex] = -1;
    }
    touchedOwners->clear();
    for (std::vector<uint32_t>& list: neighbors) {
        std::sort(list.begin(), list.end());
        list.erase(std::unique(list.begin(), list.end()), list.end());
    }

    std::vector<TileProjection> const projections = [&grouping]() {
        std::vector<TileProjection> result;
        if (!grouping.tileAware) {
            return result;
        }
        result.reserve(grouping.views.size());
        for (ViewCamera const& camera: grouping.views) {
            TileProjection const projection = makeTileProjection(camera, grouping.tileSize);
            if (projection.valid) {
                result.push_back(projection);
            }
        }
        return result;
    }();
    bool const useTileAwareGrouping = !projections.empty();
    bool const useQualityCostAwareGrouping = grouping.qualityCostAware && useTileAwareGrouping;
    bool const useBoundaryLengthAwareGrouping = grouping.boundaryLengthAware && useTileAwareGrouping;
    bool const useNormalConeAwareGrouping = grouping.normalConeAware;
    bool const useBoundaryPressureAwareGrouping = grouping.boundaryPressureAware;
    bool const useSimplificationAwareGrouping = grouping.simplificationAware &&
            qualityMesh != nullptr && qualityOptions != nullptr;
    bool const useGroupingGrowth = useTileAwareGrouping || useBoundaryPressureAwareGrouping ||
            useNormalConeAwareGrouping || useSimplificationAwareGrouping;
    std::vector<std::vector<uint32_t>> canonicalVertices;
    std::vector<uint32_t> canonicalUse;
    if (useBoundaryPressureAwareGrouping || useSimplificationAwareGrouping) {
        canonicalVertices.resize(count);
        canonicalUse.assign(vertexCount, 0);
        for (size_t c = 0; c < count; ++c) {
            std::vector<uint32_t>& verticesForNode = canonicalVertices[c];
            verticesForNode.reserve(graph.nodes[current[c]].indices.size());
            for (uint32_t vertex: graph.nodes[current[c]].indices) {
                if (positionIds != nullptr && vertex < positionIds->size()) {
                    vertex = (*positionIds)[vertex];
                }
                if (vertex < vertexCount) {
                    verticesForNode.push_back(vertex);
                }
            }
            std::sort(verticesForNode.begin(), verticesForNode.end());
            verticesForNode.erase(std::unique(verticesForNode.begin(), verticesForNode.end()),
                    verticesForNode.end());
            for (uint32_t vertex: verticesForNode) {
                canonicalUse[vertex] += 1;
            }
        }
    }
    std::vector<std::vector<uint64_t>> edgeKeys;
    if (useQualityCostAwareGrouping || useBoundaryLengthAwareGrouping ||
            useNormalConeAwareGrouping) {
        edgeKeys.resize(count);
        for (size_t c = 0; c < count; ++c) {
            std::vector<uint64_t>& edges = edgeKeys[c];
            std::vector<uint32_t> const& indices = graph.nodes[current[c]].indices;
            edges.reserve(indices.size());
            for (size_t i = 0; i + 2 < indices.size(); i += 3) {
                uint32_t vertices[3] = { indices[i], indices[i + 1], indices[i + 2] };
                for (uint32_t& vertex: vertices) {
                    if (positionIds != nullptr && vertex < positionIds->size()) {
                        vertex = (*positionIds)[vertex];
                    }
                }
                if (vertices[0] == vertices[1] || vertices[1] == vertices[2] ||
                        vertices[2] == vertices[0]) {
                    continue;
                }
                auto edge = [](uint32_t a, uint32_t b) {
                    if (a > b) {
                        std::swap(a, b);
                    }
                    return (uint64_t(a) << 32u) | uint64_t(b);
                };
                edges.push_back(edge(vertices[0], vertices[1]));
                edges.push_back(edge(vertices[1], vertices[2]));
                edges.push_back(edge(vertices[2], vertices[0]));
            }
            std::sort(edges.begin(), edges.end());
            edges.erase(std::unique(edges.begin(), edges.end()), edges.end());
        }
    }
    struct SimplificationScore {
        bool valid = false;
        float error = std::numeric_limits<float>::infinity();
        uint32_t uniqueVertices = std::numeric_limits<uint32_t>::max();
    };
    auto scoreSimplification = [&](std::vector<uint32_t> const& members) {
        SimplificationScore score;
        if (!useSimplificationAwareGrouping) {
            return score;
        }
        std::vector<uint32_t> combined;
        size_t indexCount = 0;
        for (uint32_t member: members) {
            indexCount += graph.nodes[member].indices.size();
        }
        if (indexCount < 6) {
            return score;
        }
        combined.reserve(indexCount);
        std::vector<uint32_t> memberUse(vertexCount, 0);
        for (uint32_t member: members) {
            std::vector<uint32_t> vertices = graph.nodes[member].indices;
            std::sort(vertices.begin(), vertices.end());
            vertices.erase(std::unique(vertices.begin(), vertices.end()), vertices.end());
            for (uint32_t vertex: vertices) {
                uint32_t const position = positionIds != nullptr && vertex < positionIds->size()
                        ? (*positionIds)[vertex] : vertex;
                if (position < memberUse.size()) {
                    memberUse[position] += 1;
                }
            }
            auto const& indices = graph.nodes[member].indices;
            combined.insert(combined.end(), indices.begin(), indices.end());
        }
        std::vector<uint8_t> locked(qualityMesh->positions.size(), 0);
        for (uint32_t member: members) {
            for (uint32_t vertex: graph.nodes[member].indices) {
                uint32_t const position = positionIds != nullptr && vertex < positionIds->size()
                        ? (*positionIds)[vertex] : vertex;
                if (position < canonicalUse.size() && position < memberUse.size() &&
                        canonicalUse[position] > memberUse[position] && vertex < locked.size()) {
                    locked[vertex] = 1;
                }
            }
        }
        SimplifyOptions local = *qualityOptions;
        local.levels = 1;
        local.lockedVertices = &locked;
        local.vertexPositionIds = positionIds;
        local.targetError = std::numeric_limits<float>::max();
        size_t const target = std::max<size_t>(3,
                (size_t(double(combined.size()) * double(qualityRatio)) / 3) * 3);
        LodLevel simplified;
        simplifyIndices(*qualityMesh, combined, target, local, &simplified, nullptr);
        if (!simplified.simplified || simplified.indices.size() >= combined.size()) {
            return score;
        }
        std::vector<uint32_t> unique = simplified.indices;
        std::sort(unique.begin(), unique.end());
        unique.erase(std::unique(unique.begin(), unique.end()), unique.end());
        score.valid = true;
        score.error = simplified.worldError;
        score.uniqueVertices = uint32_t(unique.size());
        return score;
    };
    std::vector<uint8_t> assigned(count, 0);
    using Candidate = std::pair<float, uint32_t>;
    std::priority_queue<Candidate, std::vector<Candidate>, std::greater<Candidate>> candidates;

    for (size_t seed = 0; seed < count; ++seed) {
        if (assigned[seed] != 0) {
            continue;
        }
        std::vector<uint32_t> members = { current[seed] };
        assigned[seed] = 1;
        auto enqueueNeighbors = [&](uint32_t local) {
            LodGraphNode const& node = graph.nodes[current[local]];
            for (uint32_t neighbor: neighbors[local]) {
                if (assigned[neighbor] != 0) {
                    continue;
                }
                LodGraphNode const& other = graph.nodes[current[neighbor]];
                if (other.materialId != node.materialId || other.submeshId != node.submeshId) {
                    continue;
                }
                math::float3 const delta = other.bounds.center - node.bounds.center;
                candidates.emplace(dot(delta, delta), neighbor);
            }
        };
        if (!useGroupingGrowth) {
            enqueueNeighbors(uint32_t(seed));

            while (members.size() < clustersPerNode && !candidates.empty()) {
                uint32_t const next = candidates.top().second;
                candidates.pop();
                if (assigned[next] != 0) {
                    continue;
                }
                assigned[next] = 1;
                members.push_back(current[next]);
                enqueueNeighbors(next);
            }
            while (!candidates.empty()) {
                candidates.pop();
            }
        } else {
            std::vector<uint32_t> tileCandidates;
            std::vector<uint8_t> queued(count, 0);
            std::vector<uint64_t> groupEdges;
            if (useQualityCostAwareGrouping || useBoundaryLengthAwareGrouping ||
                    useNormalConeAwareGrouping) {
                groupEdges = edgeKeys[seed];
            }
            auto coneEnvelope = [&graph](std::vector<uint32_t> const& group) {
                if (group.empty()) {
                    return 0.0f;
                }
                Cone merged = graph.nodes[group.front()].cone;
                for (size_t i = 1; i < group.size(); ++i) {
                    merged = mergeCones(merged, graph.nodes[group[i]].cone);
                }
                float envelope = 0.0f;
                for (uint32_t member: group) {
                    Cone const& cone = graph.nodes[member].cone;
                    float const axisDot = std::clamp(dot(merged.axis, cone.axis), -1.0f, 1.0f);
                    float const coneAngle = std::acos(std::clamp(cone.cutoff, -1.0f, 1.0f));
                    envelope = std::max(envelope, std::acos(axisDot) + coneAngle);
                }
                return envelope;
            };
            auto mergeEdges = [](std::vector<uint64_t> const& left,
                                      std::vector<uint64_t> const& right) {
                std::vector<uint64_t> merged;
                merged.reserve(left.size() + right.size());
                std::set_union(left.begin(), left.end(), right.begin(), right.end(),
                        std::back_inserter(merged));
                return merged;
            };
            auto enqueueTileNeighbors = [&](uint32_t local) {
                LodGraphNode const& node = graph.nodes[current[local]];
                for (uint32_t neighbor: neighbors[local]) {
                    if (assigned[neighbor] != 0 || queued[neighbor] != 0) {
                        continue;
                    }
                    LodGraphNode const& other = graph.nodes[current[neighbor]];
                    if (other.materialId != node.materialId || other.submeshId != node.submeshId) {
                        continue;
                    }
                    queued[neighbor] = 1;
                    tileCandidates.push_back(neighbor);
                }
            };
            enqueueTileNeighbors(uint32_t(seed));
            while (members.size() < clustersPerNode && !tileCandidates.empty()) {
                uint64_t const baseCost = useTileAwareGrouping
                        ? tileCostForMembers(graph, members, projections, positions,
                                grouping.triangleTileAware) : 0;
                float const baseCone = useNormalConeAwareGrouping ? coneEnvelope(members) : 0.0f;
                uint32_t best = UINT32_MAX;
                uint64_t bestDelta = std::numeric_limits<uint64_t>::max();
                uint64_t bestSharedEdges = 0;
                double bestSharedLength = -1.0;
                uint32_t bestUnlocked = 0;
                uint32_t bestExternal = std::numeric_limits<uint32_t>::max();
                float bestDistance = std::numeric_limits<float>::infinity();
                float bestConeDelta = std::numeric_limits<float>::infinity();
                bool bestSimplificationValid = false;
                float bestSimplificationError = std::numeric_limits<float>::infinity();
                uint32_t bestSimplificationVertices = std::numeric_limits<uint32_t>::max();
                math::float3 const anchor = graph.nodes[members.back()].bounds.center;
                for (uint32_t local: tileCandidates) {
                    if (assigned[local] != 0) {
                        continue;
                    }
                    std::vector<uint32_t> trial = members;
                    trial.push_back(current[local]);
                    uint64_t const delta = useTileAwareGrouping
                            ? tileCostForMembers(graph, trial, projections, positions,
                                    grouping.triangleTileAware) - baseCost : 0;
                    uint64_t sharedEdges = 0;
                    double sharedLength = 0.0;
                    if (useQualityCostAwareGrouping || useBoundaryLengthAwareGrouping ||
                            useNormalConeAwareGrouping) {
                        std::vector<uint64_t> overlap;
                        std::vector<uint64_t> const& candidateEdges = edgeKeys[local];
                        overlap.reserve(std::min(groupEdges.size(), candidateEdges.size()));
                        std::set_intersection(groupEdges.begin(), groupEdges.end(),
                                candidateEdges.begin(), candidateEdges.end(),
                                std::back_inserter(overlap));
                        sharedEdges = overlap.size();
                        if (useBoundaryLengthAwareGrouping && positions != nullptr) {
                            for (uint64_t edge: overlap) {
                                uint32_t const a = uint32_t(edge >> 32u);
                                uint32_t const b = uint32_t(edge & 0xffffffffu);
                                if (a < positions->size() && b < positions->size()) {
                                    sharedLength += length((*positions)[a] - (*positions)[b]);
                                }
                            }
                        }
                    }
                    float coneDelta = 0.0f;
                    if (useNormalConeAwareGrouping) {
                        coneDelta = std::max(0.0f, coneEnvelope(trial) - baseCone);
                    }
                    SimplificationScore const simplificationScore = scoreSimplification(trial);
                    math::float3 const offset = graph.nodes[current[local]].bounds.center - anchor;
                    float const distance = dot(offset, offset);
                    uint32_t unlocked = 0;
                    uint32_t external = 0;
                    if (useBoundaryPressureAwareGrouping) {
                        std::vector<uint32_t> const& candidateVertices = canonicalVertices[local];
                        for (uint32_t vertex: candidateVertices) {
                            uint32_t membersWithVertex = 0;
                            for (uint32_t member: members) {
                                size_t const memberIndex = size_t(std::find(current.begin(),
                                        current.end(), member) - current.begin());
                                if (std::binary_search(canonicalVertices[memberIndex].begin(),
                                        canonicalVertices[memberIndex].end(), vertex)) {
                                    membersWithVertex += 1;
                                }
                            }
                            if (membersWithVertex != 0) {
                                unlocked += 1;
                            }
                            if (canonicalUse[vertex] > membersWithVertex + 1) {
                                external += 1;
                            }
                        }
                    }
                    bool better = false;
                    if (useSimplificationAwareGrouping) {
                        better = best == UINT32_MAX ||
                                (simplificationScore.valid && !bestSimplificationValid) ||
                                (simplificationScore.valid == bestSimplificationValid &&
                                (simplificationScore.error < bestSimplificationError ||
                                (simplificationScore.error == bestSimplificationError &&
                                (simplificationScore.uniqueVertices < bestSimplificationVertices ||
                                (simplificationScore.uniqueVertices == bestSimplificationVertices &&
                                (delta < bestDelta || (delta == bestDelta &&
                                (distance < bestDistance ||
                                (distance == bestDistance && local < best)))))))));
                    } else if (useNormalConeAwareGrouping) {
                        better = best == UINT32_MAX || coneDelta < bestConeDelta ||
                                (coneDelta == bestConeDelta && (sharedEdges > bestSharedEdges ||
                                (sharedEdges == bestSharedEdges && (distance < bestDistance ||
                                (distance == bestDistance && local < best)))));
                    } else if (useBoundaryPressureAwareGrouping) {
                        better = best == UINT32_MAX || unlocked > bestUnlocked ||
                                (unlocked == bestUnlocked && (external < bestExternal ||
                                (external == bestExternal && (delta < bestDelta ||
                                (delta == bestDelta && (distance < bestDistance ||
                                (distance == bestDistance && local < best)))))));
                    } else if (useBoundaryLengthAwareGrouping) {
                        // Prefer candidates that release the most physical boundary per newly
                        // touched tile. The comparison is ratio-based and deterministic; no
                        // tuned scalar is introduced into the grouping decision.
                        double const left = sharedLength * double(bestDelta + 1);
                        double const right = bestSharedLength * double(delta + 1);
                        better = best == UINT32_MAX || left > right ||
                                (left == right && (sharedLength > bestSharedLength ||
                                (sharedLength == bestSharedLength &&
                                (delta < bestDelta || (delta == bestDelta &&
                                (distance < bestDistance ||
                                (distance == bestDistance && local < best)))))));
                    } else if (useQualityCostAwareGrouping) {
                        // Compare shared-edge release per newly touched tile exactly; no tuned
                        // scalar weight is introduced into the grouping decision.
                        uint64_t const left = sharedEdges * (bestDelta + 1);
                        uint64_t const right = bestSharedEdges * (delta + 1);
                        better = best == UINT32_MAX || left > right ||
                                (left == right && (sharedEdges > bestSharedEdges ||
                                (sharedEdges == bestSharedEdges &&
                                (delta < bestDelta || (delta == bestDelta &&
                                (distance < bestDistance ||
                                (distance == bestDistance && local < best)))))));
                    } else {
                        better = delta < bestDelta || (delta == bestDelta &&
                                (distance < bestDistance || (distance == bestDistance && local < best)));
                    }
                    if (better) {
                        best = local;
                        bestDelta = delta;
                        bestSharedEdges = sharedEdges;
                        bestSharedLength = sharedLength;
                        bestUnlocked = unlocked;
                        bestExternal = external;
                        bestDistance = distance;
                        bestConeDelta = coneDelta;
                        bestSimplificationValid = simplificationScore.valid;
                        bestSimplificationError = simplificationScore.error;
                        bestSimplificationVertices = simplificationScore.uniqueVertices;
                    }
                }
                if (best == UINT32_MAX) {
                    break;
                }
                tileCandidates.erase(std::remove(tileCandidates.begin(), tileCandidates.end(), best),
                        tileCandidates.end());
                assigned[best] = 1;
                members.push_back(current[best]);
                if (useQualityCostAwareGrouping || useBoundaryLengthAwareGrouping ||
                        useNormalConeAwareGrouping) {
                    groupEdges = mergeEdges(groupEdges, edgeKeys[best]);
                }
                enqueueTileNeighbors(best);
            }
        }
        groups.push_back(std::move(members));
    }
    return groups;
}

// Splits a rejected group into two spatially coherent halves. The halves are independent parent
// candidates, so a clean subset can still promote when the quality gate rejects the group
// because of one or two members. Every half goes through the same simplification and gates as a
// whole group; this only changes the candidate partition.
void splitGroupMembers(LodGraph const& graph, std::vector<uint32_t> const& members,
        std::vector<uint32_t> const* positionIds, bool boundaryAware,
        std::vector<uint32_t>* first, std::vector<uint32_t>* second) {
    first->clear();
    second->clear();
    if (members.size() < 2) {
        first->insert(first->end(), members.begin(), members.end());
        return;
    }
    auto sortedForAxis = [&graph, &members](int axis) {
        std::vector<uint32_t> sorted = members;
        std::stable_sort(sorted.begin(), sorted.end(), [&graph, axis](uint32_t a, uint32_t b) {
            math::float3 const& ca = graph.nodes[a].bounds.center;
            math::float3 const& cb = graph.nodes[b].bounds.center;
            float const va = axis == 0 ? ca.x : (axis == 1 ? ca.y : ca.z);
            float const vb = axis == 0 ? cb.x : (axis == 1 ? cb.y : cb.z);
            if (va != vb) {
                return va < vb;
            }
            return a < b;
        });
        return sorted;
    };
    if (!boundaryAware) {
        math::float3 lo = graph.nodes[members[0]].bounds.center;
        math::float3 hi = lo;
        for (uint32_t member: members) {
            math::float3 const& center = graph.nodes[member].bounds.center;
            lo = min(lo, center);
            hi = max(hi, center);
        }
        math::float3 const extent = hi - lo;
        int axis = 0;
        if (extent.y > extent.x && extent.y >= extent.z) {
            axis = 1;
        } else if (extent.z > extent.x && extent.z > extent.y) {
            axis = 2;
        }
        std::vector<uint32_t> const sorted = sortedForAxis(axis);
        size_t const half = sorted.size() / 2;
        first->insert(first->end(), sorted.begin(), sorted.begin() + half);
        second->insert(second->end(), sorted.begin() + half, sorted.end());
        return;
    }

    std::vector<std::vector<uint32_t>> vertices(members.size());
    for (size_t i = 0; i < members.size(); ++i) {
        vertices[i] = graph.nodes[members[i]].indices;
        for (uint32_t& vertex: vertices[i]) {
            if (positionIds != nullptr && vertex < positionIds->size()) {
                vertex = (*positionIds)[vertex];
            }
        }
        std::sort(vertices[i].begin(), vertices[i].end());
        vertices[i].erase(std::unique(vertices[i].begin(), vertices[i].end()), vertices[i].end());
    }
    std::vector<std::vector<uint32_t>> shared(members.size(),
            std::vector<uint32_t>(members.size(), 0));
    for (size_t i = 0; i < members.size(); ++i) {
        for (size_t j = i + 1; j < members.size(); ++j) {
            std::vector<uint32_t> overlap;
            std::set_intersection(vertices[i].begin(), vertices[i].end(), vertices[j].begin(),
                    vertices[j].end(), std::back_inserter(overlap));
            shared[i][j] = shared[j][i] = uint32_t(overlap.size());
        }
    }
    std::vector<uint32_t> best;
    uint64_t bestCross = std::numeric_limits<uint64_t>::max();
    uint64_t bestBalance = std::numeric_limits<uint64_t>::max();
    int bestAxis = 0;
    size_t bestCut = members.size() / 2;
    for (int axis = 0; axis < 3; ++axis) {
        std::vector<uint32_t> const sorted = sortedForAxis(axis);
        std::vector<uint32_t> order;
        order.reserve(sorted.size());
        for (uint32_t member: sorted) {
            order.push_back(uint32_t(std::find(members.begin(), members.end(), member) -
                    members.begin()));
        }
        std::vector<uint64_t> prefix(members.size() + 1, 0);
        for (size_t i = 0; i < order.size(); ++i) {
            prefix[i + 1] = prefix[i] + graph.nodes[members[order[i]]].baseTriangles;
        }
        for (size_t cut = 1; cut < order.size(); ++cut) {
            uint64_t cross = 0;
            for (size_t i = 0; i < cut; ++i) {
                for (size_t j = cut; j < order.size(); ++j) {
                    cross += shared[order[i]][order[j]];
                }
            }
            uint64_t const left = prefix[cut];
            uint64_t const right = prefix.back() - left;
            uint64_t const balance = left > right ? left - right : right - left;
            if (cross < bestCross || (cross == bestCross &&
                    (balance < bestBalance || (balance == bestBalance &&
                    (axis < bestAxis || (axis == bestAxis && cut < bestCut)))))) {
                bestCross = cross;
                bestBalance = balance;
                bestAxis = axis;
                bestCut = cut;
                best = order;
            }
        }
    }
    if (best.empty()) {
        best = std::vector<uint32_t>(members.size());
        std::iota(best.begin(), best.end(), 0u);
    }
    for (size_t i = 0; i < best.size(); ++i) {
        (i < bestCut ? first : second)->push_back(members[best[i]]);
    }
}

struct CameraBasis {
    math::float3 forward;
    math::float3 right;
    math::float3 up;
    float tanHalfFovY = 1.0f;
    float aspect = 1.0f;
    bool valid = false;
};

CameraBasis makeBasis(ViewCamera const& camera) {
    CameraBasis basis;
    math::float3 forward = camera.target - camera.eye;
    float const forwardLength = length(forward);
    if (!(forwardLength > 1e-6f)) {
        return basis;
    }
    basis.forward = forward / forwardLength;
    math::float3 right = cross(basis.forward, camera.up);
    float const rightLength = length(right);
    if (!(rightLength > 1e-6f)) {
        return basis;
    }
    basis.right = right / rightLength;
    basis.up = cross(basis.right, basis.forward);
    basis.tanHalfFovY = std::max(std::tan(camera.fovY * 0.5f), 1e-4f);
    basis.aspect = float(camera.screenWidth) / float(std::max(camera.screenHeight, 1u));
    basis.valid = true;
    return basis;
}

bool sphereOutsideFrustum(Sphere const& sphere, ViewCamera const& camera,
        CameraBasis const& basis) {
    math::float3 const d = sphere.center - camera.eye;
    float const depth = dot(d, basis.forward);
    if (depth + sphere.radius < camera.near || depth - sphere.radius > camera.far) {
        return true;
    }
    // The side plane normals have length sqrt(1 + tanHalfFov^2).
    float const tanX = basis.tanHalfFovY * basis.aspect;
    float const tanY = basis.tanHalfFovY;
    return std::abs(dot(d, basis.right)) - depth * tanX >
                   sphere.radius * std::sqrt(1.0f + tanX * tanX) ||
           std::abs(dot(d, basis.up)) - depth * tanY >
                   sphere.radius * std::sqrt(1.0f + tanY * tanY);
}

float screenErrorForNode(LodGraphNode const& node, ScreenErrorProjection const& projection) {
    return screenSpaceErrorForSphere(node.accumulatedError, node.bounds, projection);
}

// Per-camera quantities that do not depend on the selected error threshold. The ratio solver
// evaluates dozens of thresholds, so computing these once per selection keeps the binary
// search from repeating the same frustum and projection work for every pass.
struct NodeMetrics {
    std::vector<float> screenError;
    std::vector<uint8_t> culled;
};

NodeMetrics makeNodeMetrics(LodGraph const& graph, ViewCamera const& camera,
        CameraBasis const& basis) {
    NodeMetrics metrics;
    metrics.screenError.resize(graph.nodes.size(), 0.0f);
    metrics.culled.resize(graph.nodes.size(), 0);
    ScreenErrorProjection const projection = makeScreenErrorProjection(camera);
    for (size_t i = 0; i < graph.nodes.size(); ++i) {
        LodGraphNode const& node = graph.nodes[i];
        if (basis.valid && sphereOutsideFrustum(node.bounds, camera, basis)) {
            metrics.culled[i] = 1;
        } else if (basis.valid) {
            metrics.screenError[i] = screenErrorForNode(node, projection);
        }
    }
    return metrics;
}

struct CutAtError {
    std::vector<uint32_t> nodes;
    uint64_t triangles = 0;
    uint64_t culledTriangles = 0;
};

// Adds one node whole, without looking at its children. Used when a cut is expanded: the
// parent is replaced by its immediate children, and each child is either drawn or culled.
void collectWholeNode(LodGraph const& graph, NodeMetrics const& metrics, uint32_t nodeId,
        CutAtError* cut) {
    LodGraphNode const& node = graph.nodes[nodeId];
    if (metrics.culled[nodeId] != 0) {
        cut->culledTriangles += node.baseTriangles;
        return;
    }
    cut->nodes.push_back(nodeId);
    cut->triangles += node.triangleCount();
}

// The minimum-triangle cut whose worst screen error is at most `thresholdPx`. Keeping a node
// is always cheaper than keeping its children, so the greedy decision is exact: descend only
// where the node itself is too coarse for the requested quality.
void collectCutAtError(LodGraph const& graph, NodeMetrics const& metrics, float thresholdPx,
        uint32_t nodeId, CutAtError* cut) {
    LodGraphNode const& node = graph.nodes[nodeId];
    if (metrics.culled[nodeId] != 0) {
        cut->culledTriangles += node.baseTriangles;
        return;
    }
    if (!node.children.empty() && metrics.screenError[nodeId] > thresholdPx) {
        for (uint32_t child: node.children) {
            collectCutAtError(graph, metrics, thresholdPx, child, cut);
        }
        return;
    }
    cut->nodes.push_back(nodeId);
    cut->triangles += node.triangleCount();
}

float cutWorstScreenError(NodeMetrics const& metrics, std::vector<uint32_t> const& nodes);

CutAtError cutAtError(LodGraph const& graph, NodeMetrics const& metrics, float thresholdPx) {
    CutAtError cut;
    std::unordered_map<uint32_t, std::vector<uint32_t>> alternatives;
    for (uint32_t root: graph.roots) {
        uint32_t const group = graph.nodes[root].alternativeGroup;
        if (group == 0) {
            collectCutAtError(graph, metrics, thresholdPx, root, &cut);
            continue;
        }
        alternatives[group].push_back(root);
    }
    for (auto const& entry: alternatives) {
        CutAtError best;
        float bestWorst = std::numeric_limits<float>::max();
        bool found = false;
        for (uint32_t root: entry.second) {
            CutAtError candidate;
            collectCutAtError(graph, metrics, thresholdPx, root, &candidate);
            float const worst = candidate.nodes.empty() ? 0.0f :
                    cutWorstScreenError(metrics, candidate.nodes);
            if (!found || worst < bestWorst - 1e-5f ||
                    (worst <= bestWorst + 1e-5f && candidate.triangles < best.triangles)) {
                best = std::move(candidate);
                bestWorst = worst;
                found = true;
            }
        }
        if (!found) {
            continue;
        }
        cut.nodes.insert(cut.nodes.end(), best.nodes.begin(), best.nodes.end());
        cut.triangles += best.triangles;
        cut.culledTriangles += best.culledTriangles;
    }
    return cut;
}

float cutWorstScreenError(NodeMetrics const& metrics, std::vector<uint32_t> const& nodes) {
    float worst = 0.0f;
    for (uint32_t nodeId: nodes) {
        worst = std::max(worst, metrics.screenError[nodeId]);
    }
    return worst;
}

/**
 * Spends the remaining triangle budget on the cut that lowers the worst error least slowly.
 *
 * The binary search above already finds the cut with the optimal worst-case error for a given
 * triangle budget. Because that cut is discrete it often leaves budget unused, so this pass
 * expands nodes one at a time, preferring the expansion that removes the largest local error,
 * and never accepts an expansion that would make the worst error worse. That is what lets a
 * 50% saving request land near 50% instead of at the next coarse hierarchy step.
 */
void refineCutWithinBudget(LodGraph const& graph, NodeMetrics const& metrics, uint64_t budget,
        float stopAtErrorPx, CutAtError* cut) {
    for (size_t iteration = 0; iteration <= graph.nodes.size(); ++iteration) {
        float const currentWorst = cutWorstScreenError(metrics, cut->nodes);
        if (currentWorst <= stopAtErrorPx) {
            break;
        }

        // Only the worst and second worst node matter when one node is replaced: removing any
        // other node leaves the worst untouched. Caching those two avoids rebuilding the cut
        // for every candidate, which would be quadratic on a deep hierarchy.
        float worst = 0.0f;
        float secondWorst = 0.0f;
        size_t worstIndex = SIZE_MAX;
        for (size_t i = 0; i < cut->nodes.size(); ++i) {
            float const error = metrics.screenError[cut->nodes[i]];
            if (error > worst) {
                secondWorst = worst;
                worst = error;
                worstIndex = i;
            } else if (error > secondWorst) {
                secondWorst = error;
            }
        }

        size_t bestIndex = SIZE_MAX;
        float bestLocalGain = -std::numeric_limits<float>::max();
        CutAtError bestExpansion;
        for (size_t i = 0; i < cut->nodes.size(); ++i) {
            LodGraphNode const& node = graph.nodes[cut->nodes[i]];
            if (node.children.empty()) {
                continue;
            }
            CutAtError expanded;
            for (uint32_t child: node.children) {
                collectWholeNode(graph, metrics, child, &expanded);
            }
            int64_t const delta = int64_t(expanded.triangles) - int64_t(node.triangleCount());
            if (delta > 0 && uint64_t(delta) > budget - std::min(budget, cut->triangles)) {
                continue;
            }
            uint64_t const newTriangles =
                    cut->triangles - node.triangleCount() + expanded.triangles;
            if (newTriangles > budget) {
                continue;
            }

            // The node being replaced is no longer in the cut, so the new worst is the larger
            // of the untouched part of the cut and the expanded children.
            float const remainingWorst = i == worstIndex ? secondWorst : worst;
            float const childWorst = cutWorstScreenError(metrics, expanded.nodes);
            if (std::max(remainingWorst, childWorst) > currentWorst + 1e-4f) {
                continue;
            }

            float const nodeError = metrics.screenError[cut->nodes[i]];
            float const localGain = nodeError - childWorst;
            if (localGain > bestLocalGain + 1e-5f) {
                bestLocalGain = localGain;
                bestIndex = i;
                bestExpansion = std::move(expanded);
            }
        }
        if (bestIndex == SIZE_MAX) {
            break;
        }

        cut->triangles = cut->triangles - graph.nodes[cut->nodes[bestIndex]].triangleCount() +
                         bestExpansion.triangles;
        cut->culledTriangles += bestExpansion.culledTriangles;
        cut->nodes.erase(cut->nodes.begin() + bestIndex);
        cut->nodes.insert(cut->nodes.end(), bestExpansion.nodes.begin(), bestExpansion.nodes.end());
    }
}

LodGraphSelection selectionFromCut(LodGraph const& graph, NodeMetrics const& metrics,
        CutAtError const& cut) {
    LodGraphSelection selection;
    selection.baseTriangles = graph.baseTriangles;
    selection.culledTriangles = cut.culledTriangles;
    selection.nodesPerLevel.assign(graph.levelCount, 0);
    selection.trianglesPerLevel.assign(graph.levelCount, 0);
    selection.nodes = cut.nodes;
    for (uint32_t nodeId: cut.nodes) {
        LodGraphNode const& node = graph.nodes[nodeId];
        selection.screenErrorPerNode.push_back(metrics.screenError[nodeId]);
        selection.nodesPerLevel[node.level] += 1;
    }

    // Two independently simplified clusters can both produce the same triangle at a shared
    // border, and a SeamSimplifier output can contain coincident faces built from different
    // attribute vertices at one position. Each node is clean on its own by index, so the
    // per-node quality gate cannot see either case. Deduplicate the assembled cut by canonical
    // position ids: the remaining copy covers the same surface, and removing the extra faces
    // also removes the false non-manifold edges they create.
    auto const positionOf = [&graph](uint32_t vertex) {
        return vertex < graph.positionIds.size() ? graph.positionIds[vertex] : vertex;
    };
    // Open addressing keeps the test allocation-free per face. Keys are sorted so the result
    // ignores winding, matching the previous duplicate definition.
    struct TriangleSet {
        struct Slot {
            uint32_t a = UINT32_MAX;
            uint32_t b = 0;
            uint32_t c = 0;
        };
        std::vector<Slot> slots = std::vector<Slot>(1024);
        size_t count = 0;

        static uint64_t hash(uint32_t a, uint32_t b, uint32_t c) noexcept {
            uint64_t h = uint64_t(a) * 0x9e3779b185ebca87ull;
            h ^= uint64_t(b) * 0xc2b2ae3d27d4eb4full;
            h ^= uint64_t(c) * 0x165667b19e3779f9ull;
            h ^= h >> 33;
            h *= 0xff51afd7ed558ccdull;
            h ^= h >> 33;
            return h;
        }

        bool insert(uint32_t a, uint32_t b, uint32_t c) {
            uint32_t const lo = std::min({ a, b, c });
            uint32_t const hi = std::max({ a, b, c });
            uint32_t const mid = a + b + c - lo - hi;
            if ((count + 1) * 2 > slots.size()) {
                grow();
            }
            size_t const mask = slots.size() - 1;
            size_t index = size_t(hash(lo, mid, hi)) & mask;
            while (true) {
                Slot& slot = slots[index];
                if (slot.a == UINT32_MAX) {
                    slot = { lo, mid, hi };
                    ++count;
                    return true;
                }
                if (slot.a == lo && slot.b == mid && slot.c == hi) {
                    return false;
                }
                index = (index + 1) & mask;
            }
        }

        void clear() {
            std::fill(slots.begin(), slots.end(), Slot{});
            count = 0;
        }

    private:
        void grow() {
            std::vector<Slot> old = std::move(slots);
            slots.assign(old.size() * 2, Slot{});
            count = 0;
            for (Slot const& slot: old) {
                if (slot.a != UINT32_MAX) {
                    insert(slot.a, slot.b, slot.c);
                }
            }
        }
    };

    // Ratio selection evaluates many cuts back to back. Reuse the table so a slider drag does
    // not allocate a fresh hash set for every threshold.
    thread_local TriangleSet seenFaces;
    seenFaces.clear();
    std::vector<uint32_t> indices;
    std::vector<uint32_t> materialIds;
    std::vector<uint32_t> submeshIds;
    indices.reserve(cut.triangles * 3);
    materialIds.reserve(cut.triangles);
    submeshIds.reserve(cut.triangles);
    for (uint32_t nodeId: cut.nodes) {
        LodGraphNode const& node = graph.nodes[nodeId];
        for (size_t t = 0; t < node.triangleCount(); ++t) {
            uint32_t const a = node.indices[t * 3 + 0];
            uint32_t const b = node.indices[t * 3 + 1];
            uint32_t const c = node.indices[t * 3 + 2];
            if (a == b || b == c || c == a) {
                continue;
            }
            if (!seenFaces.insert(positionOf(a), positionOf(b), positionOf(c))) {
                continue;
            }
            indices.push_back(a);
            indices.push_back(b);
            indices.push_back(c);
            materialIds.push_back(node.materialId);
            submeshIds.push_back(node.submeshId);
            selection.trianglesPerLevel[node.level] += 1;
            selection.selectedTriangles += 1;
        }
    }
    selection.indices = std::move(indices);
    selection.materialIds = std::move(materialIds);
    selection.submeshIds = std::move(submeshIds);
    return selection;
}

LodGraphSelection selectImpl(LodGraph const& graph, ViewCamera const& camera, float thresholdPx) {
    CameraBasis const basis = makeBasis(camera);
    NodeMetrics const metrics = makeNodeMetrics(graph, camera, basis);
    return selectionFromCut(graph, metrics, cutAtError(graph, metrics, thresholdPx));
}

} // anonymous namespace

LodGraph buildLodGraph(Mesh const& mesh, LodGraphOptions const& options,
        LodGraphBuildStats* stats) {
    using Clock = std::chrono::steady_clock;
    auto const buildStart = Clock::now();
    auto secondsSince = [](Clock::time_point start) {
        return std::chrono::duration<double>(Clock::now() - start).count();
    };
    if (stats != nullptr) {
        *stats = {};
    }
    if (options.diagnostics != nullptr) {
        *options.diagnostics = {};
    }

    LodGraph graph;
    if (mesh.empty() || options.levels == 0) {
        if (stats != nullptr) {
            stats->totalSeconds = secondsSince(buildStart);
        }
        return graph;
    }

    auto const clusterizeStart = Clock::now();
    ClusterSet const clusters = clusterize(mesh, options.clusterize);
    if (stats != nullptr) {
        stats->clusterizeSeconds = secondsSince(clusterizeStart);
    }

    auto const leafSetupStart = Clock::now();
    uint32_t const sourceVertexCount = uint32_t(mesh.positions.size());
    graph.vertexCount = sourceVertexCount;
    Mesh graphMesh = mesh;
    std::vector<uint32_t> graphPositionIds(sourceVertexCount);
    std::unordered_map<PositionKey, uint32_t, PositionKeyHash> graphPositions;
    graphPositions.reserve(sourceVertexCount * 2);
    for (uint32_t i = 0; i < sourceVertexCount; ++i) {
        auto const inserted = graphPositions.emplace(positionKey(graphMesh.positions[i]), i);
        graphPositionIds[i] = inserted.first->second;
    }
    std::unordered_map<GeneratedVertexKey, uint32_t, GeneratedVertexKeyHash> generatedLookup;
    generatedLookup.reserve(1024);
    graph.levelCount = 1;
    graph.nodes.reserve(clusters.clusters.size() * 2);
    graph.leaves.reserve(clusters.clusters.size());
    // Build-time provenance for the source-backed parent experiment. Each graph node keeps the
    // ids of its descendant leaves; leaf source indices are copied only when a parent is built.
    // This is intentionally local construction state and is never serialized.
    std::vector<std::vector<uint32_t>> sourceLeafRegions;
    sourceLeafRegions.reserve(clusters.clusters.size() * 2);
    for (Cluster const& cluster: clusters.clusters) {
        LodGraphNode node;
        node.level = 0;
        node.indices = cluster.indices;
        node.bounds = cluster.bounds;
        node.cone = cluster.cone;
        node.materialId = cluster.materialId;
        node.submeshId = cluster.submeshId;
        node.baseTriangles = cluster.triangleCount();
        node.topology = measureTopology(mesh, node.indices);
        node.simplified = false;
        graph.baseTriangles += node.baseTriangles;
        graph.leaves.push_back(uint32_t(graph.nodes.size()));
        graph.nodes.push_back(std::move(node));
        sourceLeafRegions.push_back({ uint32_t(graph.leaves.back()) });
    }

    // A vertex referenced by more than one leaf is a seam vertex. Per-cluster chains must not
    // move or rewrite such a vertex, otherwise both sides can collapse into the same chord and
    // the assembled cut contains overlapping triangles and non-manifold edges.
    std::vector<uint32_t> vertexLeafUse(sourceVertexCount, 0);
    {
        std::vector<uint32_t> vertices;
        for (uint32_t leaf: graph.leaves) {
            vertices = graph.nodes[leaf].indices;
            std::sort(vertices.begin(), vertices.end());
            vertices.erase(std::unique(vertices.begin(), vertices.end()), vertices.end());
            for (uint32_t vertex: vertices) {
                vertexLeafUse[graphPositionIds[vertex]] += 1;
            }
        }
    }
    std::vector<uint8_t> sharedVertexMask(sourceVertexCount, 0);
    for (size_t v = 0; v < vertexLeafUse.size(); ++v) {
        sharedVertexMask[v] = vertexLeafUse[graphPositionIds[v]] > 1 ? 1 : 0;
    }
    if (stats != nullptr) {
        stats->leafSetupSeconds = secondsSince(leafSetupStart);
    }

    // Per-cluster chains. A hierarchy that only merges neighbouring clusters cannot reduce a
    // chart that has no neighbours at all, and imports with many UV/normal seams produce a lot
    // of those (a monkey OBJ is a good example: most of its charts are isolated). Giving each
    // cluster its own coarse variants keeps those charts reducible and, just as importantly,
    // adds fine-grained cuts between the group levels so a triangle budget can be met closely.
    auto const clusterChainStart = Clock::now();
    SimplifyOptions clusterOptions = options.simplify;
    clusterOptions.lockedVertices = &sharedVertexMask;
    std::vector<ClusterLods> const clusterLods = simplifyClusters(mesh, clusters, clusterOptions,
            stats != nullptr ? &stats->clusterSimplify : nullptr);
    std::vector<uint32_t> chainTops;
    chainTops.reserve(graph.leaves.size());
    uint32_t maxChainLevel = 0;
    for (size_t c = 0; c < graph.leaves.size(); ++c) {
        uint32_t previous = graph.leaves[c];
        ClusterLods const& lods = clusterLods[c];
        for (size_t l = 1; l < lods.levels.size(); ++l) {
            LodLevel const& level = lods.levels[l];
            if (!level.simplified || level.indices.size() >= graph.nodes[previous].indices.size()) {
                break;
            }
            std::vector<uint32_t> nodeIndices = level.indices;
            appendGeneratedVerticesToGraph(&graph, &graphMesh, level.generatedVertices,
                    sourceVertexCount, &generatedLookup, &graphPositions, &graphPositionIds,
                    &nodeIndices);
            LodGraphNode node;
            node.level = uint32_t(l);
            node.children = { previous };
            node.indices = std::move(nodeIndices);
            node.bounds = graph.nodes[graph.leaves[c]].bounds;
            node.cone = graph.nodes[graph.leaves[c]].cone;
            node.materialId = level.materialId;
            node.submeshId = level.submeshId;
            // Every cluster level is simplified from the original cluster and measured
            // against it, so the reported error is already absolute with respect to the
            // leaf. Adding the previous level's error would double count it.
            node.accumulatedError = level.worldError;
            node.selfError =
                    std::max(0.0f, level.worldError - graph.nodes[previous].accumulatedError);
            node.topology = level.topology;
            node.attributes = level.attributes;
            node.simplified = true;
            node.baseTriangles = graph.nodes[graph.leaves[c]].baseTriangles;

            uint32_t const id = uint32_t(graph.nodes.size());
            graph.nodes[previous].parent = id;
            graph.nodes.push_back(std::move(node));
            sourceLeafRegions.push_back(sourceLeafRegions[graph.leaves[c]]);
            previous = id;
            maxChainLevel = std::max(maxChainLevel, uint32_t(l));
        }
        chainTops.push_back(previous);
        if (stats != nullptr) {
            stats->clusterSimplifyCalls += 1;
            for (LodLevel const& level: lods.levels) {
                if (level.simplified) {
                    stats->clusterSimplifyAccepted += 1;
                    stats->clusterSimplifyAttempts += level.attempts;
                }
            }
        }
    }
    graph.levelCount = std::max(graph.levelCount, maxChainLevel + 1);
    if (stats != nullptr) {
        stats->clusterChainSeconds = secondsSince(clusterChainStart);
    }

    std::vector<uint32_t> current = std::move(chainTops);
    SimplifyOptions simplifyOptions = options.simplify;
    static std::atomic<uint64_t> nextMeshCacheEpoch{ 1 };
    simplifyOptions.levels = 1;
    simplifyOptions.qualityAttempts = std::max(1u, options.simplify.qualityAttempts);
    // A group contains both sides of its internal UV/normal seams. Pair their boundary
    // collapses so the group can reduce past the old 1/3-barrier without opening a crack.
    simplifyOptions.seamCollapse = true;

    std::vector<int32_t> groupLastOwner(sourceVertexCount, -1);
    std::vector<uint32_t> groupTouchedOwners;

    for (uint32_t depth = 0; depth < options.levels && !current.empty(); ++depth) {
        // Committing the previous level can append vertex attributes to graphMesh. The cached
        // quality-gate snapshot is immutable only within a level, including read-only trials.
        // Reusing its epoch across levels made serial workers validate against a stale mesh.
        simplifyOptions.meshCacheEpoch = nextMeshCacheEpoch.fetch_add(1, std::memory_order_relaxed);
        uint32_t const level = maxChainLevel + 1 + depth;
        uint32_t const levelVertexCount = graph.vertexCount;
        auto const groupBuildStart = Clock::now();
        std::vector<std::vector<uint32_t>> groups =
                groupNodes(graph, current, std::max(2u, options.clustersPerNode), sourceVertexCount,
                        &graphMesh.positions, &graphPositionIds, &groupLastOwner,
                        &groupTouchedOwners, options.grouping, &graphMesh, &simplifyOptions,
                        options.ratio);
        struct GroupBuildResult {
            bool candidate = false;
            bool promoted = false;
            uint32_t attempts = 0;
            uint64_t seamLockedVertices = 0;
            std::vector<GeneratedVertex> generatedVertices;
            LodGraphNode parent;
            SimplifyProfile profile;
            LodGroupObservation observation;
        };
        auto buildGroup = [&](std::vector<uint32_t> const& members) {
            GroupBuildResult result;
            if (options.diagnostics != nullptr) {
                result.profile.rejectedMaskCounts =
                        std::make_shared<std::array<uint64_t, 32>>();
            }
            if (members.empty()) {
                return result;
            }
            result.candidate = true;

            thread_local std::vector<uint32_t> memberUse;
            thread_local std::vector<uint32_t> memberTouched;
            thread_local std::vector<uint8_t> groupLockMask;
            thread_local std::vector<uint32_t> groupLocked;
            if (memberUse.size() != sourceVertexCount) {
                memberUse.assign(sourceVertexCount, 0);
            }
            if (groupLockMask.size() != levelVertexCount) {
                groupLockMask.assign(levelVertexCount, 0);
            }
            for (uint32_t vertex: groupLocked) {
                groupLockMask[vertex] = 0;
            }
            groupLocked.clear();
            memberTouched.clear();

            // The ordinary path simplifies the already-built child geometry. The research
            // source-backed path keeps the same target budget but reconstructs the input from
            // the original triangles covered by the group's descendant leaves, preventing
            // geometric error from accumulating level after level.
            std::vector<uint32_t> currentCombined;
            size_t combinedSize = 0;
            for (uint32_t member: members) {
                combinedSize += graph.nodes[member].indices.size();
            }
            currentCombined.reserve(combinedSize);
            for (uint32_t member: members) {
                auto const& indices = graph.nodes[member].indices;
                currentCombined.insert(currentCombined.end(), indices.begin(), indices.end());
            }
            std::vector<uint32_t> combined = currentCombined;
            if (options.sourceBackedParents) {
                size_t sourceSize = 0;
                for (uint32_t member: members) {
                    for (uint32_t leaf: sourceLeafRegions[member]) {
                        sourceSize += graph.nodes[leaf].indices.size();
                    }
                }
                combined.clear();
                combined.reserve(sourceSize);
                for (uint32_t member: members) {
                    for (uint32_t leaf: sourceLeafRegions[member]) {
                        auto const& indices = graph.nodes[leaf].indices;
                        combined.insert(combined.end(), indices.begin(), indices.end());
                    }
                }
            }

            auto positionOf = [&graphPositionIds](uint32_t vertex) {
                return vertex < graphPositionIds.size() ? graphPositionIds[vertex] : vertex;
            };
            std::vector<uint32_t> memberVertices;
            for (uint32_t member: members) {
                std::vector<uint32_t> vertices;
                if (options.sourceBackedParents) {
                    for (uint32_t leaf: sourceLeafRegions[member]) {
                        auto const& leafIndices = graph.nodes[leaf].indices;
                        vertices.insert(vertices.end(), leafIndices.begin(), leafIndices.end());
                    }
                } else {
                    vertices = graph.nodes[member].indices;
                }
                std::sort(vertices.begin(), vertices.end());
                vertices.erase(std::unique(vertices.begin(), vertices.end()), vertices.end());
                for (uint32_t vertex: vertices) {
                    uint32_t const position = positionOf(vertex);
                    if (position >= sourceVertexCount) {
                        continue;
                    }
                    if (memberUse[position] == 0) {
                        memberTouched.push_back(position);
                    }
                    memberUse[position] += 1;
                    memberVertices.push_back(vertex);
                }
            }
            for (uint32_t vertex: memberVertices) {
                uint32_t const position = positionOf(vertex);
                if (position < sourceVertexCount && vertexLeafUse[position] > memberUse[position]) {
                    groupLockMask[vertex] = 1;
                    groupLocked.push_back(vertex);
                }
            }
            for (uint32_t position: memberTouched) {
                memberUse[position] = 0;
            }
            memberTouched.clear();
            result.seamLockedVertices = groupLocked.size();
            if (options.diagnostics != nullptr) {
                result.observation.level = level;
                result.observation.members = members;
                result.observation.inputIndices = combined;
                result.observation.lockedVertices = groupLocked;
                std::sort(result.observation.lockedVertices.begin(),
                        result.observation.lockedVertices.end());
                result.observation.lockedVertices.erase(std::unique(
                        result.observation.lockedVertices.begin(),
                        result.observation.lockedVertices.end()),
                        result.observation.lockedVertices.end());
                result.observation.inputTriangles = combined.size() / 3;
            }

            // The group merge normally keeps `ratio` of the combined children in a single step.
            // A caller may instead set a milder group step so the level loop emits a ladder of
            // coarse parents; the quality gate and boundary locks below are unchanged.
            double const groupStep = options.grouping.groupRatio > 0.0f
                    ? double(options.grouping.groupRatio) : double(options.ratio);
            size_t const target = std::max<size_t>(3,
                    (size_t(double(currentCombined.size()) * groupStep) / 3) * 3);
            SimplifyOptions localOptions = simplifyOptions;
            localOptions.lockedVertices = &groupLockMask;
            localOptions.vertexPositionIds = &graphPositionIds;
            LodLevel simplified;
            simplifyIndices(graphMesh, combined, target, localOptions, &simplified,
                    &result.profile);
            result.attempts = simplified.attempts;
            if (!simplified.simplified || simplified.indices.size() >= combined.size()) {
                return result;
            }
            // A single-member group is a chain level: it continues simplifying a node that has
            // no siblings left to merge with. Require a real reduction so a nearly exhausted
            // cluster does not add a level (and a full set of generated vertices) for a handful
            // of triangles. Multi-member groups are still allowed to reduce as little as the
            // quality gate accepts, because their main job is to unlock interior edges.
            if (members.size() == 1 && simplified.indices.size() + 6 > combined.size()) {
                return result;
            }
            result.promoted = true;
            result.generatedVertices = std::move(simplified.generatedVertices);

            LodGraphNode parent;
            parent.level = level;
            parent.children = members;
            parent.indices = std::move(simplified.indices);
            parent.bounds = graph.nodes[members[0]].bounds;
            parent.cone = graph.nodes[members[0]].cone;
            parent.materialId = graph.nodes[members[0]].materialId;
            parent.submeshId = graph.nodes[members[0]].submeshId;
            parent.selfError = simplified.worldError;
            parent.accumulatedError = parent.selfError;
            parent.topology = simplified.topology;
            parent.attributes = simplified.attributes;
            parent.simplified = true;
            for (size_t i = 1; i < members.size(); ++i) {
                parent.bounds = mergeSpheres(parent.bounds, graph.nodes[members[i]].bounds);
                parent.cone = mergeCones(parent.cone, graph.nodes[members[i]].cone);
            }
            for (uint32_t member: members) {
                parent.baseTriangles += graph.nodes[member].baseTriangles;
                parent.accumulatedError = std::max(parent.accumulatedError,
                        parent.selfError + graph.nodes[member].accumulatedError);
            }
            result.parent = std::move(parent);
            return result;
        };

        auto const groupSimplifyStart = Clock::now();
        std::vector<GroupBuildResult> results(groups.size());
        detail::parallelFor(groups.size(),
                [&](size_t groupIndex) { results[groupIndex] = buildGroup(groups[groupIndex]); });
        if (stats != nullptr) {
            stats->groupSimplifySeconds += secondsSince(groupSimplifyStart);
        }

        std::vector<uint32_t> next;
        bool createdParent = false;

        // A group the quality gate rejects leaves every member unsimplified, even when only one
        // or two members caused the rejection. Retry each rejected multi-member group as two
        // spatially coherent halves, recursively up to two splits, so a clean subset can still
        // produce a parent. Halves go through the same simplification and gates as a group: this
        // changes the candidate partition, not the quality contract.
        struct GroupDecision {
            std::vector<std::vector<uint32_t>> parentMembers;
            std::vector<GroupBuildResult> parents;
            std::vector<uint32_t> leftover;
        };
        std::vector<GroupDecision> decisions(groups.size());
        auto record = [&](GroupBuildResult const& result, uint32_t trial = 0) {
            if (options.diagnostics == nullptr) {
                return;
            }
            LodGroupObservation observation = result.observation;
            observation.trial = trial;
            observation.promoted = result.promoted;
            observation.outputTriangles = result.promoted ? result.parent.triangleCount() :
                    observation.inputTriangles;
            observation.accumulatedError = result.parent.accumulatedError;
            if (!result.promoted) {
                for (uint32_t member: observation.members) {
                    observation.accumulatedError = std::max(observation.accumulatedError,
                            graph.nodes[member].accumulatedError);
                }
            }
            observation.profile = result.profile;
            options.diagnostics->groups.push_back(std::move(observation));
        };
        for (GroupBuildResult const& result: results) {
            record(result);
        }
        struct RetrySlot {
            size_t owner = 0;
            std::vector<uint32_t> members;
        };
        std::vector<RetrySlot> pending;
        constexpr uint32_t MAX_SPLIT_DEPTH = 2;
        auto enqueueSplit = [&](size_t owner, std::vector<uint32_t> const& members,
                                    uint32_t splitDepth, std::vector<RetrySlot>* queue) {
            std::vector<uint32_t> first;
            std::vector<uint32_t> second;
            splitGroupMembers(graph, members, &graphPositionIds,
                    options.grouping.boundaryAwareRetry, &first, &second);
            for (std::vector<uint32_t>* half: { &first, &second }) {
                if (half->empty()) {
                    continue;
                }
                if (half->size() <= 1 || splitDepth >= MAX_SPLIT_DEPTH) {
                    decisions[owner].leftover.insert(decisions[owner].leftover.end(), half->begin(),
                            half->end());
                } else {
                    queue->push_back({ owner, std::move(*half) });
                }
            }
        };
        for (size_t groupIndex = 0; groupIndex < groups.size(); ++groupIndex) {
            if (results[groupIndex].promoted) {
                continue;
            }
            if (groups[groupIndex].size() <= 2) {
                decisions[groupIndex].leftover = groups[groupIndex];
            } else {
                enqueueSplit(groupIndex, groups[groupIndex], 0, &pending);
            }
        }
        for (uint32_t splitDepth = 0; splitDepth < MAX_SPLIT_DEPTH && !pending.empty();
                ++splitDepth) {
            auto const retryStart = Clock::now();
            std::vector<GroupBuildResult> retryResults(pending.size());
            detail::parallelFor(pending.size(), [&](size_t retryIndex) {
                retryResults[retryIndex] = buildGroup(pending[retryIndex].members);
            });
            if (stats != nullptr) {
                stats->groupSimplifySeconds += secondsSince(retryStart);
            }
            std::vector<RetrySlot> nextPending;
            for (size_t retryIndex = 0; retryIndex < pending.size(); ++retryIndex) {
                RetrySlot& slot = pending[retryIndex];
                GroupBuildResult& retry = retryResults[retryIndex];
                record(retry);
                if (retry.promoted) {
                    decisions[slot.owner].parentMembers.push_back(std::move(slot.members));
                    decisions[slot.owner].parents.push_back(std::move(retry));
                } else {
                    enqueueSplit(slot.owner, slot.members, splitDepth + 1, &nextPending);
                }
            }
            pending = std::move(nextPending);
        }

        auto accumulateGroupStats = [&](GroupBuildResult const& result) {
            if (stats == nullptr) {
                return;
            }
            stats->groupCandidates += 1;
            stats->seamLockedVertices += result.seamLockedVertices;
            stats->groupSimplifyCalls += 1;
            stats->groupSimplifyAttempts += result.attempts;
            stats->groupSimplify.attributeQemSeconds += result.profile.attributeQemSeconds;
            stats->groupSimplify.cornerSeconds += result.profile.cornerSeconds;
            stats->groupSimplify.cornerSetupSeconds += result.profile.cornerSetupSeconds;
            stats->groupSimplify.cornerEvaluateSeconds += result.profile.cornerEvaluateSeconds;
            stats->groupSimplify.cornerEvaluateTopologySeconds +=
                    result.profile.cornerEvaluateTopologySeconds;
            stats->groupSimplify.cornerTopologyNeighborSeconds +=
                    result.profile.cornerTopologyNeighborSeconds;
            stats->groupSimplify.cornerTopologyTriangleSeconds +=
                    result.profile.cornerTopologyTriangleSeconds;
            stats->groupSimplify.cornerTopologyLocalTriangleSeconds +=
                    result.profile.cornerTopologyLocalTriangleSeconds;
            stats->groupSimplify.cornerTopologyLocalEdgeSeconds +=
                    result.profile.cornerTopologyLocalEdgeSeconds;
            stats->groupSimplify.cornerEvaluateTargetSeconds +=
                    result.profile.cornerEvaluateTargetSeconds;
            stats->groupSimplify.cornerApplySeconds += result.profile.cornerApplySeconds;
            stats->groupSimplify.cornerEvaluations += result.profile.cornerEvaluations;
            stats->groupSimplify.cornerPlacementTests += result.profile.cornerPlacementTests;
            stats->groupSimplify.cornerApplied += result.profile.cornerApplied;
            stats->groupSimplify.meshoptSeconds += result.profile.meshoptSeconds;
            stats->groupSimplify.candidateGateSeconds += result.profile.candidateGateSeconds;
            stats->groupSimplify.candidateCleanupSeconds += result.profile.candidateCleanupSeconds;
            stats->groupSimplify.candidateSliverSeconds += result.profile.candidateSliverSeconds;
            stats->groupSimplify.candidateErrorSeconds += result.profile.candidateErrorSeconds;
            stats->groupSimplify.candidateTopologySeconds +=
                    result.profile.candidateTopologySeconds;
            stats->groupSimplify.weldedTopologySeconds += result.profile.weldedTopologySeconds;
            stats->groupSimplify.boundaryCheckSeconds += result.profile.boundaryCheckSeconds;
            stats->groupSimplify.lockedMaskSeconds += result.profile.lockedMaskSeconds;
            stats->groupSimplify.extendedMeshSeconds += result.profile.extendedMeshSeconds;
            stats->groupSimplify.calls += result.profile.calls;
            stats->groupSimplify.attempts += result.profile.attempts;
            stats->groupSimplify.attributeCandidates += result.profile.attributeCandidates;
            stats->groupSimplify.cornerCandidates += result.profile.cornerCandidates;
            stats->groupSimplify.meshoptCandidates += result.profile.meshoptCandidates;
            stats->groupSimplify.accepted += result.profile.accepted;
            stats->groupSimplify.extendedMeshCopies += result.profile.extendedMeshCopies;
            stats->groupSimplify.rejectedNotSimplified += result.profile.rejectedNotSimplified;
            stats->groupSimplify.rejectedTopology += result.profile.rejectedTopology;
            stats->groupSimplify.rejectedGeometry += result.profile.rejectedGeometry;
            stats->groupSimplify.rejectedAttributes += result.profile.rejectedAttributes;
            stats->groupSimplify.rejectedBoundary += result.profile.rejectedBoundary;
            stats->groupSimplify.rejectedLocked += result.profile.rejectedLocked;
            if (result.profile.rejectedMaskCounts) {
                if (!stats->groupSimplify.rejectedMaskCounts) {
                    stats->groupSimplify.rejectedMaskCounts =
                            std::make_shared<std::array<uint64_t, 32>>();
                }
                for (size_t i = 0; i < stats->groupSimplify.rejectedMaskCounts->size(); ++i) {
                    (*stats->groupSimplify.rejectedMaskCounts)[i] +=
                            (*result.profile.rejectedMaskCounts)[i];
                }
            }
        };
        // Read-only screening. A smaller assembled region is evidence for a partition opportunity,
        // not proof that any individual rejected edge was blocked by a boundary lock.
        if (options.diagnostics != nullptr && options.simplify.qualityGate &&
                options.diagnostics->trialInputTriangles < options.diagnosticTriangleBudget) {
            auto const trialStart = Clock::now();
            auto& diagnostics = *options.diagnostics;
            using Edge = std::pair<uint32_t, uint32_t>;
            std::map<Edge, std::vector<size_t>> edgeOwners;
            for (size_t g = 0; g < groups.size(); ++g) {
                std::set<Edge> edges;
                for (uint32_t member: groups[g]) {
                    auto const& indices = graph.nodes[member].indices;
                    for (size_t t = 0; t < indices.size(); t += 3) {
                        for (size_t e = 0; e < 3; ++e) {
                            uint32_t a = graphPositionIds[indices[t + e]];
                            uint32_t b = graphPositionIds[indices[t + (e + 1) % 3]];
                            if (a != b) edges.emplace(std::min(a, b), std::max(a, b));
                        }
                    }
                }
                for (Edge const& edge: edges) edgeOwners[edge].push_back(g);
            }
            std::set<std::pair<size_t, size_t>> pairs;
            for (auto const& entry: edgeOwners) {
                for (size_t a: entry.second) for (size_t b: entry.second) {
                    if (a < b) pairs.emplace(a, b);
                }
            }
            std::vector<bool> visited(groups.size(), false);
            for (auto const& pair: pairs) {
                size_t const a = pair.first, b = pair.second;
                if (visited[a] || visited[b] || (results[a].promoted && results[b].promoted) ||
                        groups[a].size() + groups[b].size() > 16) continue;
                auto const& na = graph.nodes[groups[a][0]];
                auto const& nb = graph.nodes[groups[b][0]];
                if (na.materialId != nb.materialId || na.submeshId != nb.submeshId) continue;
                visited[a] = visited[b] = true;
                std::vector<LodGraphNode> baseline;
                std::vector<std::vector<GeneratedVertex>> baselineGenerated;
                auto addBaseline = [&](size_t g) {
                    if (results[g].promoted) {
                        baseline.push_back(results[g].parent);
                        baselineGenerated.push_back(results[g].generatedVertices);
                    } else {
                        for (auto const& p: decisions[g].parents) {
                            baseline.push_back(p.parent);
                            baselineGenerated.push_back(p.generatedVertices);
                        }
                        for (uint32_t id: decisions[g].leftover) {
                            baseline.push_back(graph.nodes[id]);
                            baselineGenerated.emplace_back();
                        }
                    }
                };
                addBaseline(a);
                addBaseline(b);
                // Share exact position ids between both assemblies, including trial-local vertices.
                std::unordered_map<PositionKey, uint32_t, PositionKeyHash> positions;
                struct Assembly {
                    uint64_t triangles = 0;
                    float error = 0;
                    std::map<Edge, uint32_t> edges;
                };
                auto assemble = [&](std::vector<LodGraphNode> const& nodes,
                                        std::vector<std::vector<GeneratedVertex>> const& generated) {
                    Assembly output;
                    std::set<std::array<uint32_t, 3>> faces;
                    for (size_t n = 0; n < nodes.size(); ++n) {
                        output.error = std::max(output.error, nodes[n].accumulatedError);
                        auto const& indices = nodes[n].indices;
                        for (size_t t = 0; t < indices.size(); t += 3) {
                            std::array<uint32_t, 3> face;
                            for (size_t v = 0; v < 3; ++v) {
                                uint32_t const id = indices[t + v];
                                math::float3 position;
                                if (id < levelVertexCount) position = graphMesh.positions[id];
                                else {
                                    auto const& vertex = generated[n][id - levelVertexCount];
                                    position = vertex.hasPosition ? vertex.position :
                                            graphMesh.positions[vertex.positionSource];
                                }
                                face[v] = positions.emplace(positionKey(position),
                                        uint32_t(positions.size())).first->second;
                            }
                            std::sort(face.begin(), face.end());
                            if (face[0] == face[1] || face[1] == face[2] ||
                                    !faces.insert(face).second) continue;
                            ++output.triangles;
                            for (size_t e = 0; e < 3; ++e) {
                                uint32_t const x = face[e], y = face[(e + 1) % 3];
                                ++output.edges[{ std::min(x, y), std::max(x, y) }];
                            }
                        }
                    }
                    return output;
                };
                Assembly const base = assemble(baseline, baselineGenerated);
                auto boundary = [](Assembly const& assembly) {
                    std::vector<Edge> edges;
                    for (auto const& edge: assembly.edges) {
                        if (edge.second == 1) edges.push_back(edge.first);
                    }
                    return edges;
                };
                uint64_t work = 0;
                for (size_t g: { a, b }) for (uint32_t id: groups[g]) {
                    work += graph.nodes[id].triangleCount();
                }
                uint32_t count = 0;
                auto evaluate = [&](std::vector<uint32_t> const& first,
                                        std::vector<uint32_t> const& second) {
                    if (count >= 16 || first.empty() || second.empty() ||
                            work > options.diagnosticTriangleBudget -
                                    diagnostics.trialInputTriangles) return;
                    ++count;
                    uint32_t const trial = uint32_t(diagnostics.trials.size() + 1);
                    diagnostics.trialInputTriangles += work;
                    std::vector<LodGraphNode> nodes;
                    std::vector<std::vector<GeneratedVertex>> generated;
                    for (auto const* members: { &first, &second }) {
                        GroupBuildResult result = buildGroup(*members);
                        record(result, trial);
                        if (result.promoted) {
                            nodes.push_back(std::move(result.parent));
                            generated.push_back(std::move(result.generatedVertices));
                        } else for (uint32_t id: *members) {
                            nodes.push_back(graph.nodes[id]);
                            generated.emplace_back();
                        }
                    }
                    Assembly const candidate = assemble(nodes, generated);
                    bool manifold = true;
                    for (auto const& edge: candidate.edges) {
                        if (edge.second > 2) manifold = false;
                    }
                    bool const improves = manifold && boundary(base) == boundary(candidate) &&
                            std::isfinite(candidate.error) && candidate.error <= base.error &&
                            candidate.triangles < base.triangles;
                    diagnostics.trials.push_back({ level, trial, base.triangles,
                            candidate.triangles, base.error, candidate.error, improves });
                };
                // Stable node order; interleave moves and swaps so neither exhausts the cap alone.
                for (uint32_t x: groups[a]) {
                    auto first = groups[a], second = groups[b];
                    first.erase(std::find(first.begin(), first.end(), x));
                    second.push_back(x);
                    evaluate(first, second);
                    for (uint32_t y: groups[b]) {
                        first = groups[a]; second = groups[b];
                        *std::find(first.begin(), first.end(), x) = y;
                        *std::find(second.begin(), second.end(), y) = x;
                        evaluate(first, second);
                    }
                }
                for (uint32_t y: groups[b]) {
                    auto first = groups[a], second = groups[b];
                    second.erase(std::find(second.begin(), second.end(), y));
                    first.push_back(y);
                    evaluate(first, second);
                }
            }
            diagnostics.trialSeconds += secondsSince(trialStart);
        }
        auto appendParent = [&](std::vector<uint32_t> const& members, GroupBuildResult& result) {
            if (stats != nullptr) {
                stats->groupSimplifyAccepted += 1;
            }
            std::vector<uint32_t> sourceRegion;
            if (options.sourceBackedParents) {
                for (uint32_t member: members) {
                    auto const& memberRegion = sourceLeafRegions[member];
                    sourceRegion.insert(sourceRegion.end(), memberRegion.begin(), memberRegion.end());
                }
                std::sort(sourceRegion.begin(), sourceRegion.end());
                sourceRegion.erase(std::unique(sourceRegion.begin(), sourceRegion.end()),
                        sourceRegion.end());
            }
            appendGeneratedVerticesToGraph(&graph, &graphMesh, result.generatedVertices,
                    levelVertexCount, &generatedLookup, &graphPositions, &graphPositionIds,
                    &result.parent.indices);
            uint32_t const id = uint32_t(graph.nodes.size());
            for (uint32_t member: members) {
                graph.nodes[member].parent = id;
            }
            graph.nodes.push_back(std::move(result.parent));
            if (options.sourceBackedParents) {
                sourceLeafRegions.push_back(std::move(sourceRegion));
            } else {
                sourceLeafRegions.emplace_back();
            }
            next.push_back(id);
            createdParent = true;
        };

        for (size_t groupIndex = 0; groupIndex < groups.size(); ++groupIndex) {
            std::vector<uint32_t> const& members = groups[groupIndex];
            GroupBuildResult& result = results[groupIndex];
            if (!result.candidate) {
                next.insert(next.end(), members.begin(), members.end());
                continue;
            }
            accumulateGroupStats(result);
            if (result.promoted) {
                appendParent(members, result);
            }
            GroupDecision& decision = decisions[groupIndex];
            for (size_t parentIndex = 0; parentIndex < decision.parents.size(); ++parentIndex) {
                accumulateGroupStats(decision.parents[parentIndex]);
                appendParent(decision.parentMembers[parentIndex], decision.parents[parentIndex]);
            }
            next.insert(next.end(), decision.leftover.begin(), decision.leftover.end());
        }
        if (stats != nullptr) {
            stats->groupBuildSeconds += secondsSince(groupBuildStart);
        }
        if (!createdParent) {
            break;
        }
        graph.levelCount = std::max(graph.levelCount, level + 1);
        current = std::move(next);
    }

    graph.roots = current.empty() ? graph.leaves : current;
    if (options.grouping.spatialSourceParent && !graph.roots.empty()) {
        // Rebuild one additional parent per spatial root from the complete source region below
        // that root. The root's external canonical positions stay locked, so mixed root cuts
        // remain crack-free while the simplifier can recover detail lost by earlier children.
        std::vector<std::vector<uint32_t>> sourceRegions(graph.roots.size());
        std::function<void(uint32_t, std::vector<uint32_t>*)> collectLeaves =
                [&](uint32_t nodeId, std::vector<uint32_t>* indices) {
                    LodGraphNode const& node = graph.nodes[nodeId];
                    if (node.children.empty()) {
                        indices->insert(indices->end(), node.indices.begin(), node.indices.end());
                        return;
                    }
                    for (uint32_t child: node.children) {
                        collectLeaves(child, indices);
                    }
                };
        std::vector<std::vector<uint32_t>> regionPositions(graph.roots.size());
        std::vector<uint32_t> rootPositionUse(sourceVertexCount, 0);
        for (size_t region = 0; region < graph.roots.size(); ++region) {
            collectLeaves(graph.roots[region], &sourceRegions[region]);
            std::vector<uint32_t>& positions = regionPositions[region];
            positions.reserve(sourceRegions[region].size());
            for (uint32_t vertex: sourceRegions[region]) {
                if (vertex < sourceVertexCount) {
                    positions.push_back(graphPositionIds[vertex]);
                }
            }
            std::sort(positions.begin(), positions.end());
            positions.erase(std::unique(positions.begin(), positions.end()), positions.end());
            for (uint32_t position: positions) {
                if (position < rootPositionUse.size()) {
                    rootPositionUse[position] += 1;
                }
            }
        }
        SimplifyOptions regionOptions = options.simplify;
        regionOptions.levels = 1;
        regionOptions.vertexPositionIds = &graphPositionIds;
        regionOptions.seamCollapse = false;
        regionOptions.cornerSimplify = false;
        regionOptions.attributeQem = false;
        regionOptions.qualityGate = false;
        regionOptions.topologyOnlyGate = false;
        regionOptions.targetError = std::numeric_limits<float>::max();
        std::vector<uint32_t> regionRoots;
        std::vector<uint32_t> retainedRoots;
        std::vector<uint8_t> consumed(graph.roots.size(), 0);
        for (size_t region = 0; region < graph.roots.size(); ++region) {
            uint32_t const rootId = graph.roots[region];
            LodGraphNode const& root = graph.nodes[rootId];
            std::vector<uint8_t> locked(sourceVertexCount, 0);
            for (uint32_t vertex: regionPositions[region]) {
                if (vertex < locked.size() && rootPositionUse[vertex] > 1) {
                    locked[vertex] = 1;
                }
            }
            size_t const rootIndices = root.indices.size();
            size_t const targetFaces = std::max<size_t>(1,
                    size_t(double(rootIndices / 3) * double(options.ratio)));
            size_t const targetIndices = std::min(sourceRegions[region].size(), targetFaces * 3);
            if (sourceRegions[region].size() < 6 || targetIndices >= rootIndices) {
                continue;
            }
            regionOptions.lockedVertices = &locked;
            LodLevel level;
            simplifyIndices(graphMesh, sourceRegions[region], targetIndices, regionOptions, &level,
                    nullptr);
            if (!level.simplified || level.indices.size() >= rootIndices) {
                continue;
            }
            TopologyStats const sourceTopology =
                    measureWeldedTopology(graphMesh, sourceRegions[region]);
            TopologyStats const candidateTopology =
                    measureWeldedTopology(graphMesh, level.indices);
            bool const topologyOk = candidateTopology.duplicateTriangles == 0 &&
                    candidateTopology.degenerateTriangles == 0 &&
                    candidateTopology.flippedTriangles == 0 &&
                    candidateTopology.nonManifoldEdges <= sourceTopology.nonManifoldEdges &&
                    candidateTopology.boundaryEdges <= sourceTopology.boundaryEdges &&
                    preservesCanonicalBoundaryEdges(sourceRegions[region], level.indices,
                            graphPositionIds);
            if (!topologyOk) {
                continue;
            }
            appendGeneratedVerticesToGraph(&graph, &graphMesh, level.generatedVertices,
                    sourceVertexCount, &generatedLookup, &graphPositions, &graphPositionIds,
                    &level.indices);
            LodGraphNode parent;
            parent.level = graph.levelCount;
            parent.children = { rootId };
            parent.indices = std::move(level.indices);
            parent.materialId = root.materialId;
            parent.submeshId = root.submeshId;
            parent.selfError = level.worldError;
            parent.accumulatedError = level.worldError + root.accumulatedError;
            parent.topology = candidateTopology;
            parent.attributes = level.attributes;
            parent.simplified = true;
            parent.baseTriangles = root.baseTriangles;
            parent.bounds = root.bounds;
            parent.cone = root.cone;
            uint32_t const parentId = uint32_t(graph.nodes.size());
            graph.nodes[rootId].parent = parentId;
            graph.nodes.push_back(std::move(parent));
            regionRoots.push_back(parentId);
            consumed[region] = 1;
        }
        for (size_t region = 0; region < graph.roots.size(); ++region) {
            if (!consumed[region]) {
                retainedRoots.push_back(graph.roots[region]);
            }
        }
        if (!regionRoots.empty()) {
            regionRoots.insert(regionRoots.end(), retainedRoots.begin(), retainedRoots.end());
            graph.roots = std::move(regionRoots);
            graph.levelCount += 1;
        }
    }
    if (options.grouping.materialDomainAware && !graph.roots.empty()) {
        // Build one source-domain parent per material/submesh. Unlike local cluster parents,
        // these candidates are simplified from the complete source domain, so the geometry
        // objective can use the same global meshopt path as the strong equal-face control.
        std::map<std::pair<uint32_t, uint32_t>, std::vector<uint32_t>> domainIndices;
        for (size_t triangle = 0; triangle < mesh.triangleCount(); ++triangle) {
            uint32_t const material = mesh.hasMaterialIds() ? mesh.materialIds[triangle] : UINT32_MAX;
            uint32_t const submesh = mesh.hasSubmeshIds() ? mesh.submeshIds[triangle] : UINT32_MAX;
            std::vector<uint32_t>& indices = domainIndices[{ material, submesh }];
            indices.insert(indices.end(), mesh.indices.begin() + triangle * 3,
                    mesh.indices.begin() + triangle * 3 + 3);
        }
        SimplifyOptions domainOptions = options.simplify;
        domainOptions.levels = 1;
        domainOptions.lockedVertices = &sharedVertexMask;
        domainOptions.vertexPositionIds = &graphPositionIds;
        domainOptions.seamCollapse = false;
        // Research-only image-aware source-domain parent: the clustered filter-aware ranking was
        // a separate, closed configuration. Here the same objective is evaluated on the complete
        // source domain instead of local cluster groups, so the parent can use global collapses
        // while the post-hoc topology and boundary checks below remain authoritative.
        bool const domainImageAware =
                options.simplify.cornerSimplify && options.simplify.attributeQem &&
                options.simplify.filterAwareWeight > 0.0f;
        bool const domainFreePlacement = options.grouping.freePlacementParent &&
                options.simplify.cornerSimplify && options.simplify.attributeQem;
        domainOptions.cornerSimplify = domainImageAware || domainFreePlacement;
        domainOptions.attributeQem = domainImageAware || domainFreePlacement;
        domainOptions.qualityGate = false;
        domainOptions.topologyOnlyGate = false;
        domainOptions.targetError = std::numeric_limits<float>::max();
        std::vector<uint32_t> domainRoots;
        std::vector<uint32_t> retainedRoots;
        std::vector<uint8_t> consumed(graph.roots.size(), 0);
        for (auto const& domain: domainIndices) {
            std::vector<uint32_t> children;
            for (size_t i = 0; i < graph.roots.size(); ++i) {
                LodGraphNode const& root = graph.nodes[graph.roots[i]];
                if (root.materialId == domain.first.first && root.submeshId == domain.first.second) {
                    children.push_back(graph.roots[i]);
                }
            }
            if (children.empty() || domain.second.size() < 6) {
                continue;
            }
            size_t const targetFaces = std::max<size_t>(1,
                    size_t(double(domain.second.size() / 3) * double(options.ratio)));
            size_t const targetIndices = std::min(domain.second.size(), targetFaces * 3);
            LodLevel level;
            simplifyIndices(graphMesh, domain.second, targetIndices, domainOptions, &level, nullptr);
            if (!level.simplified || level.indices.size() >= domain.second.size()) {
                continue;
            }
            TopologyStats const sourceWeldedTopology =
                    measureWeldedTopology(graphMesh, domain.second);
            TopologyStats const candidateWeldedTopology =
                    measureWeldedTopology(graphMesh, level.indices);
            bool const topologyOk = candidateWeldedTopology.duplicateTriangles == 0 &&
                    candidateWeldedTopology.degenerateTriangles == 0 &&
                    candidateWeldedTopology.flippedTriangles == 0 &&
                    candidateWeldedTopology.nonManifoldEdges <= sourceWeldedTopology.nonManifoldEdges &&
                    candidateWeldedTopology.boundaryEdges <= sourceWeldedTopology.boundaryEdges &&
                    preservesCanonicalBoundaryEdges(domain.second, level.indices,
                            graphPositionIds);
            if (!topologyOk) {
                continue;
            }
            appendGeneratedVerticesToGraph(&graph, &graphMesh, level.generatedVertices,
                    sourceVertexCount, &generatedLookup, &graphPositions, &graphPositionIds,
                    &level.indices);
            LodGraphNode parent;
            parent.level = graph.levelCount;
            parent.children = children;
            parent.indices = std::move(level.indices);
            parent.materialId = domain.first.first;
            parent.submeshId = domain.first.second;
            parent.selfError = level.worldError;
            parent.accumulatedError = level.worldError;
            parent.topology = candidateWeldedTopology;
            parent.attributes = level.attributes;
            parent.simplified = true;
            parent.baseTriangles = 0;
            parent.bounds = graph.nodes[children.front()].bounds;
            parent.cone = graph.nodes[children.front()].cone;
            for (uint32_t child: children) {
                LodGraphNode const& node = graph.nodes[child];
                parent.baseTriangles += node.baseTriangles;
                // This parent is simplified from the complete source domain, so its world error
                // is already measured against the source. Adding child errors would double
                // count them and make the source-domain parent lose to its own children.
                parent.bounds = mergeSpheres(parent.bounds, node.bounds);
                parent.cone = mergeCones(parent.cone, node.cone);
            }
            uint32_t const parentId = uint32_t(graph.nodes.size());
            for (uint32_t child: children) {
                graph.nodes[child].parent = parentId;
            }
            for (size_t i = 0; i < graph.roots.size(); ++i) {
                if (std::find(children.begin(), children.end(), graph.roots[i]) != children.end()) {
                    consumed[i] = 1;
                }
            }
            graph.nodes.push_back(std::move(parent));
            domainRoots.push_back(parentId);
        }
        for (size_t i = 0; i < graph.roots.size(); ++i) {
            if (consumed[i] == 0) {
                retainedRoots.push_back(graph.roots[i]);
            }
        }
        if (!domainRoots.empty()) {
            domainRoots.insert(domainRoots.end(), retainedRoots.begin(), retainedRoots.end());
            graph.roots = std::move(domainRoots);
            graph.levelCount += 1;
        }
    }
    if (options.grouping.sharedParentAlternatives && !options.grouping.materialDomainAware &&
            !options.globalRoot && !graph.roots.empty()) {
        // Research-only many-parent construction. For each source domain, add two alternative
        // roots over the same children: a virtual root that contains the ordinary leaves, and a
        // source-domain parent simplified from the complete domain. The cut solver chooses one of
        // them, so a view can keep the ordinary hierarchy or replace it wholesale without ever
        // drawing both. Existing roots and their parent pointers are left untouched.
        std::map<std::pair<uint32_t, uint32_t>, std::vector<uint32_t>> domainIndices;
        for (size_t triangle = 0; triangle < mesh.triangleCount(); ++triangle) {
            uint32_t const material = mesh.hasMaterialIds() ? mesh.materialIds[triangle] : UINT32_MAX;
            uint32_t const submesh = mesh.hasSubmeshIds() ? mesh.submeshIds[triangle] : UINT32_MAX;
            std::vector<uint32_t>& indices = domainIndices[{ material, submesh }];
            indices.insert(indices.end(), mesh.indices.begin() + triangle * 3,
                    mesh.indices.begin() + triangle * 3 + 3);
        }
        SimplifyOptions domainOptions = options.simplify;
        domainOptions.levels = 1;
        domainOptions.lockedVertices = &sharedVertexMask;
        domainOptions.vertexPositionIds = &graphPositionIds;
        domainOptions.seamCollapse = false;
        domainOptions.cornerSimplify = false;
        domainOptions.attributeQem = false;
        domainOptions.qualityGate = false;
        domainOptions.topologyOnlyGate = false;
        domainOptions.targetError = std::numeric_limits<float>::max();
        std::vector<uint32_t> alternativeRoots;
        std::vector<uint8_t> consumed(graph.roots.size(), 0);
        uint32_t group = 0;
        for (auto const& domain: domainIndices) {
            std::vector<uint32_t> children;
            for (size_t i = 0; i < graph.roots.size(); ++i) {
                LodGraphNode const& root = graph.nodes[graph.roots[i]];
                if (root.materialId == domain.first.first && root.submeshId == domain.first.second) {
                    children.push_back(graph.roots[i]);
                }
            }
            if (children.empty() || domain.second.size() < 6) {
                continue;
            }
            for (size_t i = 0; i < graph.roots.size(); ++i) {
                if (std::find(children.begin(), children.end(), graph.roots[i]) != children.end()) {
                    consumed[i] = 1;
                }
            }
            uint32_t const groupId = ++group;
            LodGraphNode ordinary;
            ordinary.level = graph.levelCount;
            ordinary.children = children;
            ordinary.materialId = domain.first.first;
            ordinary.submeshId = domain.first.second;
            ordinary.alternativeGroup = groupId;
            for (uint32_t child: children) {
                std::function<void(uint32_t)> collect = [&](uint32_t id) {
                    LodGraphNode const& node = graph.nodes[id];
                    if (node.children.empty()) {
                        ordinary.indices.insert(ordinary.indices.end(), node.indices.begin(),
                                node.indices.end());
                        return;
                    }
                    for (uint32_t grandchild: node.children) {
                        collect(grandchild);
                    }
                };
                collect(child);
                LodGraphNode const& node = graph.nodes[child];
                ordinary.baseTriangles += node.baseTriangles;
                ordinary.accumulatedError = std::max(ordinary.accumulatedError,
                        node.accumulatedError);
                ordinary.bounds = ordinary.indices.empty() ? node.bounds :
                        mergeSpheres(ordinary.bounds, node.bounds);
                ordinary.cone = ordinary.indices.empty() ? node.cone :
                        mergeCones(ordinary.cone, node.cone);
            }

            size_t const targetFaces = std::max<size_t>(1,
                    size_t(double(domain.second.size() / 3) * double(options.ratio)));
            size_t const targetIndices = std::min(domain.second.size(), targetFaces * 3);
            LodLevel level;
            simplifyIndices(graphMesh, domain.second, targetIndices, domainOptions, &level, nullptr);
            if (!level.simplified || level.indices.size() >= domain.second.size()) {
                continue;
            }
            TopologyStats const sourceWeldedTopology =
                    measureWeldedTopology(graphMesh, domain.second);
            TopologyStats const candidateWeldedTopology =
                    measureWeldedTopology(graphMesh, level.indices);
            bool const topologyOk = candidateWeldedTopology.duplicateTriangles == 0 &&
                    candidateWeldedTopology.degenerateTriangles == 0 &&
                    candidateWeldedTopology.flippedTriangles == 0 &&
                    candidateWeldedTopology.nonManifoldEdges <= sourceWeldedTopology.nonManifoldEdges &&
                    candidateWeldedTopology.boundaryEdges <= sourceWeldedTopology.boundaryEdges &&
                    preservesCanonicalBoundaryEdges(domain.second, level.indices,
                            graphPositionIds);
            if (!topologyOk) {
                continue;
            }
            appendGeneratedVerticesToGraph(&graph, &graphMesh, level.generatedVertices,
                    sourceVertexCount, &generatedLookup, &graphPositions, &graphPositionIds,
                    &level.indices);
            LodGraphNode parent;
            parent.level = graph.levelCount;
            parent.children = children;
            parent.indices = std::move(level.indices);
            parent.materialId = domain.first.first;
            parent.submeshId = domain.first.second;
            parent.selfError = level.worldError;
            parent.accumulatedError = level.worldError;
            parent.topology = candidateWeldedTopology;
            parent.attributes = level.attributes;
            parent.simplified = true;
            parent.alternativeGroup = groupId;
            parent.baseTriangles = ordinary.baseTriangles;
            parent.bounds = ordinary.bounds;
            parent.cone = ordinary.cone;
            // The parent comes from the complete source domain; its world error is already
            // source-relative. Child errors must not be added or the alternative proxy
            // systematically punishes the parent it is supposed to compare fairly.
            uint32_t const ordinaryId = uint32_t(graph.nodes.size());
            graph.nodes.push_back(std::move(ordinary));
            uint32_t const parentId = uint32_t(graph.nodes.size());
            graph.nodes.push_back(std::move(parent));
            alternativeRoots.push_back(ordinaryId);
            alternativeRoots.push_back(parentId);
        }
        if (!alternativeRoots.empty()) {
            std::vector<uint32_t> newRoots;
            for (size_t i = 0; i < consumed.size(); ++i) {
                if (consumed[i] == 0) {
                    newRoots.push_back(graph.roots[i]);
                }
            }
            newRoots.insert(newRoots.end(), alternativeRoots.begin(), alternativeRoots.end());
            graph.roots = std::move(newRoots);
            graph.levelCount += 1;
        }
    }
    if (options.globalRoot && !graph.roots.empty()) {
        // The ordinary DAG simplifies each cluster independently, which leaves every internal
        // cluster boundary pinned. This research parent is built from the complete source mesh
        // instead: its shared boundary is created once by the global simplifier, so it can serve
        // as a crack-free coarse fallback without changing the existing cluster nodes.
        //
        // Only one whole-mesh parent is installed. A multi-rung ladder cannot be selected by the
        // current screen-error cut: independent whole-mesh rungs do not order by face count, and
        // the coarse rung would need to sit below the cluster root while carrying more triangles.
        // `globalRootRatios` therefore installs its coarsest (smallest) rung only.
        float effectiveRatio = options.globalRootRatio > 0.0f ? options.globalRootRatio
                                                              : options.ratio;
        if (!options.globalRootRatios.empty()) {
            effectiveRatio = *std::min_element(options.globalRootRatios.begin(),
                    options.globalRootRatios.end());
            std::fprintf(stderr,
                    "  globalRoot ladder unsupported: installing coarsest rung %.4f only\n",
                    effectiveRatio);
        }
        size_t const targetFaces = std::max<size_t>(1,
                size_t(double(mesh.triangleCount()) * double(effectiveRatio)));
        size_t const targetIndices = std::min(mesh.indices.size(), targetFaces * 3);
        SimplifyOptions globalOptions = options.simplify;
        globalOptions.levels = 1;
        globalOptions.lockedVertices = nullptr;
        globalOptions.vertexPositionIds = nullptr;
        globalOptions.seamCollapse = false;
        if (!options.globalRootAttributeAware) {
            globalOptions.cornerSimplify = false;
            globalOptions.attributeQem = false;
        }
        // The attribute-aware path additionally rejects a collapse that breaks topology; the
        // topology-only gate does exactly that without imposing the geometric error cap.
        globalOptions.qualityGate = options.globalRootAttributeAware;
        globalOptions.topologyOnlyGate = options.globalRootAttributeAware;
        globalOptions.targetError = std::numeric_limits<float>::max();
        LodLevel globalLevel;
        simplifyIndices(mesh, mesh.indices, targetIndices, globalOptions, &globalLevel, nullptr);
        TopologyStats const sourceTopology = measureTopology(mesh, mesh.indices);
        globalLevel.topology = measureTopology(mesh, globalLevel.indices);
        bool const topologyOk = globalLevel.topology.duplicateTriangles == 0 &&
                globalLevel.topology.degenerateTriangles == 0 &&
                globalLevel.topology.flippedTriangles == 0 &&
                globalLevel.topology.nonManifoldEdges <= sourceTopology.nonManifoldEdges &&
                globalLevel.topology.boundaryEdges <= sourceTopology.boundaryEdges &&
                globalLevel.topology.minTriangleQuality >=
                        std::min(globalOptions.minTriangleQuality,
                                sourceTopology.minTriangleQuality) &&
                preservesBoundaryEdges(mesh.indices, globalLevel.indices);
        if (globalLevel.simplified && globalLevel.indices.size() < mesh.indices.size() &&
                topologyOk) {
            LodGraphNode parent;
            parent.level = graph.levelCount;
            parent.children = graph.roots;
            parent.indices = std::move(globalLevel.indices);
            parent.selfError = globalLevel.worldError;
            parent.accumulatedError = globalLevel.worldError;
            parent.topology = measureTopology(mesh, parent.indices);
            parent.attributes = globalLevel.attributes;
            parent.simplified = true;
            parent.baseTriangles = graph.baseTriangles;
            parent.bounds = graph.nodes[graph.roots.front()].bounds;
            parent.cone = graph.nodes[graph.roots.front()].cone;
            for (size_t i = 1; i < graph.roots.size(); ++i) {
                parent.bounds = mergeSpheres(parent.bounds, graph.nodes[graph.roots[i]].bounds);
                parent.cone = mergeCones(parent.cone, graph.nodes[graph.roots[i]].cone);
            }
            uint32_t const parentId = uint32_t(graph.nodes.size());
            for (uint32_t child: graph.roots) {
                graph.nodes[child].parent = parentId;
            }
            graph.nodes.push_back(std::move(parent));
            graph.roots = { parentId };
            graph.levelCount += 1;
        } else {
            std::fprintf(stderr,
                    "  globalRoot not installed: simplified=%d faces=%zu/%zu duplicate=%llu "
                    "degenerate=%llu flipped=%llu nonManifold=%llu/%llu boundary=%llu/%llu\n",
                    globalLevel.simplified ? 1 : 0, globalLevel.indices.size() / 3,
                    mesh.indices.size() / 3,
                    (unsigned long long) globalLevel.topology.duplicateTriangles,
                    (unsigned long long) globalLevel.topology.degenerateTriangles,
                    (unsigned long long) globalLevel.topology.flippedTriangles,
                    (unsigned long long) globalLevel.topology.nonManifoldEdges,
                    (unsigned long long) sourceTopology.nonManifoldEdges,
                    (unsigned long long) globalLevel.topology.boundaryEdges,
                    (unsigned long long) sourceTopology.boundaryEdges);
        }
    }
    if (options.boundaryLockedGlobalRoot && !options.globalRoot && !graph.roots.empty()) {
        // A whole-mesh parent can remove the local cluster seams, but the old global-root
        // diagnostic left the physical open boundary to the simplifier's raw LockBorder flag.
        // Build an explicit canonical mask as well. This is intentionally a separate research
        // control: it tests whether a legal global fallback can retain the quality headroom of
        // pooled simplification without changing the ordinary DAG or public format.
        std::map<BoundaryEdge, uint32_t> edgeUse;
        for (size_t i = 0; i + 2 < mesh.indices.size(); i += 3) {
            uint32_t const a[3] = { mesh.indices[i], mesh.indices[i + 1], mesh.indices[i + 2] };
            for (int edge = 0; edge < 3; ++edge) {
                uint32_t const u = a[edge];
                uint32_t const v = a[(edge + 1) % 3];
                ++edgeUse[{ std::min(u, v), std::max(u, v) }];
            }
        }
        std::vector<uint8_t> boundaryMask(sourceVertexCount, 0);
        for (auto const& [edge, count]: edgeUse) {
            if (count != 1) {
                continue;
            }
            boundaryMask[graphPositionIds[edge.first]] = 1;
            boundaryMask[graphPositionIds[edge.second]] = 1;
        }
        // The mask is indexed by canonical position ids; mirror it to every chart copy so the
        // simplifier and the post-candidate lock audit agree on an open seam.
        for (uint32_t vertex = 0; vertex < sourceVertexCount; ++vertex) {
            boundaryMask[vertex] = boundaryMask[graphPositionIds[vertex]];
        }

        size_t const targetFaces = std::max<size_t>(1,
                size_t(double(mesh.triangleCount()) * double(options.ratio)));
        size_t const targetIndices = std::min(mesh.indices.size(), targetFaces * 3);
        SimplifyOptions boundaryOptions = options.simplify;
        boundaryOptions.levels = 1;
        boundaryOptions.lockBorder = true;
        boundaryOptions.lockedVertices = &boundaryMask;
        boundaryOptions.vertexPositionIds = &graphPositionIds;
        boundaryOptions.seamCollapse = false;
        boundaryOptions.cornerSimplify = false;
        boundaryOptions.attributeQem = false;
        boundaryOptions.qualityGate = true;
        boundaryOptions.topologyOnlyGate = true;
        boundaryOptions.targetError = std::numeric_limits<float>::max();
        LodLevel boundaryLevel;
        simplifyIndices(mesh, mesh.indices, targetIndices, boundaryOptions, &boundaryLevel, nullptr);
        TopologyStats const sourceTopology = measureTopology(mesh, mesh.indices);
        boundaryLevel.topology = measureTopology(mesh, boundaryLevel.indices);
        bool const topologyOk = boundaryLevel.topology.duplicateTriangles == 0 &&
                boundaryLevel.topology.degenerateTriangles == 0 &&
                boundaryLevel.topology.flippedTriangles == 0 &&
                boundaryLevel.topology.nonManifoldEdges <= sourceTopology.nonManifoldEdges &&
                boundaryLevel.topology.boundaryEdges <= sourceTopology.boundaryEdges &&
                preservesBoundaryEdges(mesh.indices, boundaryLevel.indices);
        if (boundaryLevel.simplified && topologyOk) {
            LodGraphNode parent;
            parent.level = graph.levelCount;
            parent.children = graph.roots;
            parent.indices = std::move(boundaryLevel.indices);
            parent.selfError = boundaryLevel.worldError;
            parent.accumulatedError = boundaryLevel.worldError;
            parent.topology = measureTopology(mesh, parent.indices);
            parent.attributes = boundaryLevel.attributes;
            parent.simplified = true;
            parent.baseTriangles = graph.baseTriangles;
            parent.bounds = graph.nodes[graph.roots.front()].bounds;
            parent.cone = graph.nodes[graph.roots.front()].cone;
            for (size_t i = 1; i < graph.roots.size(); ++i) {
                parent.bounds = mergeSpheres(parent.bounds, graph.nodes[graph.roots[i]].bounds);
                parent.cone = mergeCones(parent.cone, graph.nodes[graph.roots[i]].cone);
            }
            uint32_t const parentId = uint32_t(graph.nodes.size());
            for (uint32_t child: graph.roots) {
                graph.nodes[child].parent = parentId;
            }
            graph.nodes.push_back(std::move(parent));
            graph.roots = { parentId };
            graph.levelCount += 1;
        }
    }

    // Keep one canonical id per exact position. Source seam duplicates and generated vertices
    // that landed on the same point then compare equal during cut assembly, which is what lets
    // selection drop faces produced twice from different attribute vertices.
    graph.positionIds.resize(graph.vertexCount, 0);
    for (uint32_t i = 0; i < sourceVertexCount && i < graph.vertexCount; ++i) {
        auto const position = graphPositions.find(positionKey(mesh.positions[i]));
        graph.positionIds[i] = position != graphPositions.end() ? position->second : i;
    }
    for (size_t g = 0; g < graph.generatedVertices.size(); ++g) {
        uint32_t const vertex = sourceVertexCount + uint32_t(g);
        if (vertex >= graph.vertexCount) {
            break;
        }
        auto const position = graphPositions.find(positionKey(graph.generatedVertices[g].position));
        graph.positionIds[vertex] = position != graphPositions.end() ? position->second : vertex;
    }

    if (stats != nullptr) {
        stats->generatedVertices = graph.generatedVertices.size();
        stats->totalSeconds = secondsSince(buildStart);
    }
    return graph;
}

LodGraphSelection selectLodGraph(LodGraph const& graph, ViewCamera const& camera,
        float thresholdPx) {
    return selectImpl(graph, camera, thresholdPx);
}

LodGraphSelection assembleLodSelection(LodGraph const& graph, ViewCamera const& camera,
        std::vector<uint32_t> nodes, uint64_t culledTriangles) {
    CameraBasis const basis = makeBasis(camera);
    NodeMetrics const metrics = makeNodeMetrics(graph, camera, basis);
    CutAtError cut;
    cut.culledTriangles = culledTriangles;
    cut.nodes.reserve(nodes.size());
    for (uint32_t nodeId: nodes) {
        if (nodeId >= graph.nodes.size()) {
            continue;
        }
        LodGraphNode const& node = graph.nodes[nodeId];
        if (metrics.culled[nodeId] != 0) {
            continue;
        }
        cut.nodes.push_back(nodeId);
        cut.triangles += node.triangleCount();
    }
    return selectionFromCut(graph, metrics, cut);
}

LodGraphCutGeometry compactLodSelection(LodGraph const& graph, LodGraphSelection const& selection,
        LodGraphCompactOptions const& options) {
    LodGraphCutGeometry geometry;
    uint32_t const graphSourceCount = graph.sourceVertexCount();
    geometry.indices = selection.indices;
    geometry.triangles = uint32_t(selection.indices.size() / 3);

    uint32_t sourceCount = graphSourceCount;
    if (options.compactSourceVertices) {
        // Source ids are dense, so a flat table beats a hash map. The table is thread-local to
        // keep a committed cut allocation-light when a renderer rebuilds it repeatedly.
        thread_local std::vector<int32_t> sourceRemap;
        sourceRemap.assign(graphSourceCount, -1);
        geometry.sourceVertexIds.reserve(
                std::min(size_t(graphSourceCount), geometry.indices.size()));
        for (uint32_t& vertex: geometry.indices) {
            if (vertex >= graphSourceCount) {
                continue;
            }
            int32_t& compact = sourceRemap[vertex];
            if (compact < 0) {
                compact = int32_t(geometry.sourceVertexIds.size());
                geometry.sourceVertexIds.push_back(vertex);
            }
            vertex = uint32_t(compact);
        }
        sourceCount = uint32_t(geometry.sourceVertexIds.size());
    }

    size_t const generatedCount = graph.generatedVertices.size();
    if (generatedCount != 0 && !geometry.indices.empty()) {
        thread_local std::vector<int32_t> remap;
        remap.assign(generatedCount, -1);
        geometry.generatedVertices.reserve(std::min(generatedCount, size_t(geometry.triangles)));
        for (uint32_t& vertex: geometry.indices) {
            if (vertex < graphSourceCount) {
                continue;
            }
            size_t const local = size_t(vertex - graphSourceCount);
            if (local >= generatedCount) {
                // Selection assembly only emits ids that exist in the graph. Keep the input intact
                // instead of silently folding a malformed id onto a valid vertex.
                continue;
            }
            int32_t& compact = remap[local];
            if (compact < 0) {
                compact = int32_t(geometry.generatedVertices.size());
                geometry.generatedVertices.push_back(graph.generatedVertices[local]);
                geometry.generatedSourceIds.push_back(uint32_t(local));
            }
            vertex = sourceCount + uint32_t(compact);
        }
    }
    geometry.sourceVertexCount = sourceCount;
    geometry.vertexCount = sourceCount + uint32_t(geometry.generatedVertices.size());
    return geometry;
}
LodGraphCut selectLodGraphCut(LodGraph const& graph, ViewCamera const& camera, float thresholdPx) {
    LodGraphCut cut;
    selectLodGraphCut(graph, camera, thresholdPx, cut);
    return cut;
}

void selectLodGraphCut(LodGraph const& graph, ViewCamera const& camera, float thresholdPx,
        LodGraphCut& cut) {
    auto initCut = [&](LodGraphCut& target) {
        target.nodes.clear();
        target.screenErrorPerNode.clear();
        target.nodesPerLevel.resize(graph.levelCount);
        std::fill(target.nodesPerLevel.begin(), target.nodesPerLevel.end(), 0);
        target.trianglesPerLevel.resize(graph.levelCount);
        std::fill(target.trianglesPerLevel.begin(), target.trianglesPerLevel.end(), 0);
        target.baseTriangles = graph.baseTriangles;
        target.selectedTriangles = 0;
        target.culledTriangles = 0;
    };
    initCut(cut);

    CameraBasis const basis = makeBasis(camera);
    ScreenErrorProjection const projection = makeScreenErrorProjection(camera);
    auto visit = [&](auto&& self, uint32_t nodeId, LodGraphCut& sink) -> void {
        if (nodeId >= graph.nodes.size()) {
            return;
        }
        LodGraphNode const& node = graph.nodes[nodeId];
        if (basis.valid && sphereOutsideFrustum(node.bounds, camera, basis)) {
            sink.culledTriangles += node.baseTriangles;
            return;
        }
        float const screenError = basis.valid ? screenErrorForNode(node, projection) : 0.0f;
        if (!node.children.empty() && screenError > thresholdPx) {
            for (uint32_t child: node.children) {
                self(self, child, sink);
            }
            return;
        }
        sink.nodes.push_back(nodeId);
        sink.screenErrorPerNode.push_back(screenError);
        uint64_t const triangles = node.triangleCount();
        sink.nodesPerLevel[node.level] += 1;
        sink.trianglesPerLevel[node.level] += triangles;
        sink.selectedTriangles += triangles;
    };
    auto appendCut = [&](LodGraphCut& target, LodGraphCut const& source) {
        target.nodes.insert(target.nodes.end(), source.nodes.begin(), source.nodes.end());
        target.screenErrorPerNode.insert(target.screenErrorPerNode.end(),
                source.screenErrorPerNode.begin(), source.screenErrorPerNode.end());
        target.selectedTriangles += source.selectedTriangles;
        target.culledTriangles += source.culledTriangles;
        for (size_t level = 0; level < target.nodesPerLevel.size(); ++level) {
            target.nodesPerLevel[level] += source.nodesPerLevel[level];
            target.trianglesPerLevel[level] += source.trianglesPerLevel[level];
        }
    };
    std::unordered_map<uint32_t, std::vector<uint32_t>> alternatives;
    for (uint32_t root: graph.roots) {
        uint32_t const group = graph.nodes[root].alternativeGroup;
        if (group == 0) {
            visit(visit, root, cut);
            continue;
        }
        alternatives[group].push_back(root);
    }
    for (auto const& entry: alternatives) {
        LodGraphCut best;
        initCut(best);
        float bestWorst = std::numeric_limits<float>::max();
        bool found = false;
        for (uint32_t root: entry.second) {
            LodGraphCut candidate;
            initCut(candidate);
            visit(visit, root, candidate);
            float worst = 0.0f;
            for (float error: candidate.screenErrorPerNode) {
                worst = std::max(worst, error);
            }
            if (!found || worst < bestWorst - 1e-5f ||
                    (worst <= bestWorst + 1e-5f &&
                            candidate.selectedTriangles < best.selectedTriangles)) {
                best = std::move(candidate);
                bestWorst = worst;
                found = true;
            }
        }
        if (found) {
            appendCut(cut, best);
        }
    }
}

LodGraphSelection selectLodGraphAtRatio(LodGraph const& graph, ViewCamera const& camera,
        float targetTriangleRatio, float maxThresholdPx) {
    CameraBasis const basis = makeBasis(camera);
    NodeMetrics const metrics = makeNodeMetrics(graph, camera, basis);
    CutAtError const rootCut = cutAtError(graph, metrics, std::numeric_limits<float>::infinity());
    uint64_t const visibleBase = graph.baseTriangles > rootCut.culledTriangles
                                         ? graph.baseTriangles - rootCut.culledTriangles
                                         : graph.baseTriangles;
    if (visibleBase == 0) {
        return selectionFromCut(graph, metrics, rootCut);
    }

    float const clampedRatio = std::clamp(targetTriangleRatio, 0.0f, 1.0f);
    uint64_t const budget = uint64_t(std::ceil(double(visibleBase) * double(clampedRatio)));
    if (rootCut.triangles >= budget) {
        // The roots are the coarsest legal cut, so no selection can get under this budget.
        return selectionFromCut(graph, metrics, rootCut);
    }

    float const ceiling = std::isfinite(maxThresholdPx) ? maxThresholdPx : 0.0f;
    CutAtError const atCeiling = cutAtError(graph, metrics, ceiling);
    if (atCeiling.triangles <= budget) {
        // The quality ceiling is reachable below the budget: keep the extra saving.
        return selectionFromCut(graph, metrics, atCeiling);
    }

    // Binary search the smallest error threshold whose minimum-triangle cut fits the budget.
    float low = 0.0f;
    float high = cutWorstScreenError(metrics, rootCut.nodes);
    for (int iteration = 0; iteration < 32; ++iteration) {
        float const middle = (low + high) * 0.5f;
        CutAtError const candidate = cutAtError(graph, metrics, middle);
        if (candidate.triangles <= budget) {
            high = middle;
        } else {
            low = middle;
        }
    }

    CutAtError cut = cutAtError(graph, metrics, high);
    refineCutWithinBudget(graph, metrics, budget,
            std::isfinite(maxThresholdPx) ? maxThresholdPx : 0.0f, &cut);
    // An alternative root can make the root cut look cheap while its ordinary sibling forces the
    // refinement above the budget. Repair such cuts by replacing each oversize ordinary subtree
    // with its shared source-domain parent when that fits. This is an eligibility repair, not a
    // quality-directed choice; it only runs after the cut is already over budget.
    if (cut.triangles > budget) {
        std::map<uint32_t, std::pair<uint32_t, uint32_t>> groups;
        for (uint32_t root: graph.roots) {
            uint32_t const group = graph.nodes[root].alternativeGroup;
            if (group == 0) {
                continue;
            }
            auto& roots = groups[group];
            if (graph.nodes[root].simplified) {
                roots.second = root;
            } else {
                roots.first = root;
            }
        }
        for (auto const& entry: groups) {
            uint32_t const ordinary = entry.second.first;
            uint32_t const parent = entry.second.second;
            if (ordinary == UINT32_MAX || parent == UINT32_MAX) {
                continue;
            }
            std::vector<uint8_t> inSubtree(graph.nodes.size(), 0);
            std::function<void(uint32_t)> markSubtree = [&](uint32_t nodeId) {
                if (inSubtree[nodeId] != 0) {
                    return;
                }
                inSubtree[nodeId] = 1;
                for (uint32_t child: graph.nodes[nodeId].children) {
                    markSubtree(child);
                }
            };
            markSubtree(ordinary);
            uint64_t groupTriangles = 0;
            for (uint32_t nodeId: cut.nodes) {
                if (inSubtree[nodeId] != 0) {
                    groupTriangles += graph.nodes[nodeId].triangleCount();
                }
            }
            uint64_t const parentTriangles = graph.nodes[parent].triangleCount();
            if (groupTriangles <= parentTriangles) {
                continue;
            }
            uint64_t const repaired = cut.triangles - groupTriangles + parentTriangles;
            if (repaired > budget) {
                continue;
            }
            cut.nodes.erase(std::remove_if(cut.nodes.begin(), cut.nodes.end(),
                    [&](uint32_t nodeId) { return inSubtree[nodeId] != 0; }),
                    cut.nodes.end());
            cut.nodes.push_back(parent);
            cut.triangles = repaired;
        }
    }
    return selectionFromCut(graph, metrics, cut);
}

LodTierProfile lodTierProfile(LodTier tier) noexcept {
    switch (tier) {
        case LodTier::MaximumQuality:
            return { "maximum", 0.85f, 0.75f };
        case LodTier::Balanced:
            return { "balanced", 0.50f, 1.50f };
        case LodTier::Aggressive:
            return { "aggressive", 0.25f, 3.00f };
    }
    return { "balanced", 0.50f, 1.50f };
}

LodGraphSelection selectLodGraphTier(LodGraph const& graph, ViewCamera const& camera,
        LodTier tier) {
    LodTierProfile const profile = lodTierProfile(tier);
    return selectLodGraphAtRatio(graph, camera, profile.targetTriangleRatio,
            profile.maxScreenErrorPx);
}

} // namespace manymesh
} // namespace filament
