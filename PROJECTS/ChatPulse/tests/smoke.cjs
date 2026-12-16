'use strict';
const {_electron: electron} = require('playwright');
const path = require('node:path');
const fs = require('node:fs/promises');
const assert = require('node:assert/strict');

(async () => {
  const root = path.resolve(__dirname, '..');
  const evidence = path.join(root, 'evidence');
  await fs.mkdir(evidence, {recursive: true});
  const fixture = path.join(evidence, 'WhatsApp-Test.zip');
  const zip = new (require('yazl').ZipFile)();
  zip.addBuffer(Buffer.from('12.12.26, 10:00 - Anna: Musik\nhttps://youtu.be/abcdefghijk\nhttps://youtube.com/watch?v=abcdefghijk&t=2\nhttps://youtube.com/playlist?list=PLdemo\nhttps://youtube.com/live/12345678901'), '_chat.txt');
  zip.addBuffer(Buffer.from('[12.12.26, 11:00:00] Ben: https://music.youtube.com/watch?v=abcdefghijk'), 'chat-ios.txt');
  zip.end();
  await new Promise((resolve, reject) => zip.outputStream.pipe(require('node:fs').createWriteStream(fixture)).on('finish', resolve).on('error', reject));
  const app = await electron.launch({args: [root], env: {...process.env, CHATPULSE_TEST_DATA: path.join(evidence, 'test-profile')}});
  try {
    const page = await app.firstWindow();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.waitForSelector('#importButton');
    assert.equal(await page.title(), 'CHATPULSE');
    assert.match(await page.locator('h1').innerText(), /CHATPULSE/);
    assert.equal(await page.evaluate(() => typeof window.chatpulse), 'object');
    assert.equal(await page.evaluate(() => typeof window.neon), 'undefined');
    const security = await app.evaluate(({BrowserWindow}) => {
      const p = BrowserWindow.getAllWindows()[0].webContents.getLastWebPreferences();
      return {sandbox: p.sandbox, contextIsolation: p.contextIsolation, nodeIntegration: p.nodeIntegration};
    });
    assert.deepEqual(security, {sandbox: true, contextIsolation: true, nodeIntegration: false});
    const rows = await page.evaluate(p => window.chatpulse.importPaths([p]), fixture);
    assert.equal(rows.length, 3);
    await page.waitForSelector('.track');
    assert.equal(await page.locator('.track').count(), 3);
    await page.fill('#filter', 'PLdemo');
    assert.equal(await page.locator('.track').count(), 1);
    await page.fill('#filter', '');
    await page.selectOption('#sort', 'count');
    assert.match(await page.locator('.track').first().innerText(), /3×/);
    await page.locator('#selectAll').uncheck();
    assert.match(await page.locator('#selectionCount').innerText(), /^0 /);
    await page.locator('#selectAll').check();
    const markdown = path.join(evidence, 'export.md');
    await app.evaluate(({dialog}, dest) => {dialog.showSaveDialog = async () => ({canceled: false, filePath: dest});}, markdown);
    await page.click('#exportButton');
    await page.waitForTimeout(300);
    assert.match(await fs.readFile(markdown, 'utf8'), /^https:\/\/youtu.be\/abcdefghijk/m);
    await page.click('#reportButton');
    await page.waitForTimeout(200);
    assert.match(await fs.readFile(markdown, 'utf8'), /_chat.txt:2/);
    assert.match(await fs.readFile(markdown, 'utf8'), /^# CHATPULSE/m);
    await page.selectOption('#quality', '192');
    await page.click('#saveSettings');
    await page.waitForTimeout(200);
    const settings = await page.evaluate(() => window.chatpulse.settings());
    assert.equal(settings.quality, '192');
    assert.equal(path.basename(settings.target), 'CHATPULSE');
    const listing = await page.evaluate(p => window.chatpulse.explore(p), root);
    assert.ok(listing.entries.some(x => x.name === 'src' && x.directory));
    await page.fill('#explorerPath', root);
    await page.locator('#explorerPath').press('Enter');
    await page.waitForTimeout(200);
    assert.ok(await page.locator('#files .file').count() > 0);
    const diagnostics = await page.evaluate(() => window.chatpulse.diagnostics());
    assert.equal(diagnostics.filter(x => x.ok).length, 5, JSON.stringify(diagnostics));
    await page.evaluate(() => window.chatpulse.clear());
    await page.evaluate(() => {
      const input = document.createElement('input');
      input.type = 'file'; input.id = 'smokeFile'; input.hidden = true;
      document.body.append(input);
    });
    await page.locator('#smokeFile').setInputFiles(fixture);
    await page.evaluate(() => {
      const data = new DataTransfer();
      data.items.add(document.getElementById('smokeFile').files[0]);
      document.body.dispatchEvent(new DragEvent('drop', {dataTransfer: data, bubbles: true, cancelable: true}));
    });
    await page.waitForFunction(() => document.querySelectorAll('.track').length === 3);
    assert.equal(await page.locator('#statSources').innerText(), '5');
    assert.deepEqual(errors, []);
    const result = {product: 'CHATPULSE', security, imported: rows.length,
      occurrences: rows.reduce((n, row) => n + row.sources.length, 0),
      removedDuplicates: rows.reduce((n, row) => n + row.sources.length, 0) - rows.length,
      diagnostics, rendererErrors: errors, filterSortSelectionExplorerExport: true, dragDrop: true};
    await fs.writeFile(path.join(evidence, 'smoke-result.json'), JSON.stringify(result, null, 2));
    await page.screenshot({path: path.join(evidence, 'CHATPULSE.png'), fullPage: true});
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await app.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
