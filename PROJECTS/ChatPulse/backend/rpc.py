
from backend import *
class Service:
 def __init__(self,data,event):
  self.data=pathlib.Path(data);self.data.mkdir(parents=True,exist_ok=True);self.rows=[];self.files=[];self.event=event;self.queue=Queue(on_change=lambda x:event({'event':'queue','data':x}));self.settings={'quality':'192','target':str(pathlib.Path(os.environ.get('CHATPULSE_DOWNLOADS',str(pathlib.Path.home()/'Downloads')))/'CHATPULSE')}
  try:self.settings.update(json.loads((self.data/'settings.json').read_text(encoding='utf-8')))
  except (OSError,ValueError):pass
 def selected(self,keys):
  if not isinstance(keys,list) or len(keys)>100000:raise ValueError('Ungueltige Auswahl')
  wanted=set(keys);return [r for r in self.rows if r['key'] in wanted]
 def call(self,method,p):
  if method=='settings':
   if p:
    quality=str(p.get('quality',self.settings['quality']));target=p.get('target',self.settings['target'])
    if quality not in ('64','96','128','192','256','320') or not isinstance(target,str) or not pathlib.Path(target).is_absolute():raise ValueError('Ungueltige Einstellungen')
    self.settings={'quality':quality,'target':str(pathlib.Path(target).resolve())};temp=self.data/'settings.tmp';temp.write_text(json.dumps(self.settings,ensure_ascii=False),encoding='utf-8');temp.replace(self.data/'settings.json')
   return self.settings
  if method=='import':
   paths=p.get('paths',[])
   if not isinstance(paths,list) or not 1<=len(paths)<=100:raise ValueError('1 bis 100 Dateien pro Import')
   additions=[]
   for name in paths:additions.extend(read_import(name))
   if sum(len(f['text'].encode('utf-8')) for f in self.files+additions)>64*1024*1024:raise ValueError('Sitzungs-Text-Limit 64 MiB')
   combined=self.files+additions;rows=parse_texts(combined)
   if len(rows)>100000:raise ValueError('Zu viele Links')
   self.files=combined;self.rows=rows;self.event({'event':'rows','data':rows})
   accepted={(s['file'],s['line'],s['url']) for r in rows for s in r['sources']};warnings=[];ignored=0
   for f in additions:
    for no,line in enumerate(f['text'].splitlines(),1):
     for m in re.finditer(r'https?://[^\s<>"\u200e\u200f]+',line,re.I):
      url=m.group().rstrip('),.;!?]}`')
      if (f['name'],no,url) not in accepted:
       if re.search(r'youtu(?:be|\.be)',url,re.I):warnings.append(f['name']+':'+str(no)+' — nicht unterstützter oder beschädigter YouTube-Link')
       else:ignored+=1
   if not additions:warnings.append('Keine lesbaren Textinhalte im Archiv. Binäre Medien und verschlüsselte crypt-Datenbanken werden nicht entschlüsselt.')
   self.event({'event':'importStatus','data':{'status':'PARTIAL' if warnings else 'COMPLETE','warnings':warnings[:100],'warningCount':len(warnings),'ignoredOtherUrls':ignored,'textFiles':len(additions)}});return rows
  if method=='clear':
   if self.queue.active():raise ValueError('Bitte zuerst Warteschlange stoppen')
   self.files=[];self.rows=[];self.event({'event':'rows','data':[]});return []
  if method=='export':
   dest=pathlib.Path(p['path']).resolve()
   if dest.suffix.lower() not in ('.md','.markdown'):raise ValueError('Markdown-Datei erwartet')
   if any(str(dest)==str(pathlib.Path(x).resolve()) for x in p.get('protected',[])):raise ValueError('Quelldatei darf nicht ueberschrieben werden')
   dest.write_text((markdown if p.get('detailed') else markdown_urls)(self.selected(p['keys'])),encoding='utf-8');return str(dest)
  if method=='explore':
   folder=pathlib.Path(p.get('path') or self.settings['target']).expanduser().resolve()
   if not p.get('path') and not folder.is_dir():folder=pathlib.Path.home()
   entries=[]
   for child in folder.iterdir():
    try:
     directory=child.is_dir()
     if directory or child.suffix.lower() in TEXT_EXTENSIONS|{'.zip'}:entries.append({'name':child.name,'path':str(child),'directory':directory,'size':None if directory else child.stat().st_size})
    except OSError:continue
   entries.sort(key=lambda x:(not x['directory'],x['name'].lower()))
   return {'path':str(folder),'parent':str(folder.parent),'entries':entries[:2000],'truncated':len(entries)>2000}
  if method=='diagnostics':
   results=[{'name':'Python','ok':True,'version':sys.version.split()[0],'path':sys.executable}]
   try:results.append({'name':'yt-dlp','ok':True,'version':importlib.metadata.version('yt-dlp'),'path':sys.executable+' -m yt_dlp'})
   except importlib.metadata.PackageNotFoundError:results.append({'name':'yt-dlp','ok':False,'version':'Bootstrap.bat ausfuehren'})
   for name,args in [('ffmpeg',['-version']),('ffprobe',['-version']),('node',['--version'])]:
    exe=tool(name)
    try:
     r=subprocess.run([exe]+args,capture_output=True,text=True,timeout=10,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0);results.append({'name':name,'ok':r.returncode==0,'version':r.stdout.splitlines()[0][:180],'path':exe})
    except Exception as e:results.append({'name':name,'ok':False,'version':str(e),'path':exe})
   return results
  if method=='start':
   if not all(x['ok'] for x in self.call('diagnostics',{})):raise ValueError('Werkzeuge fehlen. Bootstrap.bat starten.')
   self.queue.start(self.selected(p['keys']),self.settings);return self.queue.snapshot()
  if method=='stop':self.queue.stop();return self.queue.snapshot()
  if method=='retry':self.queue.retry();return self.queue.snapshot()
  if method=='queue':return self.queue.snapshot()
  if method=='shutdown':self.queue.stop();return True
  raise ValueError('Unbekannte Methode')
def rpc_main():
 sys.stdout.reconfigure(encoding='utf-8');sys.stdin.reconfigure(encoding='utf-8');output_lock=threading.Lock()
 def send(x):
  with output_lock:print(json.dumps(x,ensure_ascii=False),flush=True)
 service=Service(os.environ.get('CHATPULSE_DATA',str(ROOT/'.data')),send)
 try:
  for line in sys.stdin:
   request={}
   try:
    if len(line)>1024*1024:raise ValueError('RPC-Nachricht zu gross')
    request=json.loads(line);result=service.call(request['method'],request.get('params',{}));send({'id':request['id'],'result':result})
    if request['method']=='shutdown':break
   except Exception as e:send({'id':request.get('id'),'error':str(e)})
 finally:service.queue.stop()
if __name__=='__main__':rpc_main()