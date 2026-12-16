'use strict';
// Same real packaged-app contract for portable and installed targets.
const {chromium}=require('playwright');
const cp=require('node:child_process');
const fs=require('node:fs/promises');
const path=require('node:path');
const net=require('node:net');
const assert=require('node:assert/strict');

(async()=>{
  const root=path.resolve(__dirname,'..');
  const mode=process.argv[3]||'portable';
  assert.ok(['portable','installed'].includes(mode),'Unknown smoke mode');
  const exe=path.resolve(process.argv[2]||path.join(root,'dist','CHATPULSE-Portable-1.0.0-x64.exe'));
  const listener=net.createServer();
  await new Promise((resolve,reject)=>listener.once('error',reject).listen(0,'127.0.0.1',resolve));
  const port=listener.address().port;
  await new Promise(resolve=>listener.close(resolve));
  const evidence=path.join(root,'evidence');
  await fs.mkdir(evidence,{recursive:true});
  const fixture=path.join(evidence,mode+'-links.md');
  await fs.writeFile(fixture,'# Synthetic only\nhttps://youtu.be/abcdefghijk\nhttps://youtube.com/watch?v=abcdefghijk&t=2\nhttps://youtube.com/playlist?list=PLdemo\n');
  await fs.mkdir(path.join(root,'.test-temp'),{recursive:true});
  const temp=await fs.mkdtemp(path.join(root,'.test-temp',mode+'-'));
  const profile=path.join(temp,'profile');
  const systemRoot=process.env.SystemRoot||'C:\\Windows';
  const env={...process.env,PATH:path.join(systemRoot,'System32')+';'+systemRoot,
    PYTHONHOME:'',PYTHONPATH:'',NODE_PATH:'',TEMP:temp,TMP:temp,CHATPULSE_TEST_DATA:profile};
  // Portable mode must be established by the actual wrapper, not by the test.
  delete env.PORTABLE_EXECUTABLE_DIR;
  delete env.PORTABLE_EXECUTABLE_FILE;
  const child=cp.spawn(exe,[`--remote-debugging-port=${port}`,'--remote-debugging-address=127.0.0.1'],{shell:false,windowsHide:false,env,stdio:['ignore','pipe','pipe']});
  let log='',spawnError;
  child.on('error',e=>{spawnError=e;});
  child.stdout.on('data',d=>log=(log+d).slice(-20000));
  child.stderr.on('data',d=>log=(log+d).slice(-20000));
  let browser,page;
  try{
    for(let i=0;i<240;i++){
      if(spawnError)throw spawnError;
      try{browser=await chromium.connectOverCDP(`http://127.0.0.1:${port}`,{timeout:1000});break;}
      catch{if(child.exitCode!==null)throw Error('Packaged app exited '+child.exitCode+' '+log);await new Promise(r=>setTimeout(r,500));}
    }
    assert.ok(browser,'Packaged CDP did not become ready: '+log);
    for(let i=0;i<120&&!page;i++){
      page=browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().startsWith('file:'));
      if(!page)await new Promise(r=>setTimeout(r,250));
    }
    assert.ok(page,'Application page missing');
    await page.waitForSelector('#importButton');
    const isolated=await page.evaluate(()=>({node:typeof require,api:typeof window.chatpulse}));
    assert.deepEqual(isolated,{node:'undefined',api:'object'});
    const rows=await page.evaluate(p=>window.chatpulse.importPaths([p]),fixture);
    assert.equal(rows.length,2);
    assert.equal(rows.reduce((n,x)=>n+x.sources.length,0),3);
    const diagnostics=await page.evaluate(()=>window.chatpulse.diagnostics());
    assert.equal(diagnostics.filter(x=>x.ok).length,5,JSON.stringify(diagnostics));
    for(const name of ['Python','ffmpeg','ffprobe','node']){
      assert.match(diagnostics.find(x=>x.name===name).path,/resources[\\/]runtime[\\/]/i);
    }
    const target=path.join(temp,'downloads');
    await page.evaluate(p=>window.chatpulse.settings({quality:'256',target:p}),target);
    const data=mode==='portable'?path.join(path.dirname(exe),'CHATPULSE-Data'):profile;
    const persisted=JSON.parse(await fs.readFile(path.join(data,'settings.json'),'utf8'));
    assert.equal(persisted.quality,'256');
    assert.equal(persisted.target.toLowerCase(),target.toLowerCase());
    const result={mode,sanitizedPath:true,isolated,unique:rows.length,occurrences:3,
      dataPlacement:mode==='portable'?'beside executable':'isolated user profile',
      diagnostics:diagnostics.map(({name,ok,version})=>({name,ok,version}))};
    await page.screenshot({path:path.join(evidence,'CHATPULSE-'+mode+'.png'),fullPage:true});
    await fs.writeFile(path.join(evidence,mode+'-smoke-result.json'),JSON.stringify(result,null,2));
    console.log(JSON.stringify(result,null,2));
    await page.evaluate(()=>window.close());
    await browser.close();browser=null;
    await new Promise(resolve=>{if(child.exitCode!==null)return resolve();child.once('exit',resolve);setTimeout(resolve,20000).unref();});
    assert.equal(child.exitCode,0,'Packaged process did not exit cleanly');
  }finally{
    if(browser)await browser.close();
    if(child.exitCode===null&&child.pid)cp.spawnSync(path.join(systemRoot,'System32','taskkill.exe'),['/pid',String(child.pid),'/t','/f'],{windowsHide:true});
  }
})().catch(e=>{console.error(e);process.exit(1)});
