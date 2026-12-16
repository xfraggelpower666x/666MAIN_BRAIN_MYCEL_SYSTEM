'use strict';
// Same-user, opt-in and allowlisted command gate. No renderer-provided file path.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const SCHEMA = '666.streamtranscoder.desktop-command.v1';
const ACTIONS = new Set(['go_live', 'off_air', 'skip', 'monitor_play', 'monitor_stop', 'monitor_mute', 'monitor_unmute', ...Array.from({length:101}, (_,n)=>`monitor_gain_${n}`)]);
function makeCommand(action, status, token, now=Date.now()) {
  if (!ACTIONS.has(action) || !status || status.control_enabled !== true ||
      !Number.isSafeInteger(status.pid) || status.pid <= 0 ||
      !token || token.pid !== status.pid || typeof token.token !== 'string' ||
      !/^[0-9a-f]{64}$/.test(token.token)) throw new Error('Command session unavailable');
  const requested = status.broadcast_requested === true || status.on_air === true;
  if (action === 'go_live' && requested) throw new Error('Broadcast already requested');
  if (action === 'off_air' && !requested) throw new Error('No broadcast requested');
  if (action === 'skip' && !status.on_air && !status.local_playback) throw new Error('No active source');
  if (action.startsWith('monitor_') && status.monitor_available !== true && !(action==='monitor_play' && status.local_play_available===true)) throw new Error('Monitor unavailable');
  if (action.startsWith('monitor_') && (status.monitor_stop_inflight === true || (status.monitor_stopping === true && action !== 'monitor_stop'))) throw new Error('Monitor cleanup pending');
  const nonce = crypto.randomBytes(16).toString('hex');
  const body = [SCHEMA, status.pid, now, nonce, action].join('|');
  const signature = crypto.createHmac('sha256', Buffer.from(token.token, 'hex'))
    .update(body, 'ascii').digest('hex');
  return {schema:SCHEMA, pid:status.pid, timestamp_ms:now, nonce, action, signature};
}
function writeCommand(directory, command) {
  const target = path.join(directory, 'desktop-command-v1.json');
  if (fs.existsSync(target)) throw new Error('Previous command pending');
  const tmp = path.join(directory, '.desktop-command-' + command.nonce + '.tmp');
  try {
    fs.writeFileSync(tmp, JSON.stringify(command), {flag:'wx',mode:0o600});
    // Link creation is atomic and refuses to replace an unconsumed request.
    fs.linkSync(tmp, target);
  } finally {
    try {fs.unlinkSync(tmp);} catch (_) {}
  }
}
function loadToken(directory) {
  const target = path.join(directory, 'desktop-control-session-v1.json');
  const stat = fs.statSync(target);
  if (!stat.isFile() || stat.size > 256) throw new Error('Invalid control session');
  return JSON.parse(fs.readFileSync(target, 'utf8'));
}
module.exports={SCHEMA,ACTIONS,makeCommand,writeCommand,loadToken};
