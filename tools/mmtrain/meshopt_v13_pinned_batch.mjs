import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const [modulePath, inputPath, outputPath] = process.argv.slice(2);
if (process.argv.length !== 5) {
    throw new Error("Expected a v1.3 module path, input, and output");
}
const { MeshoptSimplifier } = await import(pathToFileURL(modulePath).href);
await MeshoptSimplifier.ready;

const requests = JSON.parse(readFileSync(inputPath, "utf8"));
const responses = requests.map(({ positions, indices, quota, pins }) => {
    const xyz = Float32Array.from(positions);
    const triangles = Uint32Array.from(indices);
    if (quota * 3 === indices.length) {
        return { indices, error: 0 };
    }
    const locks = new Uint8Array(xyz.length / 3);
    for (const vertex of pins) {
        if (!Number.isInteger(vertex) || vertex < 0 || vertex >= locks.length) {
            throw new Error("Invalid locked vertex index");
        }
        locks[vertex] = 1;
    }
    const [result, error] = MeshoptSimplifier.simplifyWithAttributes(
        triangles, xyz, 3, new Float32Array(), 0, [], locks, quota * 3, 1e6, ["LockBorder"],
    );
    return { indices: Array.from(result), error };
});
writeFileSync(outputPath, JSON.stringify(responses), { flag: "wx" });
