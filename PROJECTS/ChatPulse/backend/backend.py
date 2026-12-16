"""CHATPULSE: local-only JSON-lines backend. No archive extraction."""
import sys,os,re,json,pathlib,zipfile,codecs,threading,subprocess,shutil,time,urllib.parse,importlib.metadata,signal,tempfile
MAX_ENTRY=8*1024*1024
HOSTS={'youtube.com','www.youtube.com','m.youtube.com','music.youtube.com','youtu.be','www.youtu.be','youtube-nocookie.com','www.youtube-nocookie.com'}
def decode(data):
 if data.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)):return data.decode('utf-16')
 try:return data.decode('utf-8-sig')
 except UnicodeDecodeError:return data.decode('cp1252',errors='replace')
TEXT_EXTENSIONS={'.txt','.md','.markdown','.json','.yaml','.yml','.xml','.html','.htm','.csv','.tsv','.log','.ini','.cfg','.conf','.toml','.sql','.properties','.js','.py','.ts','.css'}
def read_import(filename,max_total=32*1024*1024):
 import io
 p=pathlib.Path(filename).resolve(strict=True)
 if not p.is_file():raise ValueError('Keine regulaere Datei')
 if p.suffix.lower() not in TEXT_EXTENSIONS|{'.zip'}:raise ValueError('Text/ZIP erwartet. Verschluesselte crypt-Datenbanken benoetigen zuerst einen entschluesselten Export.')
 if p.stat().st_size>128*1024*1024:raise ValueError('Datei-Limit: maximal 128 MiB')
 if p.suffix.lower()!='.zip':
  if p.stat().st_size>min(MAX_ENTRY,max_total):raise ValueError('Text-Limit ueberschritten')
  return [{'name':p.name,'text':decode(p.read_bytes())}]
 out=[];budget={'bytes':0,'entries':0}
 def visit(source,label,depth):
  if depth>4:raise ValueError('ZIP-Rekursions-Limit (4) ueberschritten')
  with zipfile.ZipFile(source) as z:
   for e in z.infolist():
    budget['entries']+=1
    if budget['entries']>10000:raise ValueError('ZIP-Eintrags-Limit ueberschritten')
    if e.is_dir():continue
    suffix=pathlib.PurePosixPath(e.filename).suffix.lower()
    if suffix not in TEXT_EXTENSIONS|{'.zip'}:continue
    if e.filename.startswith(('/','\\')) or '..' in e.filename.replace('\\','/').split('/') or re.match(r'^[A-Za-z]:',e.filename):raise ValueError('Unsicherer ZIP-Pfad')
    if e.flag_bits&1:raise ValueError('Verschluesselte ZIP nicht unterstuetzt')
    if e.file_size>MAX_ENTRY or budget['bytes']+e.file_size>max_total or e.file_size>max(e.compress_size,1)*200:raise ValueError('ZIP-Dekompressions-Limit ueberschritten')
    with z.open(e) as stream:data=stream.read(min(MAX_ENTRY,max_total-budget['bytes'])+1)
    budget['bytes']+=len(data)
    if len(data)>MAX_ENTRY or budget['bytes']>max_total:raise ValueError('Text-Limit ueberschritten')
    logical=label+'!/'+e.filename
    if suffix=='.zip':visit(io.BytesIO(data),logical,depth+1)
    else:out.append({'name':logical,'text':decode(data)})
 visit(p,p.name,0)
 return out
def parse_texts(files):
 rows={}
 for f in files:
  context=''
  for line_no,line in enumerate(f['text'].splitlines(),1):
   if re.match(r'^\[?\d{1,4}[./-]\d{1,2}[./-]\d{1,4}',line):context=re.split(r'https?://',line)[0].strip()
   for match in re.finditer(r'https?://[^\s<>"\u200e\u200f]+',line,re.I):
    original=match.group().rstrip('),.;!?]}`')
    try:
     u=urllib.parse.urlsplit(original)
     if u.hostname not in HOSTS or u.username or u.password or u.port:continue
     q=urllib.parse.parse_qs(u.query);parts=u.path.split('/');vid=None;kind='video'
     if u.hostname in ('youtu.be','www.youtu.be') and len(parts)>1:vid=parts[1]
     elif u.path=='/watch':vid=q.get('v',[None])[0]
     elif len(parts)>2 and parts[1] in ('shorts','live','embed'):vid=parts[2]
     if u.path=='/embed/videoseries':vid=None
     if not re.fullmatch(r'[A-Za-z0-9_-]{11}',vid or ''):
      vid=q.get('list',[''])[0]
      playlist_path=u.path in ('/playlist','/embed/videoseries') or (u.path=='/watch' and not q.get('v'))
      if not playlist_path or not re.fullmatch(r'[A-Za-z0-9_-]{2,200}',vid):continue
      kind='playlist'
    except (ValueError,TypeError):continue
    key=kind+':'+vid
    if key not in rows:rows[key]={'key':key,'id':vid,'kind':kind,'downloadable':kind=='video','url':('https://www.youtube.com/watch?v=' if kind=='video' else 'https://www.youtube.com/playlist?list=')+vid,'title':('YouTube · ' if kind=='video' else 'Playlist · ')+vid,'sources':[]}
    rows[key]['sources'].append({'file':f['name'],'line':line_no,'url':original,'context':context})
 return list(rows.values())

ROOT=pathlib.Path(__file__).resolve().parents[1]
def tool(name):
 directory=os.environ.get('CHATPULSE_TOOL_DIR')
 if directory:
  candidate=pathlib.Path(directory)/(name+'.exe' if os.name=='nt' else name)
  return str(candidate) if candidate.is_file() else ''
 cfg=ROOT/'.tools'/'runtime.json'
 try:
  value=json.loads(cfg.read_text(encoding='utf-8-sig')).get(name)
  if value and pathlib.Path(value).exists():return value
 except (OSError,ValueError):pass
 return shutil.which(name) or ''
def download_command(row,settings):
 ff=tool('ffmpeg');node=tool('node')
 return [sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--no-overwrites','--windows-filenames','--no-mtime','--newline','--progress','--progress-template','download:CHATPULSE:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s','--socket-timeout','20','--retries','2','--extractor-retries','2','--ffmpeg-location',str(pathlib.Path(ff).parent) if ff else '', '--js-runtimes','node:'+node,'-x','--audio-format','mp3','--audio-quality',settings['quality']+'K','-P',settings['target'],'-o','%(title).160B [%(id)s].%(ext)s','--',row['url']]
def kill_tree(proc):
 if os.name=='nt':
  if proc.poll() is None:subprocess.run(['taskkill.exe','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=15)
 else:
  # Eigene Prozessgruppe umfasst auch FFmpeg und andere Kindprozesse.
  try:os.killpg(proc.pid,signal.SIGKILL)
  except ProcessLookupError:pass
class Queue:
 def __init__(self,command=None,on_change=None):self.command=command or download_command;self.on_change=on_change or (lambda x:None);self.items=[];self.thread=None;self.process=None;self.stopping=threading.Event();self.lock=threading.RLock()
 def summary(self):
  with self.lock:
   counts={s:sum(r['status']==s for r in self.items) for s in ('done','failed','cancelled','waiting','running')}
   return {'total':len(self.items),'done':counts['done'],'failed':counts['failed'],'cancelled':counts['cancelled'],'terminal':counts['done']+counts['failed']+counts['cancelled'],'active':counts['running'],'waiting':counts['waiting']}
 def snapshot(self):
  with self.lock:return {'items':[dict(r) for r in self.items],'summary':self.summary(),'stopping':self.stopping.is_set()}
 def update(self):self.on_change(self.snapshot())
 def active(self):return self.thread and self.thread.is_alive()
 def start(self,rows,settings):
  if self.active():raise ValueError('Warteschlange laeuft bereits')
  if settings.get('quality') not in ('64','96','128','192','256','320'):raise ValueError('Ungueltige Qualitaet')
  target=pathlib.Path(settings['target']).expanduser().resolve();target.mkdir(parents=True,exist_ok=True)
  self.settings={**settings,'target':str(target)};self.items=[{**r,'status':'waiting','phase':'Wartet','percent':None,'error':'','log':''} for r in rows if r['downloadable']];self.stopping.clear();self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
 def run(self):
  for item in self.items:
   if self.stopping.is_set():break
   if item['status']!='waiting':continue
   item.update(status='running',phase='Verbindung',percent=None);self.update()
   try:
    with self.lock:
     if self.stopping.is_set():break
     self.process=subprocess.Popen(self.command(item,self.settings),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',shell=False,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0,start_new_session=os.name!='nt')
    for line in self.process.stdout:
     item['log']=(item['log']+line)[-6000:]
     m=re.search(r'CHATPULSE:\s*([\d.]+)%\|([^|]*)\|(.*)',line)
     if m:item.update(phase='Download',percent=max(0,min(100,float(m[1]))),speed=m[2],eta=m[3])
     if re.search(r'\[(ExtractAudio|Merger|Fixup)',line):item.update(phase='Konvertierung',percent=None)
     if 'ERROR:' in line:item['error']=line.strip()[:1000]
     self.update()
    code=self.process.wait();self.process.stdout.close();item['status']='cancelled' if self.stopping.is_set() else 'done' if code==0 else 'failed'
   except Exception as e:item.update(status='cancelled' if self.stopping.is_set() else 'failed',error=str(e))
   finally:
    with self.lock:self.process=None
   item['phase']={'done':'Fertig','failed':'Fehler','cancelled':'Abgebrochen'}[item['status']];item['percent']=100 if item['status']=='done' else None;self.update()
  if self.stopping.is_set():
   for item in self.items:
    if item['status'] in ('waiting','running'):item.update(status='cancelled',phase='Abgebrochen',percent=None)
  self.update()
 def stop(self):
  self.stopping.set()
  with self.lock:
   if self.process:kill_tree(self.process)
  if self.thread and self.thread is not threading.current_thread():self.thread.join(20)
  if self.active():raise RuntimeError('Prozess beendet sich nicht. Bitte Diagnose pruefen.')
  self.update()
 def retry(self):
  if self.active():raise ValueError('Bitte zuerst stoppen')
  for r in self.items:
   if r['status'] in ('failed','cancelled'):r.update(status='waiting',phase='Wartet',percent=None,error='')
  self.stopping.clear();self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
# Service methods are in rpc.py, imported lazily for tests.
def __getattr__(name):
 if name=='Service':
  from rpc import Service
  return Service
 raise AttributeError(name)
def redact(url):
 # Nur bekannte, formal gültige Wiedergabeparameter sind exportierbar.
 u=urllib.parse.urlsplit(url);pairs=urllib.parse.parse_qsl(u.query,keep_blank_values=True)
 patterns={'v':r'[A-Za-z0-9_-]{11}','list':r'[A-Za-z0-9_-]{2,200}','t':r'(?:\d{1,8}|(?:\d{1,5}[hms]){1,3})','start':r'\d{1,8}','end':r'\d{1,8}','index':r'\d{1,6}'}
 safe=[(k,v if k in patterns and re.fullmatch(patterns[k],v) else '[REDACTED]') for k,v in pairs]
 # Fragmente können Zugangsdaten enthalten; unbekannte Namen und zusätzliche
 # Pfadsegmente werden ebenfalls nicht in die Exportdatei übernommen.
 if u.hostname in ('youtu.be','www.youtu.be'):
  path='/'+u.path.split('/')[1]
 elif u.path in ('/watch','/playlist','/embed/videoseries'):path=u.path
 else:path='/'.join(u.path.split('/')[:3])
 safe=[(k if k in patterns or re.fullmatch(r'token|password|session|oauth|api[_-]?key|secret|auth',k,re.I) else 'redacted',v) for k,v in safe]
 return urllib.parse.urlunsplit((u.scheme,u.hostname or '',path,urllib.parse.urlencode(safe),''))
def markdown_urls(rows):return ''.join(redact(r['sources'][0]['url'])+'\n' for r in rows)
def escape(s):return re.sub(r'([\[\]<>`*_|])',r'\\\1',str(s)).replace('\n',' ').replace('\r',' ')
def markdown(rows):
 return '# CHATPULSE\n\n'+'\n\n'.join('## '+escape(r['title'])+(' · Playlist (kein automatischer Download)' if r['kind']=='playlist' else '')+'\n\n'+r['url']+'\n\n'+'\n'.join('- Quelle: '+escape(s['file'])+':'+str(s['line'])+' — '+escape(s['context'])+'\n  Original: '+redact(s['url']) for s in r['sources']) for r in rows)+'\n'
