"""Exercise the production yt-dlp -> FFmpeg queue offline, no YouTube traffic."""
import sys,pathlib,subprocess,http.server,threading,functools,json,shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'backend'))
from backend import Queue,tool
root=pathlib.Path(__file__).resolve().parents[1];work=root/'evidence'/'offline-pipeline';work.mkdir(parents=True,exist_ok=True)
shutil.rmtree(work/'output',ignore_errors=True)
source=work/'chatpulse-synthetic.m4a'
subprocess.run([tool('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','lavfi','-i','sine=frequency=660:duration=1','-c:a','aac',str(source)],check=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(work)))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
phases=[]
q=Queue(on_change=lambda s:phases.extend(x['phase'] for x in s['items']))
try:
 row={'key':'test:synthetic','id':'synthetic','title':'Own synthetic tone','url':f'http://127.0.0.1:{server.server_port}/{source.name}','downloadable':True,'sources':[]}
 q.start([row],{'quality':'192','target':str(work/'output')});q.thread.join(90)
 if q.active():q.stop();raise AssertionError('Pipeline timed out')
 assert q.summary()['done']==1,q.snapshot()
 files=list((work/'output').glob('*.mp3'));assert files
 probe=subprocess.run([tool('ffprobe'),'-v','error','-show_entries','stream=codec_name,bit_rate:format=duration','-of','json',str(files[0])],capture_output=True,text=True,check=True)
 data=json.loads(probe.stdout);assert data['streams'][0]['codec_name']=='mp3';assert 'Konvertierung' in phases
 result={'summary':q.summary(),'conversionObserved':True,'mp3':str(files[0]),'probe':data,'network':'loopback only; own generated tone; no YouTube requests'}
 (root/'evidence'/'pipeline-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
finally:server.shutdown();server.server_close();q.stop()
