"use strict";

const fs = require("fs");
const path = require("path");
const encoder = require(path.resolve(__dirname,
    "../../third_party/meshoptimizer/js/meshopt_encoder.js"));

async function main() {
    if (process.argv.length !== 4) {
        throw new Error("usage: node meshopt_reorder_indices.cjs input.json output.json");
    }
    await encoder.ready;
    const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
    const indices = Uint32Array.from(input.indices);
    if (indices.length === 0 || indices.length % 3 !== 0) {
        throw new Error("indices must contain a non-empty triangle list");
    }
    const [remap, unique] = encoder.reorderMesh(indices, true);
    fs.writeFileSync(process.argv[3], JSON.stringify({
        indices: Array.from(indices),
        remap: Array.from(remap),
        uniqueVertices: unique,
        inputTriangles: indices.length / 3,
        outputTriangles: indices.length / 3,
        mode: "meshopt_optimizeVertexCache",
    }));
}

main().catch((error) => {
    process.stderr.write(String(error && error.stack || error) + "\n");
    process.exitCode = 1;
});
