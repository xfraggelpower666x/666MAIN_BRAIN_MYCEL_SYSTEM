'use strict';
// Deterministic regeneration and mesh audit for R07.2 -> R07.3 -> R07.4.
// Run: node SOURCE/R07/test_r074.cjs
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { build, analyze, parseOBJ } = require('./limbs_r074.cjs');

const ROOT = path.resolve(__dirname, '..', '..');
const MODELS = path.join(ROOT, 'MODELS');
const AUDITS = path.join(ROOT, 'AUDITS');
const SOURCE = __dirname;
const sha256 = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
const run = (args) => execFileSync(process.execPath, args, { cwd: ROOT, encoding: 'utf8' });
const read = (p) => fs.readFileSync(p);
const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'kairon-r074-'));

function checkBase() {
  const r072 = path.join(tmpRoot, 'r072.obj');
  const r073 = path.join(tmpRoot, 'r073.obj');
  run([path.join(SOURCE, 'sockets_r072.cjs'), r072]);
  run([path.join(SOURCE, 'limbs_r073.cjs'), path.join(MODELS, 'R07', 'torso_sockets_r072.obj'), path.join(AUDITS, 'R072_SOCKETS.json'), r073]);
  const committed072 = read(path.join(MODELS, 'R07', 'torso_sockets_r072.obj'));
  const committed073 = read(path.join(MODELS, 'R07', 'body_limbs_r073.obj'));
  const generated072 = read(r072);
  const generated073 = read(r073);
  assert.equal(sha256(generated072), sha256(committed072), 'R07.2 regeneration mismatch');
  assert.equal(sha256(generated073), sha256(committed073), 'R07.3 regeneration mismatch');
  assert.equal(generated072.includes('\r\n'), false, 'R07.2 is not LF');
  assert.equal(generated073.includes('\r\n'), false, 'R07.3 is not LF');
  return {
    r072: {
      committedSha256: sha256(committed072),
      regeneratedSha256: sha256(generated072),
      bytes: generated072.length,
      lineEndings: 'LF',
    },
    r073: {
      committedSha256: sha256(committed073),
      regeneratedSha256: sha256(generated073),
      bytes: generated073.length,
      lineEndings: 'LF',
    },
  };
}

function checkR074() {
  const base = path.join(MODELS, 'R07', 'body_limbs_r073.obj');
  const committed = path.join(MODELS, 'R07', 'body_limbs_r074.obj');
  const out1 = path.join(tmpRoot, 'r074a.obj');
  const out2 = path.join(tmpRoot, 'r074b.obj');
  const audit1 = path.join(tmpRoot, 'r074a.json');
  const audit2 = path.join(tmpRoot, 'r074b.json');
  const r1 = build(base, out1, audit1);
  const r2 = build(base, out2, audit2);
  assert.equal(r1.outputSha256, r2.outputSha256, 'R07.4 is not deterministic');
  const fresh = read(out1);
  assert.equal(sha256(fresh), sha256(read(committed)), 'R07.4 committed output mismatch');
  const mesh = parseOBJ(fresh.toString('utf8'));
  const st = analyze(mesh.V, mesh.F);
  assert.equal(st.vertices, 2306);
  assert.equal(st.quads, 2304);
  assert.equal(st.edges, 4608);
  assert.equal(st.boundaryEdges, 0);
  assert.equal(st.badIncidence, 0);
  assert.equal(st.badWinding, 0);
  assert.equal(st.components, 1);
  assert.equal(st.euler, 2);
  assert.ok(st.minTriangleArea > 0);
  assert.ok(st.signedVolume > 0);
  const audit = JSON.parse(read(audit1).toString('utf8'));
  assert.equal(audit.output.sha256, r1.outputSha256);
  assert.equal(audit.checks.boundaryEdges, 0);
  assert.equal(audit.checks.nonManifoldEdges, 0);
  assert.equal(audit.checks.windingMismatches, 0);
  assert.equal(audit.checks.connectedComponents, 1);
  assert.equal(audit.checks.euler, 2);
  assert.equal(audit.base.sha256, sha256(read(base)));
  return {
    baseSha256: sha256(read(base)),
    outputSha256: r1.outputSha256,
    vertices: st.vertices,
    quads: st.quads,
    edges: st.edges,
    boundaryEdges: st.boundaryEdges,
    nonManifoldEdges: st.badIncidence,
    windingMismatches: st.badWinding,
    components: st.components,
    euler: st.euler,
    minTriangleArea: st.minTriangleArea,
    signedVolume: st.signedVolume,
    deterministic: true,
  };
}

function writeAudit(base, r074) {
  const audit = {
    stage: 'R07.2/R07.3 reproducibility',
    lineEndings: 'LF',
    files: { r072: base.r072, r073: base.r073 },
    r074,
    checks: {
      r072RegenerationMatchesCommitted: base.r072.committedSha256 === base.r072.regeneratedSha256,
      r073RegenerationMatchesCommitted: base.r073.committedSha256 === base.r073.regeneratedSha256,
      r074Deterministic: r074.deterministic,
      r074CommittedMatchesFresh: true,
      boundaryEdges: r074.boundaryEdges,
      nonManifoldEdges: r074.nonManifoldEdges,
      windingMismatches: r074.windingMismatches,
      connectedComponents: r074.components,
      euler: r074.euler,
    },
    status: 'reproducible structural prototype; no production release',
    limitations: 'parametric prototypes; no anatomical retopology, UV, skinning, rig, GLB or visual acceptance',
  };
  fs.writeFileSync(path.join(AUDITS, 'R072_R073_REPRODUCIBILITY.json'), JSON.stringify(audit, null, 2) + '\n', 'utf8');
  return audit;
}

try {
  const base = checkBase();
  const r074 = checkR074();
  writeAudit(base, r074);
  console.log(JSON.stringify({ ok: true, base, r074, audit: 'AUDITS/R072_R073_REPRODUCIBILITY.json' }, null, 2));
} finally {
  fs.rmSync(tmpRoot, { recursive: true, force: true });
}
