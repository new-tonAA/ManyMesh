"use strict";

// Research-only attribute-complete Draco comparator.  The payload includes
// the encoded position/normal/UV mesh plus the raw uint32 material/submesh
// records.  It deliberately does not alter .mmb or the production renderer.

const fs = require("node:fs");
const { createHash } = require("node:crypto");
const { performance } = require("node:perf_hooks");
const draco = require("../../third_party/draco/javascript/npm/draco3d");

function quantBounds(values, components) {
    const lower = new Array(components).fill(Infinity);
    const upper = new Array(components).fill(-Infinity);
    for (let i = 0; i < values.length; i++) {
        const axis = i % components;
        lower[axis] = Math.min(lower[axis], values[i]);
        upper[axis] = Math.max(upper[axis], values[i]);
    }
    const origin = lower.map(value => Math.floor(value * 64) / 64);
    const range = Math.max(...upper.map((value, axis) => value - origin[axis]));
    return { origin: Float32Array.from(origin), range: Math.ceil(range * 64) / 64 };
}

function addAttribute(builder, mesh, type, values, components) {
    builder.AddFloatAttributeToMesh(
        mesh, type, values.length / components, components, values);
}

function encode(module, input, bits) {
    const positions = Float32Array.from(input.positions.flat());
    const normals = Float32Array.from(input.normals.flat());
    const uvs = Float32Array.from(input.uvs.flat());
    const faces = Uint32Array.from(input.triangles.flat());
    const positionBounds = quantBounds(positions, 3);
    const normalBounds = {origin: new Float32Array([-1, -1, -1]), range: 2};
    const uvBounds = quantBounds(uvs, 2);
    const mesh = new module.Mesh();
    const builder = new module.MeshBuilder();
    const encoder = new module.Encoder();
    const encoded = new module.DracoInt8Array();
    try {
        builder.AddFacesToMesh(mesh, faces.length / 3, faces);
        addAttribute(builder, mesh, module.POSITION, positions, 3);
        addAttribute(builder, mesh, module.NORMAL, normals, 3);
        addAttribute(builder, mesh, module.TEX_COORD, uvs, 2);
        encoder.SetSpeedOptions(5, 5);
        encoder.SetEncodingMethod(module.MESH_EDGEBREAKER_ENCODING);
        encoder.SetAttributeExplicitQuantization(
            module.POSITION, bits, 3, positionBounds.origin, positionBounds.range);
        encoder.SetAttributeExplicitQuantization(
            module.NORMAL, bits, 3, normalBounds.origin, normalBounds.range);
        encoder.SetAttributeExplicitQuantization(
            module.TEX_COORD, bits, 2, uvBounds.origin, uvBounds.range);
        const length = encoder.EncodeMeshToDracoBuffer(mesh, encoded);
        if (length <= 0) throw new Error("Draco encoder rejected the attribute mesh");
        return {
            bytes: Buffer.from(Array.from({length}, (_, i) => encoded.GetValue(i))),
            positionBounds, normalBounds, uvBounds,
        };
    } finally {
        for (const object of [encoded, encoder, builder, mesh]) module.destroy(object);
    }
}

function getAttribute(module, decoder, mesh, type, components) {
    const id = decoder.GetAttributeId(mesh, type);
    if (id < 0) throw new Error(`Draco attribute ${type} missing`);
    const attribute = decoder.GetAttribute(mesh, id);
    const count = mesh.num_points() * components;
    const pointer = module._malloc(count * 4);
    try {
        if (!pointer || !decoder.GetAttributeDataArrayForAllPoints(
            mesh, attribute, module.DT_FLOAT32, count * 4, pointer)) {
            throw new Error(`Draco attribute ${type} extraction failed`);
        }
        return module.HEAPF32.slice(pointer / 4, pointer / 4 + count);
    } finally {
        module._free(pointer);
    }
}

function decode(module, bytes) {
    const decoder = new module.Decoder();
    const mesh = new module.Mesh();
    const buffer = new module.DecoderBuffer();
    let facePointer = 0;
    try {
        buffer.Init(bytes, bytes.length);
        const status = decoder.DecodeBufferToMesh(buffer, mesh);
        if (!status.ok()) throw new Error(status.error_msg());
        const faceCount = mesh.num_faces() * 3;
        facePointer = module._malloc(faceCount * 4);
        if (!facePointer || !decoder.GetTrianglesUInt32Array(mesh, faceCount * 4, facePointer)) {
            throw new Error("Draco triangle extraction failed");
        }
        return {
            positions: getAttribute(module, decoder, mesh, module.POSITION, 3),
            normals: getAttribute(module, decoder, mesh, module.NORMAL, 3),
            uvs: getAttribute(module, decoder, mesh, module.TEX_COORD, 2),
            indices: module.HEAPU32.slice(facePointer / 4, facePointer / 4 + faceCount),
        };
    } finally {
        module._free(facePointer);
        for (const object of [buffer, mesh, decoder]) module.destroy(object);
    }
}

async function main() {
    if (process.argv.length !== 4) {
        throw new Error("usage: node attribute_codec_baseline.cjs input.json output.json");
    }
    const module = await draco.createEncoderModule({});
    const decoder = await draco.createDecoderModule({});
    const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
    const results = [];
    for (const bits of input.bits) {
        let result = {codec: "draco-attributes", bits};
        try {
            const start = performance.now();
            const encoded = encode(module, input, bits);
            const encodeMs = performance.now() - start;
            const decoded = decode(decoder, encoded.bytes);
            const decodeMs = [];
            for (let rep = 0; rep < 11; rep++) {
                const tick = performance.now();
                decode(decoder, encoded.bytes);
                decodeMs.push(performance.now() - tick);
            }
            const faceAttributeBytes = input.triangles.length * 8;
            result = {
                ...result,
                codecBytes: encoded.bytes.length,
                faceAttributeBytes,
                bytes: encoded.bytes.length + faceAttributeBytes,
                encodeMs,
                decodeMs,
                payloadSha256: createHash("sha256").update(encoded.bytes).digest("hex"),
                positions: Array.from(decoded.positions),
                normals: Array.from(decoded.normals),
                uvs: Array.from(decoded.uvs),
                indices: Array.from(decoded.indices),
            };
        } catch (error) {
            result.error = error.message;
        }
        results.push(result);
    }
    fs.writeFileSync(process.argv[3], JSON.stringify({results}));
}

if (require.main === module) main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
