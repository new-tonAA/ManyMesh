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

#ifndef TNT_MANYMESH_CLUSTERIZER_H
#define TNT_MANYMESH_CLUSTERIZER_H

#include <manymesh/Cluster.h>
#include <manymesh/Mesh.h>

#include <stdint.h>

namespace filament {
namespace manymesh {

//! Meshlet construction policy used by the research harness. Greedy is the production default;
//! cache scan consumes a vertex-cache-optimized index order and groups consecutive triangles.
enum class ClusterBuildMode : uint8_t {
    Greedy,
    CacheScan,
    OverdrawGreedy,
    //! Spatially reorder triangles before the normal greedy meshlet builder.
    //! This is research-only: it changes the hierarchy construction, not the cut selector.
    SpatialScan,
    //! Traverse triangle adjacency while prioritizing edges likely to become silhouettes.
    //! This is research-only and uses a fixed view-sphere proxy.
    ContourScan,
    //! Traverse triangle adjacency by maximum shared-edge affinity, preferring long smooth
    //! edges so high-cost geometric boundaries stay inside a cluster. Research-only.
    AffinityScan,
};

struct ClusterizeOptions {
    //! meshopt_buildMeshlets hard limits: maxVertices <= 255 and maxTriangles <= 512.
    uint32_t maxVertices = 128;
    uint32_t maxTriangles = 128;

    //! 0 makes clusters purely size driven, 1 makes meshoptimizer favour cone-cullable ones.
    float coneWeight = 0.0f;

    //! Split the mesh into connected charts before clustering. A chart boundary is created by
    //! duplicated vertices, which is how importers represent UV and normal seams. Keeping
    //! clusters inside one chart makes those seams cluster borders, so the border lock below
    //! cannot collapse them and tear the surface. Meshes without attribute seams are one chart.
    bool splitCharts = true;

    //! Research-only chart policy: join edge endpoints with identical position and UV values
    //! even when imported vertex IDs carry different normals. Material and submesh boundaries
    //! remain separate, and the simplifier still applies its normal gate. Disabled by default.
    bool mergeNormalSeams = false;

    //! The upstream greedy builder remains the default. CacheScan is research-only.
    ClusterBuildMode buildMode = ClusterBuildMode::Greedy;
};

/**
 * Splits a mesh into clusters (meshlets) and computes their bounding sphere and normal cone.
 *
 * Clusters are the unit of everything that follows: simplification, error measurement and
 * per-view selection. The union of all clusters is exactly the input triangle set, with no
 * duplicates and no omissions.
 */
ClusterSet clusterize(Mesh const& mesh, ClusterizeOptions const& options = {});

} // namespace manymesh
} // namespace filament

#endif // TNT_MANYMESH_CLUSTERIZER_H
