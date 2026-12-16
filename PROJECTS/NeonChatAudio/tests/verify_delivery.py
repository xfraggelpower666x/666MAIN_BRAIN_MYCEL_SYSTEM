"""Read-back verification of source and Windows payloads; never installs NSIS."""
import pathlib,zipfile,hashlib,json,subprocess
root=pathlib.Path(__file__).resolve().parents[1]
source=root/'release'/'NEON-CHAT-AUDIO-Source.zip'
with zipfile.ZipFile(source) as z:
 assert z.testzip() is None
 manifest=json.loads(z.read('NeonChatAudio/SHA256SUMS.json'))
 for name,expected in manifest.items():assert hashlib.sha256(z.read('NeonChatAudio/'+name)).hexdigest()==expected,name
 assert len(z.namelist())==len(manifest)+1
 assert not any(any(part in {'node_modules','.venv','.tools','evidence','dist','__pycache__'} for part in pathlib.PurePosixPath(n).parts) for n in z.namelist())
 assert not any(n.lower().endswith(('.exe','.dll','.mp3','.m4a','.pyc')) for n in z.namelist())
 print('Source verified:',len(manifest),'files; no dependencies, chats or binary tools')
seven=root/'node_modules'/'7zip-bin'/'win'/'x64'/'7za.exe'
required=['resources\\backend\\backend.py','resources\\backend\\rpc.py','resources\\runtime\\python\\python.exe','resources\\runtime\\python\\python313._pth','resources\\runtime\\python\\Lib\\site-packages\\yt_dlp\\__main__.py','resources\\runtime\\tools\\ffmpeg.exe','resources\\runtime\\tools\\ffprobe.exe','resources\\runtime\\tools\\node.exe']
artifacts=[]
for artifact in [source,root/'dist'/'NEON-CHAT-AUDIO-Portable-1.0.0-x64.exe',root/'dist'/'NEON-CHAT-AUDIO-Setup-1.0.0-x64.exe']:
 digest=hashlib.sha256()
 with artifact.open('rb') as f:
  signature=f.read(2);f.seek(0)
  for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
 if artifact.suffix=='.exe':
  assert signature==b'MZ'
  listing=subprocess.run([str(seven),'l','-slt',str(artifact)],capture_output=True,text=True,encoding='utf-8',errors='replace',check=True).stdout
  for entry in required:assert 'Path = '+entry in listing,(artifact.name,entry)
  for name in ('backend.py','rpc.py'):
   embedded=subprocess.run([str(seven),'e','-so',str(artifact),'resources\\backend\\'+name],capture_output=True,check=True).stdout
   assert embedded==(root/'backend'/name).read_bytes(),(artifact.name,'stale backend',name)
  assert 'Path = resources\\runtime\\python\\Lib\\site-packages\\bin\\yt-dlp.exe' not in listing
  result=subprocess.run([str(seven),'t',str(artifact),'-bsp0'],capture_output=True,text=True,encoding='utf-8',errors='replace',check=True)
  assert 'Everything is Ok' in result.stdout
  print(artifact.name,'PE + embedded runtime payload + archive integrity verified (no installation)')
 artifacts.append({'path':str(artifact),'bytes':artifact.stat().st_size,'sha256':digest.hexdigest()})
report={'artifacts':artifacts,'sourceFiles':len(manifest),'payloadVerified':required,'installerExecuted':False}
(root/'release'/'ARTIFACTS.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
