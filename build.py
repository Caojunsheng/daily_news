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
 return sp.check_output(args,text=True,timeout=240)
def gh(*args):return run('gh',*args)
online=bool(os.getenv('GH_TOKEN'))
tags=set()
if online:
 tags=set(gh('api','repos/{owner}/{repo}/releases','--paginate','--jq','.[].tag_name').splitlines())
 for tag in tags:
  if re.fullmatch(r'voice-\d{4}-\d\d-\d\d',tag) and tag[6:]<cut:
   gh('release','delete',tag,'--cleanup-tag','-y')
import wave,time
def render(text):
 p=tempfile.mktemp(suffix='.mp3')
 for attempt in range(4):
  try:
   run('edge-tts','--voice','zh-CN-YunyangNeural','--rate=-3%','--text',text,'--write-media',p)
   data=run_pcm(p)
   if len(data)>24000:return data
  except Exception:
   if attempt==3:raise
  time.sleep(2)
 raise ValueError('empty speech')
def run_pcm(p):
 return sp.check_output(['ffmpeg','-v','error','-i',p,'-af','silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.1,areverse','-f','s16le','-ar','24000','-ac','1','-'])
from concurrent.futures import ThreadPoolExecutor
import tempfile
def spoken(x):
 lines=[]
 for s in x['body'].splitlines():
  s=s.strip()
  if not s:continue
  lines.append(s.strip(' *-'))
 return re.sub(r'[*#]','',x['title']+'。'+' '.join(lines)).replace('GPU',' G P U ').replace('GDP',' G D P ')
def voice(day,items):
 tag='voice-'+day
 meta=out/(day+'.json')
 # Source-only edits do not affect audio. Retain keys for the two initial releases.
 previous={'bb1d4e9c46db7af4abf00e4bf5698a9827b8ec5ab889c7d893f1e58320764e6a': '3c79e4999a0ec99248bc53d13922442b88135682b8086ab236e0864d943473f1', '88996ce0bfb3b11b7fce6be2523e09596340c4321d6de10a3cf196850774ed8c': 'e77ea7c04533a7482087b129054ac0f121204bbab2df47f5764df8d5aa2c82e1'}
 digest=hashlib.sha256(('full-v1'+json.dumps([dict(x,links=[]) for x in items])).encode()).hexdigest()
 key=previous.get(digest,digest)
 if tag in tags:
  gh('release','download',tag,'-D','dist','-p',meta.name)
  old=json.loads(meta.read_text())
  if old['key']==key:
   gh('release','download',tag,'-D','dist','-p',day+'*.mp3')
   return old
 result=dict(key=key)
 paths=[str(meta)]
 for suffix in ['','-quick']:
  path=out/(day+suffix+'.mp3')
  offsets=[]
  scripts=[spoken(x) if not suffix else x['brief'] for x in items if not suffix or x['group'] in ['中国','国际']]
  with wave.open('show.wav','wb') as w, ThreadPoolExecutor(3) as pool:
   w.setparams((1,2,24000,0,'NONE',''))
   for data in pool.map(render,scripts):
    offsets.append(round(w.getnframes()/24000,3))
    w.writeframes(data)
    w.writeframes(bytes(26400))
   result['length'+suffix]=round(w.getnframes()/24000,3)
  run('ffmpeg','-v','error','-y','-i','show.wav','-af','highpass=f=65,loudnorm=I=-17:TP=-2:LRA=7','-ar','24000','-b:a','96k',path)
  result['times'+suffix]=offsets
  paths.append(str(path))
 assert len(result['times'])==len(items) and len(result['times-quick'])==20
 meta.write_text(json.dumps(result))
 if tag in tags:gh('release','upload',tag,*paths[1:],paths[0],'--clobber')
 else:gh('release','create',tag,*paths,'--notes','完整早报及速览 · 保留七天','--latest=false')
 return result
days=[]
for f in sorted(Path('news').glob('*/*/*.md'),reverse=True):
 day=f.stem
 dt.date.fromisoformat(day)
 raw=f.read_text()
 assert '# 一、' in raw
 items=[];group='';x=None;intro=''
 for line in raw.splitlines():
  s=line.strip()
  if s.startswith('# '):
   group={'一':'头条','二':'中国','三':'国际','四':'观察'}.get(s[2],'')
   x=None
   if group!='头条':continue
   s='## 今日头条速览'
  if x is None and group and s and not s.startswith('#') and s!='---':intro+=s+'\n'
  if s.startswith('## '):
   assert group
   x=dict(title=re.sub(r'^\d+｜','',s[3:]),group=group,body=intro,links=[]);intro=''
   items.append(x)
  elif x is not None and s and s!='---':
   links=re.findall(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',s)
   if links:x['links']+=links
   else:x['body']+=s+'\n'
 for g in ['中国','国际']:
  news=[x for x in items if x['group']==g]
  assert len(news)==10
  for x in news:
   assert len(x['body'].splitlines())>=3 and x['links'],x['title']
   x['brief']=x['title']+'。'+re.split('[。！？]',next(s for s in x['body'].splitlines() if '重要程度' not in s))[:1][0]+'。'
 total=sum(len(x['body']) for x in items)
 print(day,len(items),total,flush=True)
 assert not re.search('[★☆|]',raw) and items[0]['group']=='头条' and items[-1]['group']=='观察'
 info={'times':[]}
 if online and cut<=day<=str(today):
  info=voice(day,items)
  print(day,info['length'],info['length-quick'],flush=True)
 days.append(dict(day=day,items=items,**info))
assert days
(out/'data.json').write_text(json.dumps(days,ensure_ascii=False))
