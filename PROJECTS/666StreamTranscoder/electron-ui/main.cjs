'use strict';
// Electron presentation prototype ONLY. No audio/backend process is started.
const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const {spawn} = require('child_process');
const fs = require('fs');
const path = require('path');
const {validateStatus} = require('./status-contract.cjs');
const {ACTIONS,makeCommand,writeCommand,loadToken} = require('./command-gate.cjs');
let primaryWindow = null;
let managedEngine = null;
const statusDirectory = () => path.join(app.getPath('appData'), '3DXRadioStreamer');
function authorized(event) {
  return primaryWindow && event.sender === primaryWindow.webContents &&
    event.senderFrame === primaryWindow.webContents.mainFrame;
}
function readOnlyStatus(event) {
  if (!authorized(event)) {
    throw new Error('Unauthorisierter Statusabruf');
  }
  // Fixed path in the original 3DX APP_ID user settings directory. No renderer path input.
  const file = path.join(statusDirectory(), 'desktop-status-v1.json');
  try {
    const stat = fs.statSync(file);
    if (!stat.isFile() || stat.size > 4096) return null;
    return validateStatus(JSON.parse(fs.readFileSync(file, 'utf8')), Date.now());
  } catch (_) {
    return null; // fail closed: missing, malformed or outdated snapshot
  }
}
ipcMain.handle('stream:status', readOnlyStatus);
ipcMain.handle('stream:command', async (event, action) => {
  if (!authorized(event)) throw new Error('Unauthorisierter Steueraufruf');
  if (!ACTIONS.has(action)) throw new Error('Unknown command');
  const snapshot = readOnlyStatus(event);
  if (!snapshot || snapshot.control_enabled !== true) throw new Error('Control disabled');
  if (action.startsWith('monitor_')) {
    const token = loadToken(statusDirectory());
    writeCommand(statusDirectory(), makeCommand(action, snapshot, token));
    return {requested:true};
  }
  const response = await dialog.showMessageBox(primaryWindow, {
    type:'question', buttons:['Abbrechen','Ausführen'], defaultId:0, cancelId:0,
    message: 'Aktion an bestehender 3DX/Resin-3-GUI anfordern: ' + action,
    detail:'Die Original-GUI bleibt verantwortlich und kann GO LIVE / OFF AIR nochmals bestätigen.'
  });
  if (response.response !== 1) return {requested:false};
  const newest = readOnlyStatus(event);
  if (!newest || newest.control_enabled !== true || newest.pid !== snapshot.pid)
    throw new Error('Session changed');
  const token = loadToken(statusDirectory());
  writeCommand(statusDirectory(), makeCommand(action, newest, token));
  return {requested:true};
});
ipcMain.handle('stream:launch-engine', async event => {
  if (!authorized(event)) throw new Error('Unauthorisierter Start');
  if (!app.isPackaged || process.platform !== 'win32') {
    throw new Error('Bundled engine launch is available only in the Windows package');
  }
  if (managedEngine && managedEngine.exitCode === null) return {started:false,reason:'already-managed'};
  const executable = path.join(process.resourcesPath,'engine-runtime','3DX Radio Streamer.exe');
  if (!fs.existsSync(executable)) throw new Error('Bundled 3DX runtime missing');
  const decision = await dialog.showMessageBox(primaryWindow,{
    type:'question',buttons:['Abbrechen','3DX-Engine starten'],defaultId:0,cancelId:0,
    message:'Die Original-3DX-Radio-GUI zusätzlich öffnen?',
    detail:'Nur nach Zustimmung startet der Originalprozess. Lokale Electron-Befehle werden für diese Sitzung aktiviert. Keine automatische Sendung.'
  });
  if (decision.response !== 1) return {started:false};
  managedEngine = spawn(executable,[],{
    cwd:path.dirname(executable),shell:false,windowsHide:false,
    env:{...process.env,STREAMTRANSCODER_REMOTE_CONTROL:'1'},
    stdio:'ignore'
  });
  managedEngine.on('error', () => {managedEngine = null;});
  return {started:true};
});
function createWindow() {
  const win = new BrowserWindow({
    width: 1480, height: 940, minWidth: 980, minHeight: 680,
    backgroundColor: '#0b0d19', title: '666StreamTranscoder v3.0 · UI Preview',
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true, sandbox: true, nodeIntegration: false,
      webSecurity: true
    }
  });
  primaryWindow = win;
  win.removeMenu();
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', (event, target) => {
    if (target !== win.webContents.getURL()) event.preventDefault();
  });
  win.loadFile(path.join(__dirname, 'index.html'));
}
app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (!BrowserWindow.getAllWindows().length) createWindow();
  });
});
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
