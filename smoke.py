import http.server,threading,os
from playwright.sync_api import sync_playwright
os.chdir('dist')
h=http.server.ThreadingHTTPServer(('127.0.0.1',0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=h.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',args=['--no-sandbox'])
 for w in [375,1280]:
  t=b.new_page(viewport=dict(width=w,height=820))
  t.goto('http://localhost:'+str(h.server_port))
  t.wait_for_selector('article')
  assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
  t.click('#expand');assert t.locator('#full').is_visible();t.click('#full button')
  if t.evaluate('D.times.length>0'):
   t.click('#start');t.wait_for_function('A.currentTime>0.1');t.click('#expand');t.click('#next');t.wait_for_function('cur.i===1');t.click('#play');t.click('#full button')
  t.click('[data-k=fav]')
  t.locator('#tabs').get_by_text('收藏',exact=True).click()
  assert t.locator('article').count()==1
  t.fill('#q','人工智能法')
  assert t.locator('article').count()>=1
  t.get_by_text('归档',exact=True).click()
  t.click('#cal button:enabled')
  t.evaluate('navigator.serviceWorker.ready.then(()=>true)')
  t.wait_for_timeout(500)
  t.context.set_offline(True)
  t.reload()
  t.wait_for_selector('article')
  t.close()
