"""Portadas de Reels (1080x1920, titular dentro del 4:5 y sin tapar caras) y miniatura de YouTube (1280x720)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pillow_heif  # noqa
from PIL import Image, ImageEnhance
import edu_reels_fx as F

SC = '/tmp/claude-0/s/645404715454/scratchpad/covers'
OUT = '/home/user/Flashhh/edumente/portadas'
os.makedirs(OUT, exist_ok=True)


def load(n):
    return Image.open(f'{SC}/DSC0{n}.jpg').convert('RGB')


def crop_box(im, aspect, cx, top_frac=None, cy=None):
    w, h = im.size
    if w / h > aspect:      # recorta ancho
        cw, ch = int(h * aspect), h
    else:
        cw, ch = w, int(w / aspect)
    x0 = int(min(max(cx * w - cw / 2, 0), w - cw))
    y0 = 0 if cy is None else int(min(max(cy * h - ch / 2, 0), h - ch))
    return im.crop((x0, y0, x0 + cw, y0 + ch))


def grade(im):
    im = ImageEnhance.Contrast(im).enhance(1.05)
    return ImageEnhance.Color(im).enhance(1.04)


def gradient(H, W, start, strength, color=(0, 18, 50)):
    g = np.clip((np.arange(H) - start) / (H - start), 0, 1) ** 1.2 * strength
    g = g[:, None, None].astype(np.float32)
    return g, np.array(color, np.float32)


def cover(n, cx, lines, kicker, name):
    im = grade(crop_box(load(n), 9 / 16, cx)).resize((1080, 1920), Image.LANCZOS)
    f = np.asarray(im).astype(np.float32)
    g, col = gradient(1920, 1080, 860, 0.88)
    f = f * (1 - g) + col * g
    lays = [F.fit(t, 112, F.CIAN if i == len(lines) - 1 else F.WHITE, maxw=940, shadow=.5) for i, t in enumerate(lines)]
    total = sum(l.shape[0] for l in lays) + 20 * (len(lays) - 1)
    y = 1430 - total          # el bloque termina en 1430: dentro del 4:5 (285–1635) y bajo la cara
    for l in lays:
        F.put(f, l, 70, y, 1.0); y += l.shape[0] + 20
    k = F.text_layer(kicker, F.mont(36, 500), F.WHITE, shadow=.5)
    F.put(f, k, 74, 1468, 1.0)
    lg = F.logo('blanco', 96)
    F.put(f, lg, 1080 - 70 - lg.shape[1], 1460, 1.0)
    out = f'{OUT}/{name}.png'
    Image.fromarray(f.clip(0, 255).astype(np.uint8)).save(out)
    # vista de la cuadrícula 4:5 (lo que se ve en el perfil)
    Image.open(out).crop((0, 285, 1080, 1635)).resize((432, 540)).save(f'{SC}/{name}_grid45.png')
    return out


def thumb(n, lines, kicker, name):
    im = grade(crop_box(load(n), 16 / 9, 0.5, cy=0.42)).resize((1280, 720), Image.LANCZOS)
    f = np.asarray(im).astype(np.float32)
    g, col = gradient(720, 1280, 330, 0.92)
    f = f * (1 - g) + col * g
    lays = [F.fit(t, 92, F.CIAN if i == len(lines) - 1 else F.WHITE, maxw=1160, shadow=.6) for i, t in enumerate(lines)]
    y = 690 - sum(l.shape[0] for l in lays) - 14 * (len(lays) - 1)
    for l in lays:
        F.put_wh(f, l, (1280 - l.shape[1]) / 2, y); y += l.shape[0] + 14
    k = F.chip(kicker, F.AZUL, 28)
    F.put_wh(f, k, 40, 36)
    lg = F.logo('blanco', 84)
    F.put_wh(f, lg, 1280 - 40 - lg.shape[1], 30)
    out = f'{OUT}/{name}.png'
    Image.fromarray(f.clip(0, 255).astype(np.uint8)).save(out)
    return out


def _put_wh(f, lay, x0, y0, alpha=1.0):
    H, W = f.shape[:2]; h, w = lay.shape[:2]; x0, y0 = int(x0), int(y0)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    l = lay[ya - y0:yb - y0, xa - x0:xb - x0]; a = l[..., 3:4] * alpha
    f[ya:yb, xa:xb] = f[ya:yb, xa:xb] * (1 - a) + l[..., :3] * 255 * a
F.put_wh = _put_wh

if __name__ == '__main__':
    print(cover('4425', 0.50, ['LA HUELLA', 'QUE DEJAMOS.'], 'con Lizzy Cardona', 'portada_reel1_la_huella'))
    print(cover('4412', 0.50, ['¿CUÁNDO SE', 'ENSEÑA A', 'COMPETIR?'], 'con Lizzy Cardona', 'portada_reel2_competir'))
    print(cover('4417', 0.51, ['¿QUÉ DECIRLE', 'A TU HIJO', 'ANTES DE JUGAR?'], 'con Lizzy Cardona', 'portada_reel3_antes_de_jugar'))
    print(thumb('4422', ['¿LE ESTOY ENSEÑANDO', 'MEDIOCRIDAD?'], 'EDUMENTE · CON LIZZY CARDONA', 'miniatura_youtube_A'))
    print(thumb('4422', ['LO QUE NO SALE', 'EN EL MARCADOR.'], 'EDUMENTE · CON LIZZY CARDONA', 'miniatura_youtube_B'))
