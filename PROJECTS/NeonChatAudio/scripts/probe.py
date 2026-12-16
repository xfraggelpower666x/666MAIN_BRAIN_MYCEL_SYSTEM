import importlib.util,sys
ok=bool(importlib.util.find_spec('yt_dlp') and importlib.util.find_spec('yt_dlp_ejs'))
print('yt-dlp Python module + EJS: '+('OK' if ok else 'MISSING'))
if ok:
 import importlib.metadata
 print('yt-dlp: '+importlib.metadata.version('yt-dlp'))
if len(sys.argv)>1 and sys.argv[1]=='--check':sys.exit(0 if ok else 1)
