/**
 * glTF building and optimization (SRS AP-03).
 * Compression: EXT_meshopt_compression — the decoder ships inside three-stdlib,
 * so the browser never loads a decoder from an external CDN (SRS 3D-01).
 */
import { createHash } from 'node:crypto';

import { Document, Logger, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, simplify, simplifyPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { BufferAttribute, BufferGeometry } from 'three';

const QUIET = new Logger(Logger.Verbosity.WARN);

export async function createIO() {
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
  return new NodeIO()
    .setLogger(QUIET)
    .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
    .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
}

/** Compute smooth vertex normals for an indexed triangle mesh. */
export function computeNormals(positions, indices) {
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(positions, 3));
  g.setIndex(new BufferAttribute(indices, 1));
  g.computeVertexNormals();
  return g.getAttribute('normal').array;
}

/**
 * @param {{meshKey: string, positions: Float32Array, normals?: Float32Array, indices: Uint32Array}[]} parts
 * @param {{color?: [number, number, number, number]}} [opts]
 */
export function buildDocument(parts, opts = {}) {
  const doc = new Document().setLogger(QUIET);
  const buffer = doc.createBuffer();
  const scene = doc.createScene('anatomy');
  const material = doc
    .createMaterial('bone')
    .setBaseColorFactor(opts.color ?? [0.91, 0.88, 0.83, 1])
    .setRoughnessFactor(0.7)
    .setMetallicFactor(0);

  const seen = new Set();
  for (const part of parts) {
    if (seen.has(part.meshKey)) throw new Error(`duplicate mesh_key: ${part.meshKey}`);
    seen.add(part.meshKey);
    const normals = part.normals ?? computeNormals(part.positions, part.indices);
    const prim = doc
      .createPrimitive()
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(part.positions).setBuffer(buffer))
      .setAttribute(
        'NORMAL',
        doc.createAccessor().setType('VEC3').setArray(new Float32Array(normals)).setBuffer(buffer),
      )
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(part.indices).setBuffer(buffer))
      .setMaterial(material);
    const mesh = doc.createMesh(part.meshKey).addPrimitive(prim);
    scene.addChild(doc.createNode(part.meshKey).setMesh(mesh));
  }
  return doc;
}

/** Clone a document via a GLB round trip (gltf-transform has no deep clone API). */
async function cloneDocument(io, doc) {
  return io.readBinary(await io.writeBinary(doc));
}

function triangleCount(prim) {
  const idx = prim.getIndices();
  return (idx ? idx.getCount() : prim.getAttribute('POSITION').getCount()) / 3;
}

/**
 * Simplify only primitives above `maxTriangles` down to about that count (ADR-066): a few very
 * dense scans (intercostals, external oblique) otherwise dominate LOD0. Smaller meshes keep
 * full detail. Returns the number of primitives changed.
 */
export function capTriangles(doc, maxTriangles, error = 0.01) {
  let changed = 0;
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      const tris = triangleCount(prim);
      if (tris <= maxTriangles) continue;
      simplifyPrimitive(prim, { simplifier: MeshoptSimplifier, ratio: maxTriangles / tris, error });
      changed++;
    }
  }
  return changed;
}

/**
 * Produce LOD0 (full detail, optionally capped per mesh) and LOD1 (simplified) GLB binaries.
 * @returns {Promise<{lod0: Uint8Array, lod1: Uint8Array}>}
 */
export async function optimizeLods(io, doc, { lod1Ratio = 0.5, lod1Error = 0.01, lod0MaxTriangles } = {}) {
  await MeshoptSimplifier.ready;
  const base = await cloneDocument(io, doc);
  await base.transform(dedup(), weld(), prune({ keepLeaves: true }));
  if (lod0MaxTriangles) capTriangles(base, lod0MaxTriangles);

  const lod0Doc = await cloneDocument(io, base);
  await lod0Doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium' }));

  const lod1Doc = await cloneDocument(io, base);
  await lod1Doc.transform(
    simplify({ simplifier: MeshoptSimplifier, ratio: lod1Ratio, error: lod1Error }),
    dedup(),
    prune({ keepLeaves: true }),
    meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
  );

  return { lod0: await io.writeBinary(lod0Doc), lod1: await io.writeBinary(lod1Doc) };
}

/** Mesh keys (node names that carry a mesh) and triangle counts of a GLB. */
export async function inspectGlb(io, bytes) {
  const doc = await io.readBinary(bytes);
  const meshes = [];
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    let triangles = 0;
    for (const prim of mesh.listPrimitives()) {
      const idx = prim.getIndices();
      triangles += (idx ? idx.getCount() : prim.getAttribute('POSITION').getCount()) / 3;
    }
    meshes.push({ meshKey: node.getName(), triangles });
  }
  return { meshes, triangles: meshes.reduce((s, m) => s + m.triangles, 0) };
}

export function sha256(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}
