'use strict';
// Offline source-scope tests. No Electron module or Windows device required.
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const read = (name) => fs.readFileSync(path.join(root, name), 'utf8');

test('renderer is isolated from Node and main uses sandbox', () => {
  const main = read('main.cjs');
  assert.match(main, /contextIsolation:\s*true/);
  assert.match(main, /sandbox:\s*true/);
  assert.match(main, /nodeIntegration:\s*false/);
  assert.match(main, /webSecurity:\s*true/);
  assert.match(main, /setWindowOpenHandler/);
  assert.match(main, /will-navigate/);
  // R14 may start ONLY the fixed bundled original runtime, with user consent.
  assert.match(main, /process\.resourcesPath/);
  assert.match(main, /shell:false/);
  assert.match(main, /dialog\.showMessageBox/);
  assert.doesNotMatch(main, /execFile\s*\(/);
});

test('preload exposes only disconnected read-only feature flags', () => {
  const preload = read('preload.cjs');
  assert.match(preload, /DISCONNECTED_PREVIEW/);
  for (const value of ['engineConnected', 'canBroadcast', 'canMonitor', 'canChangeSettings']) {
    assert.match(preload, new RegExp(value + ':\\s*false'));
  }
  assert.match(preload, /ipcRenderer\.invoke\('stream:status'\)/);
  assert.match(preload, /stream:command/);
  assert.doesNotMatch(preload, /execFile|spawn/);
});

test('all broadcast-affecting controls are disabled', () => {
  const html = read('index.html');
  assert.match(html, /GO LIVE[^<]*<\/button>/);
  assert.match(html, /SKIP[^<]*<\/button>/);
  assert.match(html, /<button disabled id="requestGoLive">GO LIVE/);
  assert.match(html, /<button disabled id="requestSkip">SKIP/);
  assert.match(html, /Keine Telemetrie/);
  assert.match(html, /Content-Security-Policy/);
  assert.doesNotMatch(html, /https?:\/\//);
});

test('renderer changes presentation only', () => {
  const renderer = read('renderer.js');
  assert.match(renderer, /dataset\.view/);
  assert.doesNotMatch(renderer, /fetch\s*\(|ipcRenderer|child_process/);
});

test('the UI package does not claim to package the 3DX audio runtime', () => {
  const pkg = JSON.parse(read('package.json'));
  assert.equal(pkg.private, true);
  assert.equal(pkg.main, 'main.cjs');
  assert.equal(typeof pkg.scripts.start, 'string');
  assert.equal(typeof pkg.scripts.check, 'string');
  assert.equal(typeof pkg.scripts.test, 'string');
  // A preview-only package is allowed, but it must NEVER claim audio integration.
  assert.equal(pkg.build.productName, '666StreamTranscoder UI PREVIEW');
  assert.equal(pkg.build.directories.output, 'dist-preview');
  assert.ok(pkg.build.files.includes('status-contract.cjs'));
  for (const forbidden of ['radiostreamer/**/*','../radiostreamer/**/*','ffmpeg.exe','RadioStreamer.py']) {
    assert.ok(!pkg.build.files.includes(forbidden), 'Unexpected audio asset: ' + forbidden);
  }
  assert.match(pkg.scripts['build:windows-preview'], /electron-builder/);
});


test('local status rejects malformed, stale and injected payloads', () => {
  const {validateStatus} = require('../status-contract.cjs');
  const now = 1000000;
  const components = Object.fromEntries(['source','monitor','encoder','server','relay','error'].map(k => [k,'off']));
  const good = {schema:'666.streamtranscoder.desktop-status.v1',timestamp_ms:now,
    pid:123,control_enabled:false,status:'off',on_air:false,monitor_active:false,input_dbfs:null,
    output_dbfs:-15,components};
  assert.ok(validateStatus(good,now));
  assert.equal(validateStatus({...good,timestamp_ms:now-6000},now),null);
  assert.equal(validateStatus({...good,input_dbfs:Infinity},now),null);
  assert.equal(validateStatus({...good,components:{...components,source:'<script>'}},now),null);
  assert.equal(validateStatus({...good,on_air:true},now),null);
  assert.equal(validateStatus({...good,providerPassword:'secret'},now).providerPassword,undefined);
});


test('R14 command HMAC is scoped to a verified same-user session', () => {
  const {makeCommand} = require('../command-gate.cjs');
  const now=100000;
  const status={pid:123,on_air:false,control_enabled:true};
  const token={pid:123,token:'a'.repeat(64)};
  const request=makeCommand('go_live',status,token,now);
  assert.equal(request.action,'go_live');
  assert.equal(request.pid,123);
  assert.match(request.signature,/^[0-9a-f]{64}$/);
  assert.throws(()=>makeCommand('delete',status,token,now));
  assert.throws(()=>makeCommand('go_live',{...status,control_enabled:false},token,now));
  assert.throws(()=>makeCommand('go_live',status,{...token,pid:124},now));
});
