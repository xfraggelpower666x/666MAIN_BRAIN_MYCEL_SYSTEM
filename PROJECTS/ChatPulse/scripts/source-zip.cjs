'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const crypto = require('node:crypto');
const yazl = require('yazl');

// Explicit file allowlist: never sweep local chats, fixtures or build tools.
const sourceFiles = [
  '.gitattributes', '.gitignore', '.github/workflows/ci.yml',
  'Bootstrap.bat', 'Bootstrap.ps1', 'Build.bat', 'Check.bat',
  'Start.bat', 'Tools.ps1', 'README.md', 'LICENSE',
  'CONTRIBUTING.md', 'SECURITY.md', 'electron-builder.config.cjs',
  'package.json', 'package-lock.json', 'requirements.txt',
  'src/index.html', 'src/main.cjs', 'src/preload.cjs',
  'src/renderer.js', 'src/runtime.cjs', 'src/style.css',
  'backend/backend.py', 'backend/rpc.py',
  'scripts/expand.ps1', 'scripts/probe.py', 'scripts/source-zip.cjs',
  'scripts/stage-runtime.cjs', 'scripts/test.cjs',
  'tests/portable-smoke.cjs', 'tests/runtime.test.cjs', 'tests/smoke.cjs',
  'tests/test_backend.py', 'tests/verify_audio.py',
  'tests/verify_delivery.py', 'tests/verify_pipeline.py'
].sort();
const sha256 = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

async function main() {
  const root = path.resolve(__dirname, '..');
  const version = JSON.parse(await fs.readFile(path.join(root, 'package.json'), 'utf8')).version;
  if (!/^\d+\.\d+\.\d+$/.test(version)) throw Error('Invalid release version');
  const out = path.join(root, 'release');
  await fs.mkdir(out, {recursive: true});
  const zip = new yazl.ZipFile();
  const hashes = {};
  const options = {mtime: new Date('2026-01-01T00:00:00Z'), mode: 0o100644};
  for (const rel of sourceFiles) {
    const source = path.join(root, rel);
    if (!(await fs.lstat(source)).isFile()) throw Error('Not a regular source file: ' + rel);
    const bytes = await fs.readFile(source);
    hashes[rel] = sha256(bytes);
    zip.addBuffer(bytes, 'ChatPulse/' + rel, options);
  }
  zip.addBuffer(Buffer.from(JSON.stringify(hashes, null, 2) + '\n'), 'ChatPulse/SHA256SUMS.json', options);
  const name = `CHATPULSE-Source-${version}.zip`;
  const dest = path.join(out, name);
  const complete = new Promise((resolve, reject) => {
    const stream = require('node:fs').createWriteStream(dest);
    stream.on('finish', resolve).on('error', reject);
    zip.outputStream.on('error', reject).pipe(stream);
  });
  zip.end();
  await complete;
  const bytes = await fs.readFile(dest);
  const hash = sha256(bytes);
  await fs.writeFile(dest + '.sha256', hash + '  ' + name + '\n');
  console.log(JSON.stringify({artifact: dest, bytes: bytes.length, sha256: hash, files: sourceFiles.length}, null, 2));
}
main().catch(error => {console.error(error); process.exitCode = 1;});
