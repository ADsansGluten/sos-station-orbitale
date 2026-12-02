from playwright.sync_api import sync_playwright
# page chargée dans un iframe sandbox SANS allow-forms, comme le viewer
host='<iframe id=f sandbox="allow-scripts allow-same-origin allow-downloads" style="width:1200px;height:800px" srcdoc=""></iframe>'
html=open(__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html',encoding='utf-8').read()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page()
    import pathlib; pathlib.Path('/tmp/h.html').write_text('<iframe id=f sandbox="allow-scripts allow-same-origin" src="'+(__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html').as_uri()+'" style="width:1200px;height:800px"></iframe>')
    pg.goto('file:///tmp/h.html'); fr=pg.frame_locator('#f')
    fr.locator('#tn').wait_for(); fr.locator('#tn').fill('Equipe Sandbox'); fr.locator('#tf2 button').click()
    print('équipe :', fr.locator('#teamname').inner_text())
    fr.locator('.card[data-id="01"]').click(); fr.locator('#fin').fill('FLAG{bienvenue_a_bord}'); fr.locator('#fin').press('Enter')
    print('flag :', fr.locator('#fb').inner_text(), '|', fr.locator('#myscore').inner_text())
    b.close()
