"""Motor de edición de Reels Edumente: multicámara, vertical 9:16, subtítulos palabra a palabra,
disolvencias sutiles entre momentos, audio limpio y normalizado."""
import json, subprocess, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camtime import to_cam, off

BASE = os.path.dirname(os.path.abspath(__file__))
B = f'{BASE}/build'
SRC = {'cam1': '1-6m_rupTXR1-jIAl19bhI33CveW8qujv', 'cam2': '1plZfH_taGCdtlxN_nnqPypTqQxa1jYd2',
       'cam3': '14D1cZwSYbOYmOWSp_2yYivoGBHF3k1zd'}
FPS = '30000/1001'
XF = 0.20  # disolvencia entre momentos (s)

# Encuadres verticales sobre el 4K (x0, y0, w, h)
def crop(cam, f):
    W9 = 1215
    if cam == 'cam1':
        return (1452, 104, 1012, 1800) if f == 'p' else (1351, 0, W9, 2160)
    if cam == 'cam2':
        return (1395, 61, 1012, 1800) if f == 'p' else (1294, 0, W9, 2160)
    if cam == 'cam3':
        return (2353, 350, 900, 1600) if f == 'c' else (529, 390, 900, 1600)
GRADE = {  # igualación suave de color entre cámaras
    'cam1': 'eq=contrast=1.04:saturation=1.06:gamma=0.99',
    'cam2': 'eq=contrast=1.02:saturation=1.03',
    'cam3': 'eq=contrast=1.05:saturation=1.06:gamma=0.98',
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1500:])

def render_shot(reel, i, a, b, cam, f):
    out = f'{B}/{reel}_s{i:02d}.mp4'
    if os.path.exists(out):
        return out
    x, y, w, h = crop(cam, f)
    ct = to_cam(cam, a)
    dur = b - a
    wav_t = a + off('cam1', a + 6.63)
    vf = (f'crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos,fps={FPS},'
          f'{GRADE[cam]},setsar=1,format=yuv420p')
    run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{ct:.3f}', '-i', f'http://127.0.0.1:8899/{SRC[cam]}',
         '-ss', f'{wav_t:.3f}', '-i', f'{BASE}/audio/voice48k.wav', '-t', f'{dur:.3f}',
         '-map', '0:v', '-map', '1:a', '-vf', vf,
         '-af', 'afade=t=in:d=0.015,areverse,afade=t=in:d=0.015,areverse',
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2',
         '-shortest', out])
    return out

# --- subtítulos ---
FIX = [(r'\bMactu\b', 'Maktub'), (r'\bresen\b', 'RCN'), (r'\bwin\b', 'Win'), (r'\bdespien\b', 'ESPN'),
       (r'\bWingsports\b', 'Win Sports'), (r'\bLizy\b', 'Lizzy'), (r'\bCamil\b', 'Camilo'),
       (r'\bEnregarte\b', 'entregarte'), (r'\badsequio\b', 'obsequio'), (r'\bdesmirar\b', 'de admirar'),
       (r'\bdecís\b', 'dicen'), (r'^se me dieron$', 'se me dio')]

def words_for(a, b):
    D = json.load(open(f'{BASE}/tx/reels_tx.json'))
    ws = []
    for key in D:
        for sg in D[key]:
            for w in sg['words']:
                ins = min(w['e'], b) - max(w['s'], a)
                if ins >= 0.6 * max(w['e'] - w['s'], 0.01) and a - 0.03 <= w['s'] <= b - 0.04:
                    t = w['w'].strip()
                    for pat, rep in FIX:
                        t = re.sub(pat, rep, t)
                    ws.append({'w': t, 's': max(w['s'], a), 'e': min(w['e'], b)})
    ws.sort(key=lambda x: x['s'])
    out = []
    for w in ws:  # quitar duplicados de ventanas solapadas
        if out and abs(out[-1]['s'] - w['s']) < 0.05:
            continue
        out.append(w)
    # «destinado a hacer» -> «destinado a ser»
    for i in range(1, len(out)):
        if out[i]['w'].lower().startswith('hacer') and out[i - 1]['w'] == 'a' and i > 1 and out[i - 2]['w'].startswith('destinad'):
            out[i]['w'] = out[i]['w'].replace('hacer', 'ser')
    return out

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'

ACCENT = '&H005CD4FF'  # amarillo cálido (BGR) para la palabra activa

def ass_header():
    return """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat ExtraBold,66,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,0,0,1,3.2,2.2,2,90,90,520,1
Style: Hook,Montserrat ExtraBold,64,&H00FFFFFF,&H00FFFFFF,&H38141414,&H00000000,0,0,0,0,100,100,0,0,3,20,0,8,90,90,290,1
Style: Big,Montserrat ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,0,0,0,0,100,100,0,0,1,4,3,5,80,80,0,1
Style: Tag,Montserrat SemiBold,28,&H00FFFFFF,&H00FFFFFF,&H38141414,&H00000000,0,0,0,0,100,100,5,0,3,12,0,8,90,90,200,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def chunk(words):
    groups, cur = [], []
    for w in words:
        cur.append(w)
        txt = ' '.join(x['w'] for x in cur)
        end_punct = re.search(r'[.,?!…:;]$', w['w'])
        if len(cur) >= 3 or len(txt) >= 16 or end_punct:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups

def build(reel):
    R = json.load(open(f'{B}/reels.json'))[reel]
    segs = R['segmentos']
    seg_files, timeline = [], []  # timeline: (src_a, src_b, out_start)
    t_out = 0.0
    shot_i = 0
    for si, seg in enumerate(segs):
        parts = []
        seg_start = t_out
        for (a, b, cam, f) in seg:
            parts.append(render_shot(reel, shot_i, a, b, cam, f)); shot_i += 1
            timeline.append((a, b, t_out)); t_out += b - a
        sf = f'{B}/{reel}_seg{si}.mov'
        lst = f'{B}/{reel}_seg{si}.txt'
        open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
        run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sf])
        seg_files.append((sf, t_out - seg_start))
        if si < len(segs) - 1:
            t_out -= XF  # el siguiente segmento se solapa con la disolvencia
    total = t_out
    # disolvencias entre segmentos
    inputs, fc = [], []
    for sf, _ in seg_files:
        inputs += ['-i', sf]
    for k in range(len(seg_files)):
        fc.append(f'[{k}:v]fps={FPS},setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[n{k}]')
        fc.append(f'[{k}:a]aresample=48000,asetpts=PTS-STARTPTS[m{k}]')
    v, a_ = '[n0]', '[m0]'
    acc = seg_files[0][1]
    for k in range(1, len(seg_files)):
        offv = acc - XF
        fc.append(f'{v}[n{k}]xfade=transition=fade:duration={XF}:offset={offv:.3f}[v{k}]')
        fc.append(f'{a_}[m{k}]acrossfade=d={XF}:c1=tri:c2=tri[a{k}]')
        v, a_ = f'[v{k}]', f'[a{k}]'
        acc = acc + seg_files[k][1] - XF
    # subtítulos y textos
    ass = ass_header()
    title = R['titulo'].replace('\n', '\\N')
    ass += f'Dialogue: 2,{ts(0.15)},{ts(3.4)},Hook,,0,0,0,,{{\\fad(220,260)}}{title}\n'
    ass += f'Dialogue: 2,{ts(0.15)},{ts(3.4)},Tag,,0,0,0,,{{\\fad(220,260)}}EDUMENTE · CON LIZZY CARDONA\n'
    SUBS = []
    hl = R.get('frase_destacada')
    hl_out = None
    for (a, b, o) in timeline:
        ws = words_for(a, b)
        for w in ws:
            w['s'] += o - a; w['e'] += o - a
        KEEP = {'RCN', 'ESPN', 'Win', 'Sports', 'Lizzy', 'Camilo', 'Maktub', 'Navidad'}
        for i2, w in enumerate(ws):
            prev = ws[i2 - 1]['w'] if i2 else ''
            if i2 and not re.search(r'[.?!¿¡]$', prev) and w['w'][:1].isupper() and w['w'].strip('¿¡.,') not in KEEP:
                w['w'] = w['w'][0].lower() + w['w'][1:]
        groups = chunk(ws)
        shot_end = b - a + o
        for gi, g in enumerate(groups):
            limit = groups[gi + 1][0]['s'] if gi + 1 < len(groups) else shot_end
            for j, w in enumerate(g):
                st = w['s']; en = g[j + 1]['s'] if j + 1 < len(g) else min(g[-1]['e'] + 0.12, limit)
                en = max(en, st + 0.05)
                parts = []
                for k2, x in enumerate(g):
                    parts.append(f'{{\\c{ACCENT}}}{x["w"]}{{\\c&H00FFFFFF&}}' if k2 == j else x['w'])
                SUBS.append([st, en, " ".join(parts)])
        if hl and a <= hl[0] < b:
            hl_out = (hl[0] - a + o, hl[1] - a + o + 0.9)
    SUBS.sort(key=lambda e: e[0])
    for i3 in range(len(SUBS) - 1):
        SUBS[i3][1] = min(SUBS[i3][1], SUBS[i3 + 1][0])
    for st, en, txt in SUBS:
        if en - st > 0.03:
            ass += f'Dialogue: 1,{ts(st)},{ts(en)},Sub,,0,0,0,,{txt}\n'
    if hl_out:
        txt = hl[2].replace('\n', '\\N')
        ass += f'Dialogue: 3,{ts(hl_out[0])},{ts(hl_out[1])},Big,,0,0,0,,{{\\fad(180,240)\\pos(540,880)}}{txt}\n'
    open(f'{B}/{reel}.ass', 'w').write(ass)
    fc.append(f'{v}subtitles={B}/{reel}.ass,fade=t=in:st=0:d=0.25,fade=t=out:st={total - 0.45:.3f}:d=0.45[vo]')
    fc.append(f'{a_}afade=t=in:d=0.1,afade=t=out:st={total - 0.45:.3f}:d=0.45,loudnorm=I=-14:TP=-1.5:LRA=9[ao]')
    out = f'{B}/{reel}_edumente_9x16.mp4'
    run(['ffmpeg', '-loglevel', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[vo]', '-map', '[ao]',
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-r', FPS, out])
    print(reel, 'listo', round(total, 2), 's ->', out)
    return out

if __name__ == '__main__':
    for r in sys.argv[1:]:
        build(r)
