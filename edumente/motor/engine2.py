"""Base de Reels Edumente (guía aprobada): arranque justo en la voz, pausas > 0,3 s recortadas dejando 0,1 s,
tomas multicámara con encuadre alterno para disimular cortes, audio limpio con DeepFilterNet.
Salida: build2/<reel>_BASE.mp4 + build2/<reel>_timeline.json"""
import json, os, sys, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E
from camtime import off

BASE = E.BASE
B2 = f'{BASE}/build2'
os.makedirs(B2, exist_ok=True)
VOICE = f'{BASE}/audio/voice_df.wav' if os.path.exists(f'{BASE}/audio/voice_df.wav') else f'{BASE}/audio/voice48k.wav'
GAP, AIR = 0.30, 0.10


def words_in(a, b):
    return E.words_for(a, b)


def split_shot(a, b):
    """parte una toma en tramos con voz, quitando silencios > GAP"""
    ws = words_in(a, b)
    if not ws:
        return [(a, b)]
    pieces, s0 = [], max(a, ws[0]['s'] - AIR)
    for i in range(len(ws) - 1):
        if ws[i + 1]['s'] - ws[i]['e'] > GAP:
            pieces.append((s0, ws[i]['e'] + AIR)); s0 = ws[i + 1]['s'] - AIR
    pieces.append((s0, min(b, ws[-1]['e'] + AIR)))
    return [(x, y) for x, y in pieces if y - x > 0.12]


def render(reel, idx, a, b, cam, f):
    out = f'{B2}/{reel}_p{idx:03d}.mp4'
    if os.path.exists(out):
        return out
    x, y, w, h = E.crop(cam, f)
    ct = E.to_cam(cam, a)
    wav_t = a + off('cam1', a + 6.63)
    vf = f'crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos,fps=30,{E.GRADE[cam]},setsar=1,format=yuv420p'
    E.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{ct:.3f}', '-i', f'http://127.0.0.1:8899/{E.SRC[cam]}',
           '-ss', f'{wav_t:.3f}', '-i', VOICE, '-t', f'{b - a:.3f}', '-map', '0:v', '-map', '1:a', '-vf', vf,
           '-af', 'afade=t=in:d=0.012,areverse,afade=t=in:d=0.012,areverse',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-colorspace', 'bt709', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', '-shortest', out])
    return out


def toggle(cam, f):
    if cam == 'cam3':
        return 'cam1', 'n'
    return cam, ('p' if f == 'n' else 'n')


def render_local(reel, idx, parent, a0, a, b, zoom, ext=0.0):
    """recorta un tramo de una toma ya renderizada (sin volver a Drive); zoom = acercamiento digital"""
    out = f'{B2}/{reel}_p{idx:03d}.mp4'
    if os.path.exists(out):
        return out
    wav_t = a + off('cam1', a + 6.63)
    vf = 'fps=30,setsar=1,format=yuv420p'
    if ext:
        vf += f',tpad=stop_mode=clone:stop_duration={ext:.3f}'
    if zoom:
        vf = 'scale=1242:2208:flags=lanczos,crop=1080:1920:81:70,' + vf
    E.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{a - a0:.3f}', '-i', parent,
           '-ss', f'{wav_t:.3f}', '-i', VOICE, '-t', f'{b - a + ext:.3f}', '-map', '0:v', '-map', '1:a', '-vf', vf,
           '-af', 'afade=t=in:d=0.012,areverse,afade=t=in:d=0.012,areverse',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-color_primaries', 'bt709', '-color_trc', 'bt709',
           '-colorspace', 'bt709', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2', out])
    return out


def build(reel):
    R = json.load(open(f'{E.B}/reels.json'))[reel]
    flat, pi = [], 0
    for si, seg in enumerate(R['segmentos']):
        for j, (a, b, cam, f) in enumerate(seg):
            flat.append({'a': a, 'b': b, 'cam': cam, 'f': f, 'parent': f'{E.B}/{reel}_s{pi:02d}.mp4', 'seg': si, 'first': j == 0}); pi += 1
    # tramos continuos (cambios de cámara sin salto de tiempo)
    runs = []
    for s_ in flat:
        if runs and abs(runs[-1][-1]['b'] - s_['a']) < 1e-3 and runs[-1][-1]['seg'] == s_['seg']:
            runs[-1].append(s_)
        else:
            runs.append([s_])
    plan, seg_cuts, last_seg = [], [], 0
    for run in runs:
        A, Bn = run[0]['a'], run[-1]['b']
        if run[0]['seg'] != last_seg:
            seg_cuts.append(len(plan)); last_seg = run[0]['seg']
        for k, (x, y) in enumerate(split_shot(A, Bn)):
            for s_ in run:
                xa, yb = max(x, s_['a']), min(y, s_['b'])
                if yb - xa < 0.08:
                    continue
                pause_cut = bool(plan) and abs(plan[-1][1] - xa) > 1e-3 and plan[-1][4] == s_['parent']
                zoom = (not plan[-1][6]) if pause_cut and yb - xa > 0.2 else False
                plan.append((xa, yb, s_['cam'], s_['f'], s_['parent'], s_['a'], zoom))
    EXT = {'reel2': 0.40, 'reel3': 0.40}.get(reel, 0.0)  # deja terminar la última palabra bajo el fundido de cierre
    files, tl, t = [], [], 0.0
    for i, (a, b, cam, f, parent, a0, zoom) in enumerate(plan):
        files.append(render_local(reel, i, parent, a0, a, b, zoom, EXT if i == len(plan) - 1 else 0.0))
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', files[-1]],
                                 capture_output=True, text=True).stdout)
        tl.append({'a': a, 'b': b, 'cam': cam, 'f': f, 'zoom': zoom, 'o': t, 'd': d}); t += d
    lst = f'{B2}/{reel}_list.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in files))
    out = f'{B2}/{reel}_BASE.mp4'
    E.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c:v', 'copy', '-c:a', 'aac',
           '-b:a', '256k', '-movflags', '+faststart', out])
    # palabras: asignadas al tramo donde cae su punto medio
    words = []
    allw = []
    for run in runs:
        allw += words_in(run[0]['a'], run[-1]['b'])
    for w in allw:
        mid = (w['s'] + w['e']) / 2
        for s_ in tl:
            if s_['a'] - 0.02 <= mid <= s_['b'] + 0.02:
                words.append({'w': w['w'], 's': max(w['s'], s_['a']) - s_['a'] + s_['o'], 'e': min(w['e'], s_['b']) - s_['a'] + s_['o']}); break
    words.sort(key=lambda w: w['s'])
    cuts = [tl[i]['o'] for i in seg_cuts]
    json.dump({'shots': tl, 'cuts': cuts, 'dur': t, 'words': words}, open(f'{B2}/{reel}_timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print(reel, 'base', round(t, 2), 's,', len(plan), 'tomas,', len(cuts), 'saltos de tema')


def reaudio(reel, voice):
    """reconstruye la pista de audio de la base con otra voz (mismos cortes)"""
    TL = json.load(open(f'{B2}/{reel}_timeline.json'))
    parts = []
    for i, s in enumerate(TL['shots']):
        a = s['a']; wav_t = a + off('cam1', a + 6.63)
        p = f'{B2}/{reel}_a{i:03d}.wav'
        E.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{wav_t:.3f}', '-i', voice, '-t', f"{s['d']:.3f}",
               '-af', 'afade=t=in:d=0.012,areverse,afade=t=in:d=0.012,areverse', '-ar', '48000', '-ac', '2', '-c:a', 'pcm_s16le', p])
        parts.append(p)
    lst = f'{B2}/{reel}_alist.txt'; open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    tmp = f'{B2}/{reel}_BASE_tmp.mp4'
    E.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{B2}/{reel}_BASE.mp4', '-f', 'concat', '-safe', '0', '-i', lst,
           '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', tmp])
    os.replace(tmp, f'{B2}/{reel}_BASE.mp4'); print(reel, 'audio reemplazado')


if __name__ == '__main__':
    if sys.argv[1] == 'reaudio':
        for r in sys.argv[3:]: reaudio(r, sys.argv[2])
    else:
        for r in sys.argv[1:]: build(r)
