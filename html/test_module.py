from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent/'sos-station-orbitale.html').as_uri()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready="1"]'); pg.fill('#tn','Module'); pg.click('#tf2 button')
    res=[]
    def chk(n,c): res.append(c); print('OK  ' if c else 'FAIL', n)
    txt=lambda: pg.inner_text('#term .tout')
    chk('bouton Quitter caché au départ', not pg.locator('[data-termquit]').is_visible())
    pg.click('.card[data-id="03"]'); chk('bouton Lancer dans la modale', pg.locator('[data-launch="03"]').is_visible())
    pg.click('[data-launch="03"]'); pg.wait_for_timeout(900)
    chk('onglet Terminal ouvert', pg.locator('#v-terminal.on').count()==1)
    chk('prompt dans le dossier du module', '03-carnet-de-bord$' in pg.inner_text('#term .tprompt'))
    chk('énoncé affiché', '03 — Carnet de bord' in txt() and 'carnet.bin' in txt())
    chk('barre : module actif', 'Module 03' in pg.inner_text('#tmod'))
    chk('bouton Quitter visible', pg.locator('[data-termquit]').is_visible())
    i=pg.locator('#term input'); i.fill('strings carnet.bin | grep -i flag'); i.press('Enter'); pg.wait_for_timeout(300)
    chk('on résout dans le module', 'FLAG{journal_intact}' in txt())
    i.fill('soumettre FLAG{journal_intact}'); i.press('Enter'); pg.wait_for_timeout(300)
    chk('module marqué terminé', 'Module terminé' in txt() and 'terminé' in pg.inner_text('#tmod'))
    pg.click('[data-termquit]'); pg.wait_for_timeout(500)
    chk('quitter : retour ~/missions', pg.inner_text('#term .tprompt').strip().endswith('~/missions$') and not pg.locator('[data-termquit]').is_visible() and 'aucun module' in pg.inner_text('#tmod'))
    # module web sans fichier, puis quitter sans le résoudre
    pg.click('[data-tab="defis"]'); pg.click('.card[data-id="15"]'); pg.click('[data-launch="15"]'); pg.wait_for_timeout(900)
    chk('module web : LISEZMOI listé', 'LISEZMOI.txt' in txt() and 'station.local:8080' in txt())
    i.fill('cat LISEZMOI.txt'); i.press('Enter'); pg.wait_for_timeout(200)
    pg.click('[data-termmission]'); pg.wait_for_timeout(300); chk('bouton Énoncé', txt().count('15 — Panneau de maintenance')>=2)
    pg.screenshot(path='/tmp/m1.png')
    pg.click('[data-termquit]'); pg.wait_for_timeout(400); chk('quitter sans réussir : message + indice', 'quitté' in txt() and 'mission 15 --indice' in txt())
    # reset pendant un module : on reste dans le dossier
    pg.click('[data-tab="defis"]'); pg.click('.card[data-id="08"]'); pg.click('[data-launch="08"]'); pg.wait_for_timeout(900)
    pg.click('[data-termreset]'); pg.wait_for_timeout(200); i.fill('pwd'); i.press('Enter'); pg.wait_for_timeout(200)
    chk('reset garde le dossier du module', txt().rstrip().endswith('/home/cadet/missions/08-passager-clandestin\ncadet@station:~/missions/08-passager-clandestin$') or '08-passager-clandestin' in txt().splitlines()[-2])
    i.fill('unzip image_soute.jpg && cat secret.txt'); i.press('Enter'); pg.wait_for_timeout(400); chk('module 08 sans téléchargement', 'FLAG{accroche_a_la_fin}' in txt())
    print(sum(res),'/',len(res),'| erreurs page :',errs or 'aucune'); b.close()
