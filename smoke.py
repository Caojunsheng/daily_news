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
  t.click('[data-k=fav]')
  t.get_by_text('收藏',exact=True).click()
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
