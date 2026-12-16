import unittest,sys,tempfile,zipfile,pathlib,os,json
TEMP_ROOT=pathlib.Path(__file__).resolve().parents[1]/'.test-temp'
TEMP_ROOT.mkdir(exist_ok=True)
tempfile.tempdir=str(TEMP_ROOT)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'backend'))
import backend
class CoreTests(unittest.TestCase):
 def test_import_dedup_encodings_evidence_playlist_and_limits(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'chat.zip'
   with zipfile.ZipFile(p,'w') as z:
    z.writestr('_chat.txt','12.12.26, 12:00 - Anna: Titel\nhttps://youtu.be/abcdefghijk?t=3\nhttps://youtube.com/playlist?list=PLdemo')
    z.writestr('ios.txt','[12.12.26, 13:00:00] Ben: https://music.youtube.com/watch?v=abcdefghijk\nhttps://youtube.com.evil.test/watch?v=12345678901')
    z.writestr('media.jpg','https://youtu.be/12345678901')
   rows=backend.parse_texts(backend.read_import(str(p)))
   self.assertEqual(len(rows),2);self.assertEqual(len(rows[0]['sources']),2);self.assertEqual(rows[0]['sources'][0]['line'],2);self.assertFalse(rows[1]['downloadable']);self.assertIn('_chat.txt:2',backend.markdown(rows));self.assertEqual(backend.decode('Grüße'.encode('cp1252')),'Grüße');self.assertEqual(backend.decode('Hallo'.encode('utf-16')),'Hallo')
   with self.assertRaises(ValueError):backend.read_import(str(p),max_total=2)
 def test_nested_zip_framework_markdown_json_and_traversal(self):
  import io
  with tempfile.TemporaryDirectory() as d:
   inner=io.BytesIO()
   with zipfile.ZipFile(inner,'w') as z:z.writestr('messages.json','{"body":"https://youtube.com/shorts/abcdefghijk"}')
   p=pathlib.Path(d)/'backup.zip'
   with zipfile.ZipFile(p,'w') as z:z.writestr('nested.zip',inner.getvalue())
   rows=backend.parse_texts(backend.read_import(str(p)));self.assertEqual(rows[0]['sources'][0]['file'],'backup.zip!/nested.zip!/messages.json')
   md=pathlib.Path(d)/'framework.md';md.write_text('# URLS TO MARKDOWN FRAMEWORK EXPORT\n\n## `chat.zip!/_chat.txt`\n\n```text\nhttps://youtu.be/abcdefghijk\n```\n[Musik](https://youtube.com/watch?v=12345678901)\n',encoding='utf-8')
   rows=backend.parse_texts(backend.read_import(str(md)));self.assertEqual(len(rows),2);self.assertEqual(rows[0]['sources'][0]['line'],6)
   with zipfile.ZipFile(p,'w') as z:z.writestr('../evil.txt','https://youtu.be/abcdefghijk')
   with self.assertRaisesRegex(ValueError,'Unsicher'):backend.read_import(str(p))
 def test_queue_real_process_conversion_retry_and_cancel(self):
  import time
  commands=[]
  def command(row,settings):
   commands.append(row['id'])
   return [sys.executable,'-u','-c','import time;print("CHATPULSE:50.0%|1MiB/s|00:03",flush=True);print("[ExtractAudio] Destination: a.mp3",flush=True);time.sleep(3)']
  q=backend.Queue(command=command)
  row=backend.parse_texts([{'name':'x','text':'https://youtu.be/abcdefghijk'}])[0]
  q.start([row],{'target':tempfile.gettempdir(),'quality':'192'})
  for _ in range(100):
   if q.items[0]['phase']=='Konvertierung':break
   time.sleep(.02)
  self.assertEqual(q.items[0]['phase'],'Konvertierung');self.assertIsNone(q.items[0]['percent']);q.stop();self.assertEqual(q.summary()['cancelled'],1);self.assertEqual(q.summary()['done'],0)
  q.command=lambda r,s:[sys.executable,'-c','pass'];q.retry();q.thread.join(5);self.assertEqual(q.summary()['done'],1)
  args=backend.download_command(row,{'target':tempfile.gettempdir(),'quality':'192'});self.assertIn('--no-playlist',args);self.assertIn('192K',args);self.assertIn('--ignore-config',args)
 def test_service_settings_export_explorer_and_atomic_import(self):
  with tempfile.TemporaryDirectory() as d:
   s=backend.Service(pathlib.Path(d),lambda x:None);p=pathlib.Path(d)/'chat.md';p.write_text('https://youtu.be/abcdefghijk',encoding='utf-8')
   rows=s.call('import',{'paths':[str(p)]});self.assertEqual(len(rows),1)
   self.assertEqual(s.call('settings',{'quality':'192'})['quality'],'192');self.assertEqual(backend.Service(pathlib.Path(d),lambda x:None).call('settings',{})['quality'],'192')
   dest=pathlib.Path(d)/'export.md';s.call('export',{'path':str(dest),'keys':[rows[0]['key']]});self.assertIn('abcdefghijk',dest.read_text(encoding='utf-8'));self.assertTrue(s.call('explore',{'path':d})['entries']);s.settings['target']=str(pathlib.Path(d)/'not-created'/'audio');self.assertTrue(pathlib.Path(s.call('explore',{})['path']).is_dir())
   with self.assertRaises((ValueError,FileNotFoundError)):s.call('import',{'paths':[str(p),str(pathlib.Path(d)/'missing.zip')]})
   self.assertEqual(len(s.rows),1)
 def test_pure_markdown_preserves_first_original_and_redacts_secrets(self):
  rows=backend.parse_texts([{'name':'x','text':'https://youtu.be/abcdefghijk?t=3&token=secret\nhttps://youtube.com/watch?v=abcdefghijk'}]);self.assertEqual(backend.markdown_urls(rows),'https://youtu.be/abcdefghijk?t=3&token=%5BREDACTED%5D\n');self.assertNotIn('secret',backend.markdown(rows));self.assertEqual(sum(len(x['sources']) for x in rows),2)
 def test_url_variants_and_markdown_inline_code_reject_lookalikes(self):
  text='\n'.join(['`https://youtu.be/abcdefghijk`','[x](https://www.youtube-nocookie.com/embed/abcdefghijk)','https://youtube.com/live/abcdefghijk','https://m.youtube.com/watch?v=abcdefghijk','https://youtube.com/watch?v=bad','https://youtube.com.evil/watch?v=abcdefghijk','https://youtube.com@evil.test/watch?v=abcdefghijk','https://evil@youtube.com/watch?v=abcdefghijk'])
  rows=backend.parse_texts([{'name':'x.md','text':text}]);self.assertEqual(len(rows),1);self.assertEqual(len(rows[0]['sources']),4);self.assertEqual(backend.decode(b'\xfe\xff\x00A'),'A')
 def test_archive_depth_ratio_and_warning_status(self):
  import io
  with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as d:
   data=b''
   for depth in range(6):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:z.writestr('inner.zip' if depth else 'chat.txt',data or b'https://youtu.be/abcdefghijk')
    data=b.getvalue()
   p=pathlib.Path(d)/'deep.zip';p.write_bytes(data)
   with self.assertRaisesRegex(ValueError,'Rekursions'):backend.read_import(str(p))
   with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('bomb.txt','x'*100000)
   with self.assertRaisesRegex(ValueError,'Limit'):backend.read_import(str(p))
   md=pathlib.Path(d)/'links.md';md.write_text('https://youtube.com/watch?v=bad\nhttps://example.com\nhttps://youtu.be/abcdefghijk',encoding='utf-8');events=[];s=backend.Service(pathlib.Path(d)/'profile',events.append);s.call('import',{'paths':[str(md)]});status=next(x['data'] for x in events if x['event']=='importStatus');self.assertEqual(status['status'],'PARTIAL');self.assertEqual(status['warningCount'],1);self.assertEqual(status['ignoredOtherUrls'],1)
 def test_stop_kills_descendants_and_failure_accounting(self):
  import time
  with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as d:
   marker=pathlib.Path(d)/'child-survived.txt';childcode='import time,pathlib;time.sleep(2);pathlib.Path('+repr(str(marker))+').write_text("bad")';parentcode='import subprocess,sys,time;subprocess.Popen([sys.executable,"-c",'+repr(childcode)+']);print("[ExtractAudio] test",flush=True);time.sleep(20)'
   row=backend.parse_texts([{'name':'x','text':'https://youtu.be/abcdefghijk'}])[0];q=backend.Queue(command=lambda r,s:[sys.executable,'-u','-c',parentcode]);q.start([row],{'quality':'192','target':d})
   for _ in range(100):
    if q.items[0]['phase']=='Konvertierung':break
    time.sleep(.02)
   self.assertEqual(q.items[0]['phase'],'Konvertierung');q.stop();time.sleep(2.2);self.assertFalse(marker.exists());self.assertEqual(q.summary()['cancelled'],1)
   q.command=lambda r,s:[sys.executable,'-c','raise SystemExit(1)' if r['id']=='abcdefghijk' else 'pass'];row2={**row,'key':'video:12345678901','id':'12345678901'};q.start([row,row2],{'quality':'192','target':d});q.thread.join(10);self.assertEqual(q.summary()['failed'],1);self.assertEqual(q.summary()['done'],1);self.assertEqual(q.summary()['terminal'],2)
   q.command=lambda r,s:[sys.executable,'-c','pass'];q.retry();q.thread.join(10);self.assertEqual(q.summary()['done'],2);self.assertEqual(q.summary()['failed'],0)
 def test_playlist_only_variants_never_become_fake_video(self):
  rows=backend.parse_texts([{'name':'links.md','text':'https://youtube.com/playlist?list=PLdemo\nhttps://youtube.com/watch?list=PLdemo\nhttps://www.youtube-nocookie.com/embed/videoseries?list=PLdemo'}]);self.assertEqual(len(rows),1);self.assertEqual(rows[0]['kind'],'playlist');self.assertEqual(len(rows[0]['sources']),3);self.assertFalse(rows[0]['downloadable'])
 def test_invalid_disk_settings_and_unknown_keys(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'settings.json'
   for value in (None,[],{'quality':'bad'},{'target':'relative'},{'target':42}):
    p.write_text(json.dumps(value),encoding='utf-8')
    service=backend.Service(d,lambda x:None)
    self.assertEqual(service.settings['quality'],'192')
    self.assertTrue(pathlib.Path(service.settings['target']).is_absolute())
   p.write_text(json.dumps({'quality':'256','target':d,'extra':'ignored'}),encoding='utf-8-sig')
   service=backend.Service(d,lambda x:None)
   self.assertEqual(service.settings,{'quality':'256','target':d})
   with self.assertRaises(ValueError):service.call('settings',{'quality':'99'})
   self.assertEqual(service.settings['quality'],'256')
 def test_failed_settings_write_does_not_change_live_state(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as d:
   service=backend.Service(d,lambda x:None)
   with patch('rpc.atomic_text',side_effect=OSError('synthetic')):
    with self.assertRaises(OSError):service.call('settings',{'quality':'320'})
   self.assertEqual(service.settings['quality'],'192')
 def test_export_source_guard_including_hardlink(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'source.md';p.write_text('https://youtu.be/abcdefghijk',encoding='utf-8')
   s=backend.Service(d,lambda x:None);rows=s.call('import',{'paths':[str(p)]})
   alias=pathlib.Path(d)/'alias.md';os.link(p,alias)
   for dest in (p,alias):
    with self.assertRaises(ValueError):s.call('export',{'path':str(dest),'keys':[rows[0]['key']]})
   self.assertEqual(p.read_text(encoding='utf-8'),'https://youtu.be/abcdefghijk')
   other=pathlib.Path(d)/'export.md';other.write_text('old',encoding='utf-8')
   s.call('export',{'path':str(other),'keys':[rows[0]['key']]})
   self.assertEqual(other.read_text(encoding='utf-8'),'https://youtu.be/abcdefghijk\n')
 def test_export_redacts_unknown_names_values_fragments_and_path(self):
  raw='https://youtu.be/abcdefghijk/private-path?t=3&si=private-value&private-key=other&token=secret#private-fragment'
  rows=backend.parse_texts([{'name':'x','text':raw}])
  for result in (backend.markdown_urls(rows),backend.markdown(rows)):
   for secret in ('private-path','private-value','private-key','other','secret','private-fragment'):self.assertNotIn(secret,result)
   self.assertIn('abcdefghijk?t=3',result)
  self.assertEqual(rows[0]['sources'][0]['url'],raw)
 def test_session_limit_rejected_before_second_import_changes_state(self):
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'source.md';p.write_text('https://youtu.be/abcdefghijk',encoding='utf-8')
   s=backend.Service(d,lambda x:None)
   with patch('rpc.SESSION_LIMIT',40):
    s.call('import',{'paths':[str(p)]})
    before=list(s.files)
    with self.assertRaises(ValueError):s.call('import',{'paths':[str(p)]})
    self.assertEqual(s.files,before)
 def test_warning_limit_preserves_total_count(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'source.md';p.write_text('https://youtube.com/watch?v=bad\n'*150,encoding='utf-8')
   events=[];s=backend.Service(d,events.append);s.call('import',{'paths':[str(p)]})
   status=next(x['data'] for x in events if x['event']=='importStatus')
   self.assertEqual(status['warningCount'],150);self.assertEqual(len(status['warnings']),100)
if __name__=='__main__':unittest.main()
