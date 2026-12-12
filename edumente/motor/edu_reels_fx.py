"""Gráficos Edumente sobre la base (estilo aprobado del kit: edu_fx.py / edu_fx2.py).
Titular en mayúsculas con remate cian, rótulos de quién habla, subtítulos Montserrat blancos sin caja,
transición de tres barras en cada salto de tema, acento por reel y cierre con frase de campaña + símbolo."""
import json, os, re, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
B2 = f'{BASE}/build2'
KIT = f'{BASE}/../kit_in/Kit_Edicion_ATC_theAgency_Edumente/01_Reglas_y_marcas/Edumente'
FONT = f'{KIT}/Fuentes/Montserrat (variable).ttf'
W, H, FPS = 1080, 1920, 30
AZUL, CIAN, VIOLETA, WHITE, BLACK = (0, 74, 173), (12, 192, 223), (94, 23, 235), (255, 255, 255), (10, 10, 10)


def mont(size, w=800):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([w]); return f


def text_layer(txt, font, color, tracking=0, shadow=.55, pad=50):
    w = int(sum(font.getlength(c) + tracking for c in txt) + 2 * pad); h = int(font.size * 1.5 + 2 * pad)
    im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); x = pad
    for c in txt:
        d.text((x, pad), c, font=font, fill=color + (255,)); x += font.getlength(c) + tracking
    if shadow:
        a = im.getchannel('A').filter(ImageFilter.GaussianBlur(max(3, font.size * .08)))
        sh = Image.new('RGBA', im.size); sh.putalpha(a.point(lambda v: int(v * shadow)))
        im = Image.alpha_composite(sh, im)
    return np.array(im.crop(im.getbbox())).astype(np.float32) / 255


def fit(txt, size, color, maxw=950, w=800, tracking=-2, shadow=.55):
    while True:
        lay = text_layer(txt, mont(size, w), color, tracking, shadow)
        if lay.shape[1] <= maxw or size < 40:
            return lay
        size -= 4


def chip(txt, bg, size=40):
    t = text_layer(txt, mont(size, 800), WHITE, tracking=3, shadow=0)
    h, w = t.shape[0] + 34, t.shape[1] + 56
    out = np.zeros((h, w, 4), np.float32); out[..., :3] = np.array(bg) / 255; out[..., 3] = 1
    a = t[..., 3:4]; out[17:17 + t.shape[0], 28:28 + t.shape[1], :3] = out[17:17 + t.shape[0], 28:28 + t.shape[1], :3] * (1 - a) + t[..., :3] * a
    return out


def lower_third(name, role):
    n = text_layer(name.upper(), mont(46, 800), WHITE, tracking=2, shadow=0); r = text_layer(role, mont(32, 400), WHITE, shadow=0)
    w = max(n.shape[1], r.shape[1]) + 70; h = n.shape[0] + r.shape[0] + 58
    out = np.zeros((h, w + 16, 4), np.float32)
    out[:, :12, :3] = np.array(CIAN) / 255; out[:, :12, 3] = 1
    out[:, 16:, :3] = np.array(AZUL) / 255; out[:, 16:, 3] = .94
    for lay, y in [(n, 22), (r, 22 + n.shape[0] + 12)]:
        a = lay[..., 3:4]; reg = out[y:y + lay.shape[0], 50:50 + lay.shape[1]]; reg[..., :3] = reg[..., :3] * (1 - a) + lay[..., :3] * a
    return out


def underlined(word, col, size=84):
    t = text_layer(word, mont(size, 800), WHITE, -1, shadow=.8); h, w = t.shape[:2]
    out = np.zeros((h + 26, w, 4), np.float32); out[:h] = t
    out[h + 6:h + 20, 14:w - 14, :3] = np.array(col) / 255; out[h + 6:h + 20, 14:w - 14, 3] = 1
    return out


def logo(kind, size=210):
    lg = Image.open(f'{KIT}/Logos/edumente_simbolo_{kind}.png').convert('RGBA'); lg.thumbnail((size, size), Image.LANCZOS)
    return np.array(lg).astype(np.float32) / 255


def ease(v): v = min(max(v, 0), 1); return 1 - (1 - v) ** 3
def ease_io(v): v = min(max(v, 0), 1); return v * v * (3 - 2 * v)
def env(t, a, b, fi, fo):
    if t < a or t > b: return 0.0
    return min(ease((t - a) / fi), ease((b - t) / fo) if fo else 1)


def put(f, lay, x0, y0, alpha):
    if alpha <= .003: return
    h, w = lay.shape[:2]; x0, y0 = int(x0), int(y0)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    l = lay[ya - y0:yb - y0, xa - x0:xb - x0]; a = l[..., 3:4] * alpha
    f[ya:yb, xa:xb] = f[ya:yb, xa:xb] * (1 - a) + l[..., :3] * 255 * a


def bars(f, t, tc, dur=0.55):
    p = (t - tc) / dur
    if p < 0 or p > 1: return
    for i, col in enumerate([AZUL, CIAN, VIOLETA]):
        q = ease_io(min(max((p - i * .12) / .64, 0), 1)); x = int(-W + q * 2 * W); bw = W // 3 + 40
        xa, xb = max(0, x + i * (W // 3) - 20), min(W, x + i * (W // 3) + bw)
        if xa < xb: f[:, xa:xb] = np.array(col, np.float32)


GRAD = np.clip(1 - np.arange(H) / 1150, 0, 1)[:, None, None].astype(np.float32) * .55
FIXC = {'Lizzy', 'Camilo', 'RCN', 'ESPN', 'Win', 'Sports', 'Maktub', 'Navidad'}


def phrases(words):
    out, cur = [], []
    for w in words:
        cur.append(w); txt = ' '.join(x['w'] for x in cur)
        if len(cur) >= 4 or len(txt) >= 22 or re.search(r'[.,?!…:;]$', w['w']):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, g in enumerate(out):
        txt = re.sub(r'[.,;:…]+$', '', ' '.join(x['w'] for x in g)).strip()
        a, b = g[0]['s'], g[-1]['e'] + .1
        if i + 1 < len(out): b = min(b, out[i + 1][0]['s'])
        res.append((a, b, txt))
    return res


def compose(reel, cfg, preview=None):
    TL = json.load(open(f'{B2}/{reel}_timeline.json')); SRC = f'{B2}/{reel}_BASE.mp4'
    DUR = TL['dur']; CLOSE = DUR - 0.25; END = DUR + 2.6
    ws = TL['words']
    for i, w in enumerate(ws):  # minúscula a mitad de frase
        if i and not re.search(r'[.?!]$', ws[i - 1]['w']) and w['w'][:1].isupper() and w['w'].strip('¿¡.,') not in FIXC:
            w['w'] = w['w'][0].lower() + w['w'][1:]
    CAPS = phrases(ws)
    HOOK = [fit(l, 108, CIAN if k == len(cfg['hook']) - 1 else WHITE) for k, l in enumerate(cfg['hook'])]
    HOOK_SUB = text_layer(cfg['hook_sub'], mont(34, 500), WHITE)
    # rótulos: primera aparición de cada persona después del gancho
    seen, LT = set(), []
    for s in TL['shots']:
        who = 'L' if s['cam'] in ('cam1', 'cam3') else 'C'
        if who in seen or s['o'] + s['d'] < 3.0: continue
        a0 = max(s['o'], 3.0)
        if s['o'] + s['d'] - a0 < 1.5: continue
        seen.add(who)
        name, role = cfg['people'][who]
        LT.append((lower_third(name, role), a0, a0 + min(3.6, s['o'] + s['d'] - a0)))
    SUBL = {}
    def sub_layer(txt):
        if txt not in SUBL: SUBL[txt] = text_layer(txt, mont(58, 700), WHITE, shadow=.75)
        return SUBL[txt]
    # acentos (palabras clave)
    ACC = []
    for kind, args in cfg.get('acentos', []):
        lay, t0, t1, y = args
        ACC.append((lay, t0, t1, y))
    bg = AZUL if cfg['cierre']['fondo'] == 'azul' else WHITE
    c1col, c2col, smallcol = (WHITE, CIAN, WHITE) if bg == AZUL else (AZUL, VIOLETA, BLACK)
    CL1 = fit(cfg['cierre']['l1'], 110, c1col, shadow=0, tracking=-3); CL2 = fit(cfg['cierre']['l2'], 110, c2col, shadow=0, tracking=-3)
    CL3 = text_layer(cfg['cierre']['l3'], mont(38, 600), smallcol, shadow=0)
    LOGO = logo('blanco' if bg == AZUL else 'azul')
    # --- caras por toma: ningún texto encima de una cara ---
    import cv2
    FF = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    PF = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
    def faces_at(tt):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(max(0, min(tt, DUR - .4))), '-i', SRC, '-frames:v', '1', '-vf', 'scale=540:960',
                              '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        g = np.frombuffer(raw, np.uint8).reshape(960, 540)
        det = list(FF.detectMultiScale(g, 1.08, 5, minSize=(50, 50))) + list(PF.detectMultiScale(g, 1.08, 5, minSize=(50, 50)))
        det = [d for d in det if d[3] > 70 and d[1] < 700]
        return [(y * 2, (y + h) * 2) for x, y, w, h in det]
    BANDS = []
    for sh in TL['shots']:
        ys = []
        for tt in (sh['o'] + .08, sh['o'] + sh['d'] / 2, sh['o'] + sh['d'] - .08):
            ys += faces_at(tt)
        if ys:
            y0 = min(a for a, b in ys); y1 = max(b for a, b in ys)
            pad = (y1 - y0) * .18; BANDS.append((sh['o'], sh['o'] + sh['d'], y0 - pad, y1 + pad))
        else:
            BANDS.append((sh['o'], sh['o'] + sh['d'], 380, 960))   # respaldo: zona típica de la cara en primer plano
    def band(t0, t1):
        bs = [(a, b) for (o, e, a, b) in BANDS if o < t1 and e > t0]
        return (min(a for a, b in bs), max(b for a, b in bs)) if bs else None
    def place(y, h, t0, t1, lo=300, hi=1400):
        b = band(t0, t1)
        if not b or y + h < b[0] or y > b[1]: return y
        if b[1] + 40 + h <= hi: return b[1] + 40
        if b[0] - 40 - h >= lo: return b[0] - 40 - h
        return hi - h
    HOOK_H = sum(l.shape[0] + 22 for l in HOOK) + 18 + HOOK_SUB.shape[0]
    HOOK_Y = place(420, HOOK_H, 0, 2.9)
    # acentos que se ven al mismo tiempo se ubican como un bloque apilado
    ACC.sort(key=lambda a: a[3]); groups = []
    for it in ACC:
        if groups and any(it[1] < g[2] and it[2] > g[1] for g in groups[-1]): groups[-1].append(it)
        else: groups.append([it])
    NEW = []
    for g in groups:
        hs = [l.shape[0] for l, *_ in g]; blk = sum(hs) + 24 * (len(g) - 1) + 30
        y0 = place(g[0][3], blk, min(x[1] for x in g), max(x[2] for x in g))
        for (lay, t0, t1, _), h in zip(g, hs):
            NEW.append((lay, t0, t1, y0)); y0 += h + 24
    ACC = NEW
    LT = [(lay, a0, a1, place(1180, lay.shape[0], a0, a1)) for lay, a0, a1 in LT]
    yy_ = np.arange(H, dtype=np.float32)
    HB0, HB1 = HOOK_Y - 90, HOOK_Y + HOOK_H + 70
    HOOKBAND = (np.clip((yy_ - HB0) / 120, 0, 1) * np.clip((HB1 - yy_) / 120, 0, 1))[:, None, None] * .6
    print('caras', reel, 'titular y=', int(HOOK_Y), 'acentos', [int(a[3]) for a in ACC], 'rotulos', [int(l[3]) for l in LT], flush=True)

    def draw(f, t):
        g = env(t, 0, 2.9, .2, .25)
        if g: f[:] = f * (1 - HOOKBAND * g)
        y = HOOK_Y
        for i, lay in enumerate(HOOK):
            a = env(t, .1 + i * .16, 2.85, .35, .2)
            if a: put(f, lay, 70 - (1 - ease((t - .1 - i * .16) / .45)) * 120, y, a)
            y += lay.shape[0] + 22
        a = env(t, .6, 2.85, .3, .2)
        if a: put(f, HOOK_SUB, 74, y + 18, a)
        for lay, a0, a1, ly in LT:
            a = env(t, a0 + .2, a1, .35, .3)
            if a: put(f, lay, 60 - (1 - ease((t - a0 - .2) / .4)) * 200, ly, a)
        for lay, t0, t1, yy in ACC:
            a = env(t, t0, t1, .25, .3)
            if a: put(f, lay, (W - lay.shape[1]) / 2, yy + (1 - ease((t - t0) / .3)) * 30, a)
        hide = cfg.get('hide_subs_acc') and any(t0 <= t <= t1 for _, t0, t1, _ in ACC)
        if t < CLOSE and not hide:
            for a0, a1, txt in CAPS:
                a = env(t, a0, a1, .04, .04)
                if a: l = sub_layer(txt); put(f, l, (W - l.shape[1]) / 2, 1430, a)
        for tc in TL['cuts']: bars(f, t, tc - .28)
        if t >= CLOSE:
            a = ease_io((t - CLOSE) / .4); f[:] = f * (1 - a) + np.array(bg, np.float32) * a
            for i, lay in enumerate([CL1, CL2]):
                p = ease((t - CLOSE - .3 - i * .2) / .5)
                if p > 0: put(f, lay, (W - lay.shape[1]) / 2, 760 + i * 145 + (1 - p) * 80, p)
            p = ease((t - CLOSE - .9) / .5)
            if p > 0: put(f, CL3, (W - CL3.shape[1]) / 2, 1140, p)
            pl = ease((t - CLOSE - .15) / .5)
            if pl > 0: put(f, LOGO, (W - LOGO.shape[1]) / 2, 480 + (1 - pl) * 40, pl)
            bars(f, t, CLOSE - .3)

    def frames(times=None):
        if times:
            for tt in times:
                raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(min(tt, DUR - .4)), '-i', SRC, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
                yield tt, np.frombuffer(raw, np.uint8).reshape(H, W, 3)
            return
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', 'fps=30', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        n, last = 0, None
        while True:
            raw = p.stdout.read(W * H * 3)
            if len(raw) < W * H * 3: break
            last = np.frombuffer(raw, np.uint8).reshape(H, W, 3); yield n / FPS, last; n += 1
        while n / FPS < END: yield n / FPS, last; n += 1

    if preview:
        ims = []
        for t, fr in frames(preview):
            o = fr.astype(np.float32); draw(o, t); ims.append(Image.fromarray(o.clip(0, 255).astype(np.uint8)).resize((270, 480)))
        sh = Image.new('RGB', (280 * min(len(ims), 5), 490 * ((len(ims) + 4) // 5)), 'white')
        for i, im in enumerate(ims): sh.paste(im, (280 * (i % 5), 490 * (i // 5)))
        sh.save(f'{B2}/{reel}_preview.png'); print('preview', reel); return
    OUT = f'{B2}/{reel}_edumente_FINAL.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', SRC,
                            '-map', '0:v', '-map', '1:a', '-af', f'apad,afade=t=out:st={END - 0.8:.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84,aresample=48000',
                            '-t', f'{END:.3f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for t, fr in frames():
        if t >= END: break
        o = fr.astype(np.float32); draw(o, t); enc.stdin.write(o.clip(0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); print('ok', OUT, f'{END:.1f}s')


def word_time(reel, pattern, nth=0):
    TL = json.load(open(f'{B2}/{reel}_timeline.json'))
    hits = [w for w in TL['words'] if re.search(pattern, w['w'], re.I)]
    return hits[nth]['s'] if hits else None


PEOPLE = {'L': ('Lizzy Cardona', 'Periodista deportiva'), 'C': ('Camilo', 'Psicólogo · Edumente')}


def config(reel):
    if reel == 'trailer':
        t = word_time(reel, r'^Maktub')
        acc = [('chip', (chip('MAKTUB', VIOLETA, 46), t - .1, t + 3.0, 980))] if t else []
        return {'hook': ['LO QUE NO SALE', 'EN EL MARCADOR.'], 'hook_sub': 'Edumente · con Lizzy Cardona',
                'people': PEOPLE, 'acentos': acc,
                'cierre': {'fondo': 'azul', 'l1': 'EPISODIO COMPLETO', 'l2': 'MUY PRONTO.', 'l3': 'Edumente · con Lizzy Cardona'}}
    if reel == 'reel1':
        t = word_time(reel, r'^Maktub')
        acc = [('chip', (chip('MAKTUB', VIOLETA, 46), t - .1, t + 3.0, 980))] if t else []
        return {'hook': ['LA HUELLA', 'QUE DEJAMOS.'], 'hook_sub': 'Los sueños que cumplimos · con Lizzy Cardona',
                'people': PEOPLE, 'acentos': acc,
                'cierre': {'fondo': 'blanco', 'l1': 'NO SE VE.', 'l2': 'SE NOTA.', 'l3': 'Edumente · Preparación integral deportiva'}}
    if reel == 'reel2':
        tp = word_time(reel, r'^perder'); tg = word_time(reel, r'^ganar')
        acc = []
        if tp: acc.append(('u', (underlined('PERDER', VIOLETA), tp, tp + 3.6, 930)))
        if tg: acc.append(('u', (underlined('GANAR', AZUL), tg, tg + 3.0, 1080)))
        return {'hook': ['¿CUÁNDO SE', 'ENSEÑA A', 'COMPETIR?'], 'hook_sub': 'Mentalidad ganadora · con Lizzy Cardona',
                'people': PEOPLE, 'acentos': acc,
                'cierre': {'fondo': 'azul', 'l1': 'LA MENTE', 'l2': 'TAMBIÉN JUEGA.', 'l3': 'Edumente · Lo que no sale en el marcador'}}
    if reel == 'reel3':
        t = word_time(reel, r'^pase', 0)
        acc = []
        if t:
            acc.append(('u', (text_layer('PASE LO QUE PASE,', mont(78, 800), WHITE, -2, .8), t - .05, t + 2.4, 830)))
            acc.append(('u', (underlined('YO ESTOY CONTIGO.', CIAN, 78), t + .45, t + 2.4, 930)))
        return {'hide_subs_acc': True, 'hook': ['¿QUÉ DECIRLE', 'A TU HIJO', 'ANTES DE JUGAR?'], 'hook_sub': 'Desde la tribuna · con Lizzy Cardona',
                'people': PEOPLE, 'acentos': acc,
                'cierre': {'fondo': 'blanco', 'l1': 'PRIMERO', 'l2': 'LA CABEZA.', 'l3': 'Edumente · Preparación integral deportiva'}}


if __name__ == '__main__':
    reel = sys.argv[1]; prev = [float(x) for x in sys.argv[2:]]
    compose(reel, config(reel), prev or None)
