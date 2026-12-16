'use strict';
// Layout navigation only; no sound, broadcast or settings actions.
for (const button of document.querySelectorAll('[data-view]')) {
  button.addEventListener('click', () => {
    for (const b of document.querySelectorAll('[data-view]')) {
      b.classList.toggle('active', b === button);
    }
    for (const view of document.querySelectorAll('.view')) {
      view.classList.toggle('current', view.id === button.dataset.view);
    }
  });
}


// Read-only status projection from the original Python GUI. No action channel.
const statusAPI = window.streamUi;
const stateBadge = document.querySelector('.pill');
const broadcastTitle = document.querySelector('.hero h2');
const broadcastInfo = document.querySelector('.hero p');
const inputValue = document.querySelector('.metrics .panel:nth-child(2) b');
const outputValue = document.querySelector('.metrics .panel:nth-child(3) b');
const inputMeter = document.querySelector('.metrics .panel:nth-child(2) .meter i');
const outputMeter = document.querySelector('.metrics .panel:nth-child(3) .meter i');
const componentLabels = document.querySelectorAll('.status-grid span b');
const inputNames = ['source','monitor','encoder','server','relay','error'];
const dbText = (x) => typeof x === 'number' ? x.toFixed(1) + ' dBFS' : '— dBFS';
const goLiveButton=document.getElementById('requestGoLive');
const offAirButton=document.getElementById('requestOffAir');
const skipButton=document.getElementById('requestSkip');
const monitorGain=document.getElementById('monitorGain');
const monitorGainValue=document.getElementById('monitorGainValue');
const monitorStatus=document.getElementById('monitorStatus');
let gainDirty=false;
let statusSequence=0;
let lastSnapshot=null;
let commandPending=false;
let commandNotice='';
function setControlState(snapshot) {
  lastSnapshot=snapshot;
  const enabled=!!(snapshot && snapshot.control_enabled && !commandPending);
  const requested=enabled && (snapshot.broadcast_requested || snapshot.on_air);
  if(goLiveButton)goLiveButton.disabled=!enabled || requested;
  if(offAirButton)offAirButton.disabled=!requested;
  if(skipButton)skipButton.disabled=!enabled || !(snapshot.on_air || snapshot.local_playback);
  const available=!!(snapshot && snapshot.control_enabled && snapshot.monitor_available===true);
  const monitorStopping=!!(snapshot && snapshot.monitor_stopping);
  const monitorStopInflight=!!(snapshot && snapshot.monitor_stop_inflight);
  for(const id of ['monitorPlay','monitorStop','monitorMute','monitorUnmute','monitorApply','monitorGain']) {
    const control=document.getElementById(id);
    if(control)control.disabled=!available || commandPending || monitorStopInflight ||
      (monitorStopping && id!=='monitorStop');
  }
  const play=document.getElementById('monitorPlay');
  if(play)play.disabled=commandPending || monitorStopping || monitorStopInflight ||
    !(available || (enabled && snapshot.local_play_available===true));
  if(monitorStatus)monitorStatus.textContent=monitorStopInflight?'STOPPING':
    monitorStopping?'CLEANUP PENDING':
    available?(snapshot.monitor_active?(snapshot.monitor_muted?'MUTED':'ACTIVE'):'STOPPED'):'UNAVAILABLE';
  if(!available)gainDirty=false;
  if(monitorGain && !gainDirty && available)monitorGain.value=String(snapshot.monitor_gain);
  if(monitorGainValue && !gainDirty)monitorGainValue.textContent=available?String(snapshot.monitor_gain)+'%':'—';
}
function showOffline() {
  setControlState(null);
  if (stateBadge) stateBadge.textContent = '● NICHT VERBUNDEN';
  if (broadcastTitle) broadcastTitle.textContent = 'OFF AIR';
  if (broadcastInfo) broadcastInfo.textContent = 'Keine aktuelle Engine-Telemetrie';
  if (inputValue) inputValue.textContent = '— dBFS';
  if (outputValue) outputValue.textContent = '— dBFS';
  if (inputMeter) inputMeter.style.width = '0%';
  if (outputMeter) outputMeter.style.width = '0%';
  componentLabels.forEach(n => { n.textContent = 'UNBEKANNT'; });
}
async function refreshReadOnlyStatus() {
  const sequence=++statusSequence;
  try {
    const snapshot = statusAPI && typeof statusAPI.getStatus === 'function'
      ? await statusAPI.getStatus() : null;
    if (sequence!==statusSequence) return;
    if (!snapshot) return showOffline();
    setControlState(snapshot);
    if (stateBadge) stateBadge.textContent = '● ENGINE STATUS · ' + snapshot.status.toUpperCase();
    if (broadcastTitle) broadcastTitle.textContent = snapshot.on_air ? 'ON AIR' : snapshot.broadcast_requested ? 'BROADCAST PENDING · OFF AIR' : snapshot.local_playback ? 'OFF AIR · LOCAL PLAYBACK' : 'OFF AIR';
    if (broadcastInfo) broadcastInfo.textContent = snapshot.on_air
      ? 'Status vom laufenden 3DX/Resin-3-Prozess' : 'Python-GUI verbunden, derzeit nicht live';
    if (inputValue) inputValue.textContent = dbText(snapshot.input_dbfs);
    if (outputValue) outputValue.textContent = dbText(snapshot.output_dbfs);
    const width = x => typeof x === 'number' ? Math.max(0,Math.min(100,((x+60)/60)*100)) + '%' : '0%';
    if (inputMeter) inputMeter.style.width = width(snapshot.input_dbfs);
    if (outputMeter) outputMeter.style.width = width(snapshot.output_dbfs);
    componentLabels.forEach((n,i) => { n.textContent = snapshot.components[inputNames[i]].toUpperCase(); });
    if(commandNotice && broadcastInfo)broadcastInfo.textContent=commandNotice;
  } catch (_) { if(sequence===statusSequence)showOffline(); }
}
showOffline();
refreshReadOnlyStatus();
setInterval(refreshReadOnlyStatus, 1500);


// Actions only submit a signed request. The original Tk GUI executes or rejects it.
for (const [id,action] of [['requestGoLive','go_live'],['requestOffAir','off_air'],['requestSkip','skip']]) {
  const button=document.getElementById(id);
  if(button)button.addEventListener('click',async()=>{
    if(commandPending || button.disabled)return;
    commandPending=true;
    commandNotice='';
    setControlState(lastSnapshot);
    try {
      if(!statusAPI || typeof statusAPI.requestCommand!=='function')throw new Error('Host unavailable');
      await statusAPI.requestCommand(action);
    } catch (error) {
      commandNotice='Steueranforderung nicht angenommen: '+String(error.message||error);
    } finally {
      await refreshReadOnlyStatus();
      commandPending=false;
      setControlState(lastSnapshot);
    }
  });
}
const startEngine=document.getElementById('launchEngine');
if(startEngine)startEngine.addEventListener('click',async()=>{
  try{
    if(!statusAPI || typeof statusAPI.launchEngine!=='function')throw new Error('Host unavailable');
    await statusAPI.launchEngine();
  }catch(error){
    if(broadcastInfo)broadcastInfo.textContent='Engine nicht gestartet: '+String(error.message||error);
  }
});

// Monitor requests use the same authenticated channel; no broadcast commands here.
if(monitorGain)monitorGain.addEventListener('input',()=>{gainDirty=true;if(monitorGainValue)monitorGainValue.textContent=monitorGain.value+'% (Entwurf)';});
for(const [id,action] of [['monitorPlay','monitor_play'],['monitorStop','monitor_stop'],['monitorMute','monitor_mute'],['monitorUnmute','monitor_unmute'],['monitorApply',null]]) {
  const button=document.getElementById(id);
  if(button)button.addEventListener('click',async()=>{
    if(commandPending || button.disabled)return;
    commandPending=true;
    commandNotice='';
    setControlState(lastSnapshot);
    try { await statusAPI.requestCommand(action || ('monitor_gain_'+monitorGain.value)); gainDirty=false; }
    catch(error) {commandNotice='Monitor-Anforderung abgelehnt: '+String(error.message||error);}
    finally {
      await refreshReadOnlyStatus();
      commandPending=false;
      setControlState(lastSnapshot);
    }
  });
}
