'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const {makeCommand}=require('../command-gate.cjs');
const token={pid:123,token:'a'.repeat(64)};
const status={pid:123,control_enabled:true,on_air:false,monitor_available:true};
test('monitor does not require on air and is signed',()=>{
 for(const action of ['monitor_play','monitor_stop','monitor_mute','monitor_unmute','monitor_gain_0','monitor_gain_100']){
  const request=makeCommand(action,status,token,100000);
  const body=[request.schema,request.pid,request.timestamp_ms,request.nonce,action].join('|');
  assert.equal(request.signature,crypto.createHmac('sha256',Buffer.from(token.token,'hex')).update(body,'ascii').digest('hex'));
 }
});
test('monitor commands reject unavailable sessions and invalid gain',()=>{
 for(const action of ['monitor_gain_-1','monitor_gain_101','monitor_gain_01','monitor_gain_1.5'])assert.throws(()=>makeCommand(action,status,token));
 assert.throws(()=>makeCommand('monitor_play',{...status,monitor_available:false},token));
 assert.throws(()=>makeCommand('monitor_play',{...status,control_enabled:false},token));
 assert.throws(()=>makeCommand('off_air',status,token));
});
