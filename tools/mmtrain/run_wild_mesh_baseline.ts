#!/usr/bin/env node
/**
 * Research harness for the pinned third-party implementation of
 * "Simplifying Textured Triangle Meshes in the Wild".
 *
 * Run from that checkout with its pinned dependencies installed:
 *   node --import tsx /mnt/e/ManyMesh/tools/mmtrain/run_wild_mesh_baseline.ts \
 *     /mnt/e/.../src/simplification/simplify.ts input.obj target_faces output.json
 */

import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';

type Face = [number, number, number];
type Position = { x: number; y: number; z: number };
type RawMesh = { positions: Position[]; faces: Face[] };

function parseObj(text: string): RawMesh {
  const sourcePositions: Position[] = [];
  const sourceFaces: Face[] = [];
  for (const line of text.split(/\r?\n/)) {
    const fields = line.trim().split(/\s+/);
    if (fields[0] === 'v' && fields.length >= 4) {
      const values = fields.slice(1, 4).map(Number);
      if (values.some((value) => !Number.isFinite(value))) {
        throw new Error(`Invalid vertex line: ${line}`);
      }
      sourcePositions.push({ x: values[0]!, y: values[1]!, z: values[2]! });
    } else if (fields[0] === 'f' && fields.length >= 4) {
      const ids = fields.slice(1).map((item) => {
        const value = Number(item.split('/', 1)[0]);
        if (!Number.isInteger(value) || value === 0) throw new Error(`Invalid face index: ${item}`);
        const id = value > 0 ? value - 1 : sourcePositions.length + value;
        if (id < 0 || id >= sourcePositions.length) throw new Error(`Face index out of range: ${item}`);
        return id;
      });
      for (let index = 1; index + 1 < ids.length; index += 1) {
        sourceFaces.push([ids[0]!, ids[index]!, ids[index + 1]!]);
      }
    }
  }
  if (sourcePositions.length === 0 || sourceFaces.length === 0) {
    throw new Error('OBJ contains no triangle geometry.');
  }

  // Match the pinned CLI's GROUP_VERTEX_WELD_TOLERANCE and quantization rule.
  const weldedPositions: Position[] = [];
  const vertexByPosition = new Map<string, number>();
  const remap = sourcePositions.map((position) => {
    const key = `${Math.round(position.x * 1e9)},${Math.round(position.y * 1e9)},${Math.round(position.z * 1e9)}`;
    const existing = vertexByPosition.get(key);
    if (existing !== undefined) return existing;
    const id = weldedPositions.length;
    vertexByPosition.set(key, id);
    weldedPositions.push(position);
    return id;
  });
  return {
    positions: weldedPositions,
    faces: sourceFaces.map(([a, b, c]) => [remap[a]!, remap[b]!, remap[c]!]),
  };
}

function sha256(bytes: Uint8Array): string {
  return createHash('sha256').update(bytes).digest('hex');
}

async function main(): Promise<void> {
  const [, , simplifierModule, inputPath, targetText, outputPath] = process.argv;
  if (!simplifierModule || !inputPath || !targetText || !outputPath) {
    throw new Error('Expected: simplifier.ts input.obj target_faces output.json');
  }
  const targetFaceCount = Number(targetText);
  if (!Number.isInteger(targetFaceCount) || targetFaceCount <= 0) {
    throw new Error(`Invalid target face count: ${targetText}`);
  }
  const started = performance.now();
  const sourceBytes = await readFile(inputPath);
  const source = parseObj(sourceBytes.toString('utf8'));
  const moduleUrl = pathToFileURL(simplifierModule).href;
  const { simplifyRawMesh } = await import(moduleUrl) as {
    simplifyRawMesh: (mesh: RawMesh, options: { targetFaceCount: number }) => {
      rawMesh: RawMesh;
      stats: Record<string, unknown>;
    };
  };
  const result = simplifyRawMesh(source, { targetFaceCount });
  const elapsedMs = performance.now() - started;
  const receipt = {
    inputPath,
    inputSha256: sha256(sourceBytes),
    targetFaceCount,
    inputVertexCount: source.positions.length,
    inputFaceCount: source.faces.length,
    outputPositions: result.rawMesh.positions.map(({ x, y, z }) => [x, y, z]),
    outputFaces: result.rawMesh.faces,
    stats: result.stats,
    elapsedMs,
  };
  await writeFile(outputPath, `${JSON.stringify(receipt)}\n`, 'utf8');
  process.stdout.write(`${JSON.stringify({
    outputPath,
    inputFaces: source.faces.length,
    outputFaces: result.rawMesh.faces.length,
    targetFaceCount,
    elapsedMs,
    stoppedReason: result.stats.stoppedReason,
  })}\n`);
}

main().catch((error: unknown) => {
  process.stderr.write(`${error instanceof Error ? error.stack : String(error)}\n`);
  process.exitCode = 1;
});
