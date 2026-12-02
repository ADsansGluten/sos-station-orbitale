from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("window.__saved=[];window.claude={use:async n=>n==='downloads'?{save:async o=>{window.__saved.push([o.filename,o.data.length])}}:null}")
    pg.goto((__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html').as_uri()); pg.wait_for_selector('html[data-ready="1"]')
    print(pg.evaluate("async()=>{await window.__ctf.downloadAll();return window.__saved}"), errs or 'ok')
    b.close()
