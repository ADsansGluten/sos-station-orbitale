import base64, io, random, cv2, numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
random.seed(5)
items = []
def enc(text, lvl, ver=0, scale=8):
    p = cv2.QRCodeEncoder_Params(); p.correction_level = lvl; p.version = ver
    q = cv2.QRCodeEncoder_create(p).encode(text); q = (q > 127).astype(np.uint8) * 255
    big = np.pad(np.kron(q, np.ones((scale, scale), np.uint8)), 4 * scale, constant_values=255)
    buf = io.BytesIO(); Image.fromarray(big).save(buf, 'PNG'); return buf.getvalue(), big
LV = {'L': cv2.QRCodeEncoder_CORRECT_LEVEL_L, 'M': cv2.QRCodeEncoder_CORRECT_LEVEL_M, 'Q': cv2.QRCodeEncoder_CORRECT_LEVEL_Q, 'H': cv2.QRCodeEncoder_CORRECT_LEVEL_H}
alpha = 'abcdefghijklmnopqrstuvwxyz0123456789_{}-'
for lv in 'LMQH':
    for n in (3, 12, 19, 30, 45, 70, 100):
        t = ''.join(random.choice(alpha) for _ in range(n))
        try: png, _ = enc(t, LV[lv])
        except Exception as e: continue
        items.append([f'{lv}-{n}', base64.b64encode(png).decode(), t])
items.append(['num', base64.b64encode(enc('123456789012', LV['M'])[0]).decode(), '123456789012'])
items.append(['alnum', base64.b64encode(enc('FLAG SOS-2041', LV['Q'])[0]).decode(), 'FLAG SOS-2041'])
items.append(['utf8', base64.b64encode(enc('Station é à ü', LV['M'])[0]).decode(), 'Station é à ü'])
# image réelle du défi (abîmée)
items.append(['soute', base64.b64encode(open(str(__import__('pathlib').Path(__file__).resolve().parent.parent)+'/attachments/B1-code-barres-de-la-soute/soute.png','rb').read()).decode(), 'FLAG{soute_scannee}'])
# dégâts croissants sur un QR niveau H
png, big = enc('FLAG{soute_scannee}', LV['H'], scale=10)
for pct in (5, 10, 15, 20):
    a = big.copy(); h, w = a.shape; rr = random.Random(pct)
    area = int(h * w * pct / 100); s = int(area ** .5)
    y = rr.randint(h//3, h - s - 20); x = rr.randint(w//3, w - s - 20); a[y:y+s, x:x+s] = 255
    buf = io.BytesIO(); Image.fromarray(a).save(buf, 'PNG'); items.append([f'damage{pct}', base64.b64encode(buf.getvalue()).decode(), 'FLAG{soute_scannee}'])
JS = """async items => { const C = window.__ctf, out = [];
 for (const [name, b, exp] of items) { try {
   const bytes = Uint8Array.from(atob(b), c => c.charCodeAt(0)), im = new Image(); im.src = URL.createObjectURL(new Blob([bytes], {type: 'image/png'})); await im.decode();
   const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
   const r = C.qrDecode(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height); out.push([name, r.text === exp, 'v' + r.ver + r.level + ' corr=' + r.corrected]);
 } catch (e) { out.push([name, false, String(e.message)]); } } return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto((__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html').as_uri()); pg.wait_for_selector('html[data-ready="1"]')
    res = pg.evaluate(JS, items)
    bad = [r for r in res if not r[1]]
    print(len(res), 'tests,', len(bad), 'échecs'); [print(' ', r) for r in (bad or [r for r in res if r[0] in ('soute','damage20','H-19')])]
    print('soute :', [r for r in res if r[0] in ('soute',) or r[0].startswith('damage')]); print('erreurs page :', errs or 'aucune'); b.close()
