from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    pg.goto((__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html').as_uri())
    pg.wait_for_selector('html[data-ready="1"]')
    pg.screenshot(path='/tmp/s1_team.png')
    pg.fill('#tn', 'Les Testeurs'); pg.click('#tf2 button')
    # défi 01 : mauvais puis bon flag
    pg.click('.card[data-id="01"]'); pg.fill('#fin', 'FLAG{nope}'); pg.click('#ff button')
    print('mauvais :', pg.inner_text('#fb'))
    pg.fill('#fin', 'FLAG{bienvenue_a_bord}'); pg.click('#ff button'); print('bon :', pg.inner_text('#fb'))
    pg.screenshot(path='/tmp/s2_modal.png')
    pg.keyboard.press('Escape')
    # défi 14 : flag en minuscules / casse différente
    pg.click('.card[data-id="14"]'); pg.fill('#fin', 'Balise_Aurore'); pg.click('#ff button'); print('14 casse :', pg.inner_text('#fb')); pg.keyboard.press('Escape')
    pg.screenshot(path='/tmp/s3_grid.png', full_page=True)
    # scoreboard
    pg.click('[data-tab="scoreboard"]'); pg.screenshot(path='/tmp/s4_score.png')
    print('score :', pg.inner_text('#myscore'))
    # navigateur : source + cookie + sqli
    pg.click('[data-tab="navigateur"]'); pg.click('#bDev')
    pg.fill('#bUrl', 'http://station.local:8080/console-secours'); pg.click('#bGo')
    print('403 :', pg.inner_text('#bView')[:60].replace('\n', ' '))
    pg.fill('#ckN', 'acces'); pg.fill('#ckV', 'technicien'); pg.click('#ckAdd'); pg.click('#bReload')
    print('avec cookie :', pg.inner_text('#bView')[:80].replace('\n', ' '))
    pg.fill('#bUrl', 'http://station.local:8080/amarrage'); pg.click('#bGo')
    pg.fill('#bView input[name=user]', "' OR '1'='1' -- "); pg.fill('#bView input[name=pwd]', 'x'); pg.click('#bView button')
    print('sqli :', pg.inner_text('#bView')[:80].replace('\n', ' '))
    pg.fill('#bUrl', 'http://station.local:8080/'); pg.click('#bGo'); pg.click('#bSrc')
    pg.screenshot(path='/tmp/s5_browser.png')
    # outils : binwalk -e sur la boîte noire puis sqlite
    pg.click('[data-tab="outils"]')
    pg.select_option('#tf', label=[o for o in pg.eval_on_selector_all('#tf option', 'els=>els.map(e=>e.textContent)') if o.startswith('boite_noire.jpg')][0])
    pg.click('[data-a="exif"]'); print('exif :', [l for l in pg.inner_text('#o-fichier').split('\n') if 'Comment' in l])
    pg.click('[data-a="bwe"]'); print('binwalk :', pg.inner_text('#o-fichier').split('\n')[-1])
    pg.click('#toolTabs [data-t="sqlite"]'); pg.click('#sqrun'); print('sqlite :', pg.inner_text('#o-sqlite').replace('\n', ' / '))
    pg.screenshot(path='/tmp/s6_tools.png')
    # spectrogramme
    pg.select_option('#tf', label=[o for o in pg.eval_on_selector_all('#tf option', 'els=>els.map(e=>e.textContent)') if o.startswith('echo.wav')][0])
    pg.click('#toolTabs [data-t="audio"]'); pg.click('#aud'); pg.wait_for_timeout(800)
    pg.screenshot(path='/tmp/s7_audio.png')
    # steghide simulé
    pg.select_option('#tf', label=[o for o in pg.eval_on_selector_all('#tf option', 'els=>els.map(e=>e.textContent)') if o.startswith('coffre.jpg')][0])
    pg.click('#toolTabs [data-t="steg"]'); pg.fill('#spw', 'station'); pg.click('#srn'); print('steg faux :', pg.inner_text('#o-steg').split('\n')[-1])
    pg.fill('#spw', 'orbite'); pg.click('#srn'); print('steg bon :', pg.inner_text('#o-steg').split('\n')[-1])
    # persistance
    pg.reload(); pg.wait_for_selector('html[data-ready="1"]'); print('après reload :', pg.inner_text('#teamname'), pg.inner_text('#myscore'))
    print('erreurs :', errs or 'aucune')
    b.close()
