"use strict";

const fs = require("fs");
const path = require("path");
const simplifier = require(path.resolve(__dirname,
    "../../third_party/meshoptimizer/js/meshopt_simplifier.js"));

async function main() {
    const [, , inputPath, outputPath] = process.argv;
    if (process.argv.length !== 4) {
        throw new Error("Expected input and output paths");
    }
    const patches = JSON.parse(fs.readFileSync(inputPath, "utf8"));
    await simplifier.ready;
    const output = patches.map((patch) => {
        const indices = Uint32Array.from(patch.indices);
        const positions = Float32Array.from(patch.positions);
        const target = patch.quota * 3;
        if (target === indices.length) {
            return {indices: patch.indices, error: 0};
        }
        const [reduced, error] = simplifier.simplify(indices, positions, 3, target, 1e6,
            ["LockBorder"]);
        return {indices: Array.from(reduced), error};
    });
    fs.writeFileSync(outputPath, JSON.stringify(output), {flag: "wx"});
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
