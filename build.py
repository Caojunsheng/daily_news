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
import wave,time
def narration(x,i,day):
 text=x['body'].strip()
 lead=re.split(r'(?<=[。！？])|\n',text)[0]
 prefix=''
 if not i:prefix=f"早上好，今天是{int(day[5:7])}月{int(day[8:])}日。欢迎收听晨间早报。先来关注国内消息。"
 if i==10:prefix="接下来，把目光转向国际。"
 def clean(s):
  for a,b in [('GPU',' G P U '),('GDP',' G D P '),('AI',' A I '),('ATA',' A T A '),('256卡','二百五十六卡'),('运12E','运十二 E')]:
   s=s.replace(a,b)
  return re.sub(r'\s*\n+',' ',s)
 title=x['title'].strip('。')
 return clean(prefix+title+'。'+text), clean(prefix+(lead if len(lead)>=28 else title+'。'+lead))
def render(text):
 for attempt in range(3):
  try:
   run('edge-tts','--voice','zh-CN-YunyangNeural','--rate=-3%','--text',text,'--write-media','line.mp3')
   data=run_pcm()
   if len(data)>24000:return data
  except Exception:
   if attempt==2:raise
  time.sleep(2)
 raise ValueError('empty speech')
def run_pcm():
 return sp.check_output(['ffmpeg','-v','error','-i','line.mp3','-af','silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.1,areverse','-f','s16le','-ar','24000','-ac','1','-'])
def voice(day,items):
 tag='voice-'+day
 meta=out/(day+'.json')
 key=hashlib.sha256(('radio3'+json.dumps(items)).encode()).hexdigest()
 if tag in tags:
  gh('release','download',tag,'-D','dist','-p',meta.name)
  old=json.loads(meta.read_text())
  if old['key']==key:
   gh('release','download',tag,'-D','dist','-p',day+'*.mp3')
   return old
 scripts=[narration(x,i,day) for i,x in enumerate(items)]
 result=dict(key=key)
 paths=[str(meta)]
 for mode,suffix in enumerate(['','-quick']):
  if mode and sum(len(a) for a,b in scripts)<1600:break
  path=out/(day+suffix+'.mp3')
  offsets=[]
  with wave.open('show.wav','wb') as w:
   w.setparams((1,2,24000,0,'NONE',''))
   for i,pair in enumerate(scripts):
    offsets.append(round(w.getnframes()/24000,3))
    w.writeframes(render(pair[mode]))
    w.writeframes(bytes(48000 if i==9 else 26400))
   result['length'+suffix]=round(w.getnframes()/24000,3)
  run('ffmpeg','-v','error','-y','-i','show.wav','-af','highpass=f=65,loudnorm=I=-17:TP=-2:LRA=7','-ar','24000','-b:a','96k',path)
  result['times'+suffix]=offsets
  paths.append(str(path))
 meta.write_text(json.dumps(result))
 if tag in tags:gh('release','upload',tag,*paths,'--clobber')
 else:gh('release','create',tag,*paths,'--notes','普通话新闻播报 · 七天内可下载','--latest=false')
 return result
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
 info={"times":[]}
 if online and cut<=day<=str(today):
  try:info=voice(day,items)
  except Exception as e:
   print('::warning::Audio unavailable',day,type(e).__name__)
   (out/(day+'.mp3')).unlink(missing_ok=True)
 days.append(dict(day=day,items=items,**info))
assert days
(out/'data.json').write_text(json.dumps(days,ensure_ascii=False))
