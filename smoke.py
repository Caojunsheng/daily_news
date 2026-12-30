"""Exercise the production bundle with a real browser and the published media."""
import os,threading,http.server,json,subprocess as sp,functools,math
from pathlib import Path
from playwright.sync_api import sync_playwright
from playwright.sync_api import expect
days=json.loads(Path('dist/data.json').read_text())
for d in days:
 raw=Path('news/'+d['day'].replace('-','/')[:7]+'/'+d['day']+'.md').read_text()
 body='\n'.join(x['body'] for x in d['items'])
 for line in raw.splitlines():
  s=line.strip()
  if not s or s.startswith(('#','[','---')):continue
  if raw.index(line)>raw.index('# 一、'):assert s in body,s
 assert all('重要程度为' in x['body'] for x in d['items'] if x['group'] in ('中国','国际'))
 for suffix in ('','-quick'):
  if not d.get('length'+suffix):continue
  f='dist/'+d['day']+suffix+'.mp3'
  seconds=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
  offsets=d['times'+suffix]
  assert abs(d['length'+suffix]-seconds)<.3 and offsets[0]==0
  assert all(a<b for a,b in zip(offsets,offsets[1:]+[seconds]))
  assert len(offsets)==(20 if suffix else len(d['items']))
  sp.check_call(['ffmpeg','-xerror','-v','error','-i',f,'-f','null','-'])
  print('Decoded',f,seconds,len(offsets),flush=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def do_GET(self):
  # Mirror GitHub Pages byte ranges so the browser can seek before a file finishes loading.
  r=self.headers.get('Range','')
  if r.startswith('bytes=') and self.path.split('?')[0].endswith('.mp3'):
   f=Path(self.translate_path(self.path))
   if not f.exists():return self.send_error(404)
   first,last=r[6:].split('-')
   size=f.stat().st_size
   start=int(first or 0);end=min(size-1,int(last or size-1))
   if start>end:return self.send_error(416)
   self.send_response(206)
   self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
   self.send_header('Accept-Ranges','bytes')
   self.send_header('Content-Length',str(end-start+1))
   self.send_header('Content-Type','audio/mpeg')
   self.end_headers()
   with f.open('rb') as src:
    src.seek(start)
    try:
     left=end-start+1
     while left:
      chunk=src.read(min(left,65536))
      if not chunk:break
      self.wfile.write(chunk);left-=len(chunk)
    except (ConnectionResetError,BrokenPipeError):pass
   return
  super().do_GET()
 def log_message(self,*args):pass
 def copyfile(self,*args):
  try:super().copyfile(*args)
  except (ConnectionResetError,BrokenPipeError):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory='dist'))
threading.Thread(target=server.serve_forever,daemon=True).start()
addr='http://127.0.0.1:'+str(server.server_port)+'/'
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
 for width in [375,1280,320,430,768]:
  t=browser.new_page(viewport=dict(width=width,height=812))
  errors=[]
  t.on('pageerror',lambda e:errors.append(str(e)))
  t.set_default_timeout(12000)
  E=t.evaluate; W=t.wait_for_function; C=t.click
  t.goto(addr);t.wait_for_selector('article')
  assert not t.locator('nav,footer').count()
  assert E("!document.body.innerText.match(/收藏|稍后听|★|☆/)")
  def layout():
   assert E('document.documentElement.scrollWidth<=innerWidth'),width
   assert E("Array.from(document.querySelectorAll('button,select')).filter(x=>x.offsetWidth).every(x=>x.getBoundingClientRect().right<=innerWidth+1)")
  layout()
  for size in (19,21,17):
   C('#font');assert E("getComputedStyle(document.querySelector('main')).fontSize")==str(size)+'px';layout()
  C('#theme');assert E("document.body.classList.contains('dark')")
  C('#theme');assert not E("document.body.classList.contains('dark')")
  if width not in (375,1280):
   t.close();continue
  for n,day in enumerate(days[:2]):
   
   if n:t.select_option('#date',str(n))
   W('d.day==="'+day['day']+'"')
   assert t.locator('article').count()==len(day['items'])
   assert t.locator('article a').count()>=20
   assert E("Array.from(document.querySelectorAll('article a')).every(a=>a.href.startsWith('http')&&a.target==='_blank')")
   assert E("rows.every((a,i)=>d.items[i].body.trim().split('\\n').every(s=>a.textContent.includes(s.replace(/^- /,'• ').replaceAll('**',''))))")
   t.fill('#search','xyzzzz987654');expect(t.locator('#empty')).to_be_visible()
   t.fill('#search',day['items'][1]['title']);assert t.locator('article:visible').count()>=1
   t.fill('#search','');layout()
   if not day.get('length'):
    assert t.is_disabled('#play');continue
   W('ready&&!brief&&audio.paused')
   for short in (False,True):
    if short:C('#quick')
    W('ready&&brief==='+str(short).lower())
    assert E("audio.src.includes(d.day+(brief?'-quick':'')+'.mp3')")
    C('#play');W('!audio.paused&&audio.currentTime>0.05')
    C('#play');W('audio.paused')
    for r in ['.75','1.25','1.5','2','1']:
     t.select_option('#rate',r);assert E('audio.playbackRate')==float(r)
    E('seek(0)');C('#skip');assert abs(E('audio.currentTime')-15)<.5,E('[audio.currentTime,audio.duration,audio.seekable.length]')
    C('#back');assert E('audio.currentTime')<.5
    t.locator('#seek').press('ArrowRight');assert E('audio.currentTime')>0
    C('#next');W('current===1&&!audio.paused')
    C('#prev');W('current===0&&audio.currentTime<2');assert t.is_disabled('#prev')
    t.select_option('#chapter',str(len(day['times-quick' if short else 'times'])-1))
    W('current===times.length-1');assert t.is_disabled('#next')
    assert E('Math.abs(audio.currentTime-times[current])<2')
    for j in E('indices'):
     t.locator('article button').nth(j).click()
     W('indices[current]==='+str(j)+'&&!audio.paused')
     assert E('Math.abs(audio.currentTime-times[current])<3')
    C('#play');W('audio.paused')
    with t.expect_download() as ev:C('#download')
    download=ev.value
    assert download.suggested_filename==day['day']+('-quick' if short else '')+'.mp3'
    assert download.path().stat().st_size==Path('dist',download.suggested_filename).stat().st_size
    print('PASS transport, download, every chapter',width,n,short,flush=True)
   C('#full');W('ready&&!brief')
   E('seek(37)');C('#play');W('!audio.paused')
  t.select_option('#date','0')
  if days[0].get('length'):
   W('ready&&!brief&&audio.paused');E('seek(42)');t.reload();W('ready&&Math.abs(audio.currentTime-42)<1')
   E('navigator.serviceWorker.ready.then(()=>true)');W('!!navigator.serviceWorker.controller')
   C('#save');expect(t.locator('#save')).to_have_text('已离线保存',timeout=25000)
   t.context.set_offline(True);t.reload();W('ready&&audio.src.startsWith("blob:")')
   C('#play');W('!audio.paused&&audio.currentTime>42.1')
   t.context.set_offline(False)
  assert not errors,errors
  print('PASS layout, theme, fonts, transcript, dates, resume and offline',width,flush=True)
  t.close()
 browser.close()
