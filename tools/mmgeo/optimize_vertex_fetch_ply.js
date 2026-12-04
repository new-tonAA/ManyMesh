#!/usr/bin/env node
// Research-only zero-quality-loss vertex-fetch compaction for renderer PLYs.
// It reorders referenced vertices and indices with meshoptimizer 0.18; it does
// not simplify triangles or change any per-vertex/per-face attributes.

const fs = require('fs');
const crypto = require('crypto');
const path = require('path');
const MeshoptEncoder = require('../../third_party/meshoptimizer/js/meshopt_encoder.js');

function sha256(buffer) {
  return crypto.createHash('sha256').update(buffer).digest('hex');
}

function argument(name) {
  const index = process.argv.indexOf(name);
  if (index < 0 || index + 1 >= process.argv.length)
    throw new Error(`missing ${name}`);
  return process.argv[index + 1];
}

function parsePly(buffer) {
  const marker = Buffer.from('end_header');
  const markerOffset = buffer.indexOf(marker);
  if (markerOffset < 0)
    throw new Error('missing end_header');
  let dataOffset = markerOffset + marker.length;
  if (buffer[dataOffset] === 13 && buffer[dataOffset + 1] === 10)
    dataOffset += 2;
  else if (buffer[dataOffset] === 10 || buffer[dataOffset] === 13)
    dataOffset += 1;
  const header = buffer.subarray(0, markerOffset).toString('ascii').split(/\r?\n/);
  const vertexLine = header.find((line) => line.startsWith('element vertex '));
  const faceLine = header.find((line) => line.startsWith('element face '));
  if (!vertexLine || !faceLine)
    throw new Error('PLY needs vertex and face elements');
  const vertexCount = Number(vertexLine.split(/\s+/)[2]);
  const faceCount = Number(faceLine.split(/\s+/)[2]);
  const vertexStart = header.indexOf(vertexLine);
  const faceStart = header.indexOf(faceLine);
  const vertexProperties = header.slice(vertexStart + 1, faceStart)
      .filter((line) => line.startsWith('property float ')).length;
  const faceUintProperties = header.slice(faceStart + 1)
      .filter((line) => line.startsWith('property uint ')).length;
  if (vertexProperties !== 8 || faceUintProperties !== 2)
    throw new Error(`expected 8 float vertex fields and 2 uint face fields, got ${vertexProperties}/${faceUintProperties}`);
  const vertexStride = vertexProperties * 4;
  const faceStride = 1 + 3 * 4 + faceUintProperties * 4;
  const vertexBytes = vertexCount * vertexStride;
  const expected = dataOffset + vertexBytes + faceCount * faceStride;
  if (expected > buffer.length)
    throw new Error('PLY payload is truncated');
  const vertices = buffer.subarray(dataOffset, dataOffset + vertexBytes);
  const indices = new Uint32Array(faceCount * 3);
  const materials = new Uint32Array(faceCount);
  const submeshes = new Uint32Array(faceCount);
  let cursor = dataOffset + vertexBytes;
  for (let face = 0; face < faceCount; ++face) {
    if (buffer[cursor++] !== 3)
      throw new Error('only triangular faces are supported');
    for (let corner = 0; corner < 3; ++corner) {
      indices[face * 3 + corner] = buffer.readUInt32LE(cursor);
      cursor += 4;
    }
    materials[face] = buffer.readUInt32LE(cursor);
    cursor += 4;
    submeshes[face] = buffer.readUInt32LE(cursor);
    cursor += 4;
  }
  return {vertexCount, faceCount, vertexStride, vertices, indices, materials, submeshes};
}

function writePly(parsed, remappedVertices, indices, uniqueVertices, output) {
  const header = [
    'ply', 'format binary_little_endian 1.0',
    `element vertex ${uniqueVertices}`,
    'property float x', 'property float y', 'property float z',
    'property float nx', 'property float ny', 'property float nz',
    'property float s', 'property float t',
    `element face ${parsed.faceCount}`,
    'property list uchar int vertex_indices',
    'property uint material_id', 'property uint submesh_id', 'end_header', '',
  ].join('\n');
  const faces = Buffer.alloc(parsed.faceCount * 21);
  let cursor = 0;
  for (let face = 0; face < parsed.faceCount; ++face) {
    faces[cursor++] = 3;
    for (let corner = 0; corner < 3; ++corner) {
      faces.writeUInt32LE(indices[face * 3 + corner], cursor);
      cursor += 4;
    }
    faces.writeUInt32LE(parsed.materials[face], cursor);
    cursor += 4;
    faces.writeUInt32LE(parsed.submeshes[face], cursor);
    cursor += 4;
  }
  fs.mkdirSync(path.dirname(output), {recursive: true});
  fs.writeFileSync(output, Buffer.concat([Buffer.from(header, 'ascii'), remappedVertices, faces]));
}

async function main() {
  const input = argument('--input');
  const output = argument('--output');
  const source = fs.readFileSync(input);
  const parsed = parsePly(source);
  await MeshoptEncoder.ready;
  const originalIndices = new Uint32Array(parsed.indices);
  const indices = new Uint32Array(parsed.indices);
  const [remap, uniqueVertices] = MeshoptEncoder.reorderMesh(indices, false);
  const remappedVertices = Buffer.alloc(uniqueVertices * parsed.vertexStride);
  const copied = new Uint8Array(parsed.vertexCount);
  for (const oldIndex of originalIndices) {
    if (copied[oldIndex])
      continue;
    const newIndex = remap[oldIndex];
    if (newIndex >= uniqueVertices)
      throw new Error(`invalid remap ${oldIndex} -> ${newIndex}`);
    parsed.vertices.copy(remappedVertices, newIndex * parsed.vertexStride,
        oldIndex * parsed.vertexStride, (oldIndex + 1) * parsed.vertexStride);
    copied[oldIndex] = 1;
  }
  writePly(parsed, remappedVertices, indices, uniqueVertices, output);
  const result = {
    status: 'vertex_fetch_compacted_ply',
    input: {path: input, sha256: sha256(source), vertices: parsed.vertexCount,
            faces: parsed.faceCount, bytes: source.length},
    output: {path: output, sha256: sha256(fs.readFileSync(output)),
             vertices: uniqueVertices, faces: parsed.faceCount,
             bytes: fs.statSync(output).size},
    quality: 'index and vertex attributes are unchanged; only order and unused vertices differ',
    meshoptimizer: '0.18 vertex-fetch remap via third_party/meshoptimizer/js/meshopt_encoder.js',
  };
  fs.writeFileSync(`${output}.json`, `${JSON.stringify(result, null, 2)}\n`);
  console.log(JSON.stringify(result, null, 2));
}

main().catch((error) => { console.error(error.stack || error); process.exit(1); });
