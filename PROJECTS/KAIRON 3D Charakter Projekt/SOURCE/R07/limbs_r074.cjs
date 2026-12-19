'use strict';
// R07.4: hands, feet, head and pelvic closure for the CYBER RESONANCE 3D / KAIRON 3D prototype.
// Deterministic: same input and options produce the same bytes (LF, no timestamps).
const fs = require('node:fs');
const crypto = require('node:crypto');

const HEADER = '# R07.4 prototype';

const headSections = [
  [0, 1.620, 0, 0.075, 0.070],
  [0, 1.670, 0, 0.090, 0.090],
  [0, 1.730, 0, 0.095, 0.100],
  [0, 1.790, 0, 0.090, 0.100],
  [0, 1.840, 0, 0.070, 0.085],
  [0, 1.880, 0, 0.030, 0.045],
  [0, 1.895, 0, 0.030, 0.045],
];

const handSections = [
  [0.345, 0.965, 0.005, 0.045, 0.040],
  [0.345, 0.925, 0.005, 0.050, 0.045],
  [0.345, 0.885, 0.005, 0.045, 0.038],
  [0.345, 0.845, 0.005, 0.030, 0.025],
  [0.345, 0.815, 0.005, 0.020, 0.020],
];

const footSections = [
  [0.140, 0.130, -0.060, 0.050, 0.040],
  [0.140, 0.100, 0.000, 0.058, 0.042],
  [0.140, 0.070, 0.060, 0.060, 0.042],
  [0.140, 0.050, 0.120, 0.065, 0.045],
  [0.140, 0.040, 0.170, 0.055, 0.038],
  [0.140, 0.035, 0.210, 0.035, 0.022],
  [0.140, 0.035, 0.240, 0.020, 0.015],
];

function parseOBJ(text) {
  const V = [];
  const F = [];
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line) continue;
    if (line.startsWith('v ')) {
      const p = line.split(/\s+/);
      V.push([Number(p[1]), Number(p[2]), Number(p[3])]);
    } else if (line.startsWith('f ')) {
      const p = line.split(/\s+/).slice(1);
      F.push(p.map((t) => Number(t.split('/')[0]) - 1));
    }
  }
  return { V, F };
}

function edgeKey(a, b) {
  return a < b ? a + ':' + b : b + ':' + a;
}

function buildEdges(F) {
  const E = new Map();
  for (const f of F) {
    for (let i = 0; i < 4; i++) {
      const a = f[i];
      const b = f[(i + 1) % 4];
      const k = edgeKey(a, b);
      if (!E.has(k)) E.set(k, []);
      E.get(k).push([a, b]);
    }
  }
  return E;
}

function boundaryLoops(E) {
  const succ = new Map();
  const pred = new Map();
  for (const eds of E.values()) {
    if (eds.length !== 1) continue;
    const [a, b] = eds[0];
    if (!succ.has(a)) succ.set(a, []);
    succ.get(a).push(b);
    if (!pred.has(b)) pred.set(b, []);
    pred.get(b).push(a);
  }
  for (const [a, bs] of succ) if (bs.length !== 1) throw new Error('boundary vertex degree: ' + a);
  for (const [b, as] of pred) if (as.length !== 1) throw new Error('boundary vertex degree: ' + b);
  const loops = [];
  const unseen = new Set(succ.keys());
  while (unseen.size) {
    const s = unseen.values().next().value;
    const loop = [s];
    unseen.delete(s);
    let cur = s;
    let prev = null;
    while (true) {
      const nxts = succ.get(cur).filter((n) => n !== prev);
      if (nxts.length !== 1) throw new Error('boundary loop break at ' + cur);
      const n = nxts[0];
      if (n === s) break;
      loop.push(n);
      unseen.delete(n);
      prev = cur;
      cur = n;
    }
    loops.push(loop);
  }
  return loops;
}

function avg(V, loop, d) {
  let s = 0;
  for (const i of loop) s += V[i][d];
  return s / loop.length;
}

function findLoop(loops, V, size, pred) {
  const hits = loops.filter((l) => l.length === size && pred(V, l));
  if (hits.length !== 1) throw new Error('expected exactly one ' + size + '-vertex loop, found ' + hits.length);
  return hits[0];
}

// Quad grid cap. The rectangle boundary is mapped onto the loop; the interior uses a
// radial rectangle-to-disk mapping. Boundary vertices are reused exactly.
function gridCap(V, F, loop, nx, ny, reverse = false) {
  const N = loop.length;
  if (2 * (nx + ny) !== N) throw new Error('grid cap size mismatch: ' + nx + 'x' + ny + ' for ' + N + ' boundary verts');
  const g = Array.from({ length: nx + 1 }, () => new Array(ny + 1).fill(null));
  const P = [];
  for (let i = 0; i <= nx; i++) P.push([i, 0]);
  for (let j = 1; j <= ny; j++) P.push([nx, j]);
  for (let i = nx - 1; i >= 0; i--) P.push([i, ny]);
  for (let j = ny - 1; j >= 1; j--) P.push([0, j]);
  if (P.length !== N) throw new Error('grid perimeter mismatch');
  for (let k = 0; k < N; k++) {
    const [i, j] = P[k];
    g[i][j] = reverse ? loop[N - 1 - k] : loop[k];
  }
  let y0 = 0;
  let cx = 0;
  let cz = 0;
  for (const t of loop) {
    y0 += V[t][1];
    cx += V[t][0];
    cz += V[t][2];
  }
  y0 /= N;
  cx /= N;
  cz /= N;
  let minX = Infinity;
  let maxX = -Infinity;
  let minZ = Infinity;
  let maxZ = -Infinity;
  for (const t of loop) {
    const x = V[t][0];
    const z = V[t][2];
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (z < minZ) minZ = z;
    if (z > maxZ) maxZ = z;
  }
  const rx = (maxX - minX) / 2;
  const rz = (maxZ - minZ) / 2;
  const newV = [];
  let nextIdx = V.length;
  for (let i = 0; i <= nx; i++) {
    for (let j = 0; j <= ny; j++) {
      if (g[i][j] !== null) continue;
      const u = (2 * i) / nx - 1;
      const v = (2 * j) / ny - 1;
      const r = Math.max(Math.abs(u), Math.abs(v));
      const th = Math.atan2(v, u);
      g[i][j] = nextIdx++;
      newV.push([cx + rx * r * Math.cos(th), y0, cz + rz * r * Math.sin(th)]);
    }
  }
  const V2 = V.concat(newV);
  const F2 = F.slice();
  for (let i = 0; i < nx; i++) {
    for (let j = 0; j < ny; j++) {
      F2.push([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]);
    }
  }
  return { V: V2, F: F2 };
}

// Loft a boundary loop along horizontal elliptical sections. The base loop is the
// first ring; optional base_reverse mirrors the traversal order (winding fix).
function loft(V0, F0, base, sections, capNx, capNy, opts = {}) {
  const V = V0.map((r) => r.slice());
  const F = F0.map((f) => f.slice());
  let baseLoop = base.slice();
  if (opts.base_reverse) baseLoop = baseLoop.slice().reverse();
  const N = baseLoop.length;
  let c0 = [0, 0, 0];
  for (const i of baseLoop) for (let d = 0; d < 3; d++) c0[d] += V[i][d];
  c0 = c0.map((x) => x / N);
  const ang = (i) => Math.atan2(V[baseLoop[i]][2] - c0[2], V[baseLoop[i]][0] - c0[0]);
  const p0 = ang(0);
  const delta = (ang(1) - p0 + Math.PI) % (2 * Math.PI) - Math.PI;
  const sign = delta >= 0 ? 1 : -1;
  const rings = [baseLoop];
  for (const s of sections) {
    const ring = [];
    for (let i = 0; i < N; i++) {
      const a = p0 + sign * (2 * Math.PI * i) / N;
      ring.push(V.length);
      V.push([s[0] + s[3] * Math.cos(a), s[1], s[2] + s[4] * Math.sin(a)]);
    }
    rings.push(ring);
  }
  for (let k = 0; k < rings.length - 1; k++) {
    const A = rings[k];
    const B = rings[k + 1];
    for (let i = 0; i < N; i++) {
      const j = (i + 1) % N;
      F.push([A[i], A[j], B[j], B[i]]);
    }
  }
  return gridCap(V, F, rings[rings.length - 1], capNx, capNy, !!opts.cap_reverse);
}

function triArea(a, b, c) {
  const ux = b[0] - a[0];
  const uy = b[1] - a[1];
  const uz = b[2] - a[2];
  const vx = c[0] - a[0];
  const vy = c[1] - a[1];
  const vz = c[2] - a[2];
  const cx = uy * vz - uz * vy;
  const cy = uz * vx - ux * vz;
  const cz = ux * vy - uy * vx;
  return Math.sqrt(cx * cx + cy * cy + cz * cz) / 2;
}

function signedTri(a, b, c) {
  return a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]);
}

function analyze(V, F) {
  const E = buildEdges(F);
  let boundaryEdges = 0;
  let badIncidence = 0;
  let badWinding = 0;
  for (const eds of E.values()) {
    if (eds.length === 1) boundaryEdges++;
    else if (eds.length === 2) {
      const [a, b] = eds[0];
      const [c, d] = eds[1];
      if (!(a === d && b === c)) badWinding++;
    } else badIncidence++;
  }
  const adj = new Map();
  for (const f of F) {
    for (let i = 0; i < 4; i++) {
      const a = f[i];
      const b = f[(i + 1) % 4];
      if (!adj.has(a)) adj.set(a, []);
      if (!adj.has(b)) adj.set(b, []);
      adj.get(a).push(b);
      adj.get(b).push(a);
    }
  }
  const seen = new Set();
  let components = 0;
  for (const s of adj.keys()) {
    if (seen.has(s)) continue;
    components++;
    const stack = [s];
    seen.add(s);
    while (stack.length) {
      const a = stack.pop();
      for (const b of adj.get(a)) if (!seen.has(b)) {
        seen.add(b);
        stack.push(b);
      }
    }
  }
  let minArea = Infinity;
  let signedVol = 0;
  for (const f of F) {
    if (f.length !== 4 || new Set(f).size !== 4) throw new Error('non-quad or duplicate vertex in face');
    const a = V[f[0]];
    const b = V[f[1]];
    const c = V[f[2]];
    const d = V[f[3]];
    if (![a, b, c, d].every((p) => p.every(Number.isFinite))) throw new Error('nonfinite vertex');
    minArea = Math.min(minArea, triArea(a, b, c), triArea(a, c, d));
    signedVol += signedTri(a, b, c) + signedTri(a, c, d);
  }
  return {
    vertices: V.length,
    quads: F.length,
    edges: E.size,
    boundaryEdges,
    badIncidence,
    badWinding,
    components,
    euler: V.length - E.size + F.length,
    minTriangleArea: minArea,
    signedVolume: signedVol / 6,
  };
}

function assertValid(st) {
  const problems = [];
  if (st.boundaryEdges !== 0) problems.push('boundary edges: ' + st.boundaryEdges);
  if (st.badIncidence !== 0) problems.push('non-manifold edges: ' + st.badIncidence);
  if (st.badWinding !== 0) problems.push('winding mismatches: ' + st.badWinding);
  if (st.components !== 1) problems.push('components: ' + st.components);
  if (st.euler !== 2) problems.push('euler: ' + st.euler);
  if (!(st.minTriangleArea > 0)) problems.push('degenerate face area: ' + st.minTriangleArea);
  if (!(st.signedVolume > 0)) problems.push('signed volume not outward: ' + st.signedVolume);
  if (problems.length) throw new Error('R07.4 validation failed: ' + problems.join('; '));
}

function writeOBJ(V, F) {
  const lines = [HEADER];
  for (const v of V) lines.push('v ' + v.map((x) => x.toFixed(7)).join(' '));
  for (const f of F) lines.push('f ' + f.map((i) => i + 1).join(' '));
  return lines.join('\n') + '\n';
}

function sha256(text) {
  return crypto.createHash('sha256').update(text, 'utf8').digest('hex');
}

function build(basePath, outputPath, auditPath) {
  const baseText = fs.readFileSync(basePath, 'utf8');
  const base = parseOBJ(baseText);
  const E0 = buildEdges(base.F);
  const loops0 = boundaryLoops(E0);
  if (base.V.length !== 1220 || base.F.length !== 1136) throw new Error('unexpected base counts: ' + base.V.length + '/' + base.F.length);

  const pelvis = findLoop(loops0, base.V, 48, (V, l) => avg(V, l, 1) < 1.0);
  const neck = findLoop(loops0, base.V, 48, (V, l) => avg(V, l, 1) > 1.5);
  const wristR = findLoop(loops0, base.V, 20, (V, l) => avg(V, l, 0) > 0.3 && Math.abs(avg(V, l, 1) - 1.0) < 0.05);
  const wristL = findLoop(loops0, base.V, 20, (V, l) => avg(V, l, 0) < -0.3 && Math.abs(avg(V, l, 1) - 1.0) < 0.05);
  const ankleR = findLoop(loops0, base.V, 20, (V, l) => avg(V, l, 1) < 0.3 && avg(V, l, 0) > 0);
  const ankleL = findLoop(loops0, base.V, 20, (V, l) => avg(V, l, 1) < 0.3 && avg(V, l, 0) < 0);

  let V = base.V;
  let F = base.F;

  let cap = gridCap(V, F, pelvis, 12, 12, true);
  // The pelvis loop of this base mesh is traversed opposite to the outgoing faces,
  // so the cap needs the reverse flag. The head/neck and hand/foot loops use their
  // base_reverse flags below (see AUDITS/R074_EXTREMITIES.json).
  V = cap.V;
  F = cap.F;

  let head = loft(V, F, neck, headSections, 6, 18, { base_reverse: true, cap_reverse: false });
  V = head.V;
  F = head.F;

  let handR = loft(V, F, wristR, handSections, 5, 5, { base_reverse: true, cap_reverse: false });
  V = handR.V;
  F = handR.F;
  const handSectionsL = handSections.map((s) => [-s[0], s[1], s[2], s[3], s[4]]);
  let handL = loft(V, F, wristL, handSectionsL, 5, 5, { base_reverse: true, cap_reverse: false });
  V = handL.V;
  F = handL.F;

  let footR = loft(V, F, ankleR, footSections, 5, 5, { base_reverse: true, cap_reverse: false });
  V = footR.V;
  F = footR.F;
  const footSectionsL = footSections.map((s) => [-s[0], s[1], s[2], s[3], s[4]]);
  let footL = loft(V, F, ankleL, footSectionsL, 5, 5, { base_reverse: true, cap_reverse: false });
  V = footL.V;
  F = footL.F;

  const st = analyze(V, F);
  assertValid(st);

  const obj = writeOBJ(V, F);
  fs.writeFileSync(outputPath, obj, 'utf8');
  const audit = {
    stage: 'R07.4',
    base: {
      file: 'MODELS/R07/body_limbs_r073.obj',
      sha256: sha256(baseText),
      vertices: base.V.length,
      quads: base.F.length,
    },
    output: {
      file: 'MODELS/R07/body_limbs_r074.obj',
      sha256: sha256(obj),
      bytes: Buffer.byteLength(obj, 'utf8'),
      lines: obj.split('\n').length - 1,
      vertices: st.vertices,
      quads: st.quads,
      edges: st.edges,
    },
    closures: {
      pelvis: { type: 'grid_cap', grid: [12, 12], boundaryLoop: 48, reverse: true },
      head: { type: 'loft_plus_grid_cap', sections: headSections.length, grid: [6, 18], baseLoop: 48, baseReverse: true, capReverse: false, sectionsData: headSections },
      hand_R: { type: 'loft_plus_grid_cap', sections: handSections.length, grid: [5, 5], baseLoop: 20, baseReverse: true, capReverse: false, sectionsData: handSections },
      hand_L: { type: 'loft_plus_grid_cap', sections: handSectionsL.length, grid: [5, 5], baseLoop: 20, baseReverse: true, capReverse: false, sectionsData: handSectionsL },
      foot_R: { type: 'loft_plus_grid_cap', sections: footSections.length, grid: [5, 5], baseLoop: 20, baseReverse: true, capReverse: false, sectionsData: footSections },
      foot_L: { type: 'loft_plus_grid_cap', sections: footSectionsL.length, grid: [5, 5], baseLoop: 20, baseReverse: true, capReverse: false, sectionsData: footSectionsL },
    },
    checks: {
      boundaryEdges: st.boundaryEdges,
      nonManifoldEdges: st.badIncidence,
      windingMismatches: st.badWinding,
      connectedComponents: st.components,
      euler: st.euler,
      allQuads: true,
      minTriangleArea: st.minTriangleArea,
      signedVolume: st.signedVolume,
      deterministic: true,
    },
    status: 'structural prototype; visual fit, intersection, UV, skinning and rig pending',
    limitations: 'parametric extremities and caps; no anatomical retopology, UV, weight painting, skinning, rig, GLB or visual acceptance',
  };
  fs.writeFileSync(auditPath, JSON.stringify(audit, null, 2) + '\n', 'utf8');
  return { outputSha256: audit.output.sha256, audit };
}

module.exports = { build, analyze, parseOBJ, headSections, handSections, footSections };

if (require.main === module) {
  const [basePath, outputPath, auditPath] = process.argv.slice(2);
  if (!basePath || !outputPath || !auditPath) {
    throw Error('Usage: node limbs_r074.cjs body_limbs_r073.obj body_limbs_r074.obj R074_EXTREMITIES.json');
  }
  const r = build(basePath, outputPath, auditPath);
  console.log(JSON.stringify({ ok: true, outputSha256: r.outputSha256, vertices: r.audit.output.vertices, quads: r.audit.output.quads, euler: r.audit.checks.euler, boundaryEdges: r.audit.checks.boundaryEdges, components: r.audit.checks.connectedComponents }, null, 2));
}
