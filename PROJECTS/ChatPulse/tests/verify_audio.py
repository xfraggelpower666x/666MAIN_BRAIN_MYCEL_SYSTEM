"""Offline dependency integration: synthesize own tone; encode MP3; probe it."""
import sys,pathlib,tempfile,subprocess,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'backend'))
from backend import tool
root=pathlib.Path(__file__).resolve().parents[1]
output=root/'evidence'/'synthetic-tone.mp3';output.parent.mkdir(exist_ok=True)
subprocess.run([tool('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','lavfi','-i','sine=frequency=440:duration=1','-c:a','libmp3lame','-b:a','192k',str(output)],check=True)
r=subprocess.run([tool('ffprobe'),'-v','error','-show_entries','stream=codec_name,bit_rate:format=duration','-of','json',str(output)],capture_output=True,text=True,check=True)
data=json.loads(r.stdout);assert data['streams'][0]['codec_name']=='mp3';assert float(data['format']['duration'])>=1;print(json.dumps({'file':str(output),'probe':data},indent=2))
