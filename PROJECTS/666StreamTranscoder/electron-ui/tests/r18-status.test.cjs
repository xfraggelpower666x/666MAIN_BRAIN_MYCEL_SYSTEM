'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {validateStatus}=require(process.env.R18_STATUS || '../status-contract.cjs');
const {makeCommand}=require(process.env.R18_GATE || '../command-gate.cjs');
const now=1700000000000;
const token={pid:123,token:'a'.repeat(64)};
function snapshot(extra={}) {
  return {schema:'666.streamtranscoder.desktop-status.v1',timestamp_ms:now,pid:123,status:'connecting',on_air:false,control_enabled:true,monitor_active:true,monitor_available:true,monitor_muted:false,monitor_gain:50,local_play_available:false,local_playback:false,broadcast_requested:true,input_dbfs:null,output_dbfs:null,components:Object.fromEntries(['source','monitor','encoder','server','relay','error'].map(k=>[k,'active'])),...extra};
}
test('connecting cancellation accepted',()=>{const s=validateStatus(snapshot(),now);assert.ok(s);assert.equal(makeCommand('off_air',s,token,now).action,'off_air');assert.throws(()=>makeCommand('go_live',s,token,now));});
test('local playback permits skip and explicit go live',()=>{const s=validateStatus(snapshot({status:'off',local_playback:true,broadcast_requested:false}),now);assert.ok(s);assert.equal(makeCommand('skip',s,token,now).action,'skip');assert.equal(makeCommand('go_live',s,token,now).action,'go_live');assert.throws(()=>makeCommand('off_air',s,token,now));});
test('live requires request',()=>assert.equal(validateStatus(snapshot({status:'live',on_air:true,broadcast_requested:false}),now),null));
test('local playback excludes broadcast request',()=>assert.equal(validateStatus(snapshot({local_playback:true}),now),null));
test('stale status rejected',()=>assert.equal(validateStatus(snapshot({timestamp_ms:now-5001}),now),null));
test('future status rejected',()=>assert.equal(validateStatus(snapshot({timestamp_ms:now+1001}),now),null));
test('invalid gain rejected',()=>assert.equal(validateStatus(snapshot({monitor_gain:101}),now),null));
test('unknown component rejected',()=>assert.equal(validateStatus(snapshot({components:{...snapshot().components,source:'invalid'}}),now),null));
test('provider data stripped',()=>{const s=validateStatus(snapshot({password:'dummy',host:'test.invalid'}),now);assert.ok(s);assert.equal('password' in s,false);assert.equal('host' in s,false);});
test('session mismatch rejected',()=>assert.throws(()=>makeCommand('off_air',validateStatus(snapshot(),now),{...token,pid:124},now)));
test('old schema compatibility',()=>{const raw=snapshot({status:'live',on_air:true});delete raw.broadcast_requested;assert.equal(validateStatus(raw,now).broadcast_requested,true);});
test('disabled command rejected',()=>assert.throws(()=>makeCommand('off_air',validateStatus(snapshot({control_enabled:false}),now),token,now)));
