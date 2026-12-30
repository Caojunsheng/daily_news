import datetime as dt,json,re,shutil,subprocess as sp,os,hashlib
from pathlib import Path
today=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
cut=str(today-dt.timedelta(days=6))
out=Path('dist')
shutil.rmtree(out,ignore_errors=True)
out.mkdir()
for f in ('index.html','sw.js','icon.svg','app.webmanifest'):
 shutil.copy(f,out)
def run(*args):
 return sp.check_output(args,text=True,timeout=90)
def gh(*args):return run('gh',*args)
online=bool(os.getenv('GH_TOKEN'))
tags=set()
if online:
 tags=set(gh('api','repos/{owner}/{repo}/releases','--paginate','--jq','.[].tag_name').splitlines())
 for tag in tags:
  if re.fullmatch(r'voice-\d{4}-\d\d-\d\d',tag) and tag[6:]<cut:
   gh('release','delete',tag,'--cleanup-tag','-y')
def voice(day,items):
 tag='voice-'+day
 name=day+'.mp3'
 key=hashlib.sha256(json.dumps(items).encode()).hexdigest()
 meta=out/(day+'.json')
 if tag in tags:
  gh('release','download',tag,'-D','dist','-p',name,'-p',meta.name)
  old=json.loads(meta.read_text())
  if old['key']==key:return old['times']
 times=[]; total=0; parts=[]
 for i,x in enumerate(items):
  times.append(total)
  p=f'clip{i}.mp3'
  run('edge-tts','--voice','zh-CN-XiaoxiaoNeural','--rate=-8%','--text',x['title']+'。'+x['body'],'--write-media',p)
  total+=float(run('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p))
  parts.append(p)
 run('ffmpeg','-loglevel','error','-y','-i','concat:'+'|'.join(parts),'-c','copy',out/name)
 meta.write_text(json.dumps(dict(key=key,times=times)))
 if tag in tags:gh('release','upload',tag,str(out/name),str(meta),'--clobber')
 else:gh('release','create',tag,str(out/name),str(meta),'--notes','普通话合成语音，滚动保留七天','--latest=false')
 return times
days=[]
for f in sorted(Path('news').glob('*/*/*.md'),reverse=True):
 day=f.stem
 dt.date.fromisoformat(day)
 items=[]
 for line in f.read_text().splitlines():
  s=line.strip()
  if s.startswith('## '):group=s[3:]
  elif s.startswith('### '):
   x=dict(title=s[4:],group=group,body='',links=[])
   items.append(x)
  elif s and not s.startswith('#') and items:
   links=re.findall(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',s)
   if links:x['links']+=links
   else:x['body']+=s+'\n'
 assert items and all(x['links'] and x['body'] for x in items),f
 times=[]
 if online and cut<=day<=str(today):
  try:times=voice(day,items)
  except Exception as e:
   print('::warning::Audio unavailable',day,type(e).__name__)
   (out/(day+'.mp3')).unlink(missing_ok=True)
 days.append(dict(day=day,items=items,times=times))
assert days
(out/'data.json').write_text(json.dumps(days,ensure_ascii=False))
