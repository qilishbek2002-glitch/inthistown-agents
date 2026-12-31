"""Uzun yotiq video (1920x1080): python3 edit/long.py episodes/long01.py [--sheet A B | --render | --mux | --thumb]
Epizod - Python fayl: S('matn', kamera, 'aktyorlar', 'buyumlar', ...). Render bo'laklab ketadi va to'xtasa davom etadi."""
import argparse, asyncio, base64, hashlib, functools, http.server, json, pickle, re, runpy, subprocess, sys, threading
from pathlib import Path
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, str(Path(__file__).parent)); import make as M
SR, FPS, W, H, SEG = M.SR, 24, 1280, 720, 480
num = lambda v: float(v) if re.fullmatch(r'-?\d*\.?\d+', v) else v
MOODS = {'calm', 'happy', 'sad', 'scared', 'angry', 'shock'}

def actor(s):
    t = s.split(); a = dict(who=t[0], x=float(t[1]), z=float(t[2]))
    for w in t[3:]:
        if '=' in w:
            k, v = w.split('=', 1); v = v.replace('~', ' ')
            if k == 'to': a['to'] = [float(q) for q in v.split(',')]
            elif k == 'look': a['look'] = {q[1:] if q[0] == '-' else q.split(':')[0]: False if q[0] == '-' else q.split(':')[1] for q in v.split(',')}
            else: a[k] = num(v)
        elif re.fullmatch(r'-?\d+', w): a['face'] = float(w)
        elif w in MOODS: a['mood'] = w
        else: a['act'] = w
    return a
def prop(s):
    t = s.split(); d = dict(type=t[0], x=float(t[1]), z=float(t[2]))
    for w in t[3:]:
        k, v = w.split('=', 1)
        d[k] = [float(q) for q in v.split(',')] if k == 'to' else v.replace('~', ' ').replace('|', '\n') if k == 'text' else num(v)
    return d

class Ep:
    def __init__(s): s.lines = []; s.sc = {}; s.last = ('', '')
    def SC(s, music=None, **k):
        s.sc = k; s.music = music or getattr(s, 'music', 'warm'); s.new = True
    def S(s, text, cam='push', actors=None, props=None, by=None, **k):
        if actors is None: actors = s.last[0]
        if props is None: props = s.last[1] if actors == s.last[0] else ''
        s.last = (actors, props); l = dict(text=text, cam=cam, zoom=1, **{}); l.update(s.sc); l.update(k); l['music'] = s.music
        l['actors'] = [actor(a) for a in actors.split(';') if a.strip()]; l['props'] = [prop(a) for a in props.split(';') if a.strip()]
        if by:
            l['voice'], l['speed'] = s.voices[by]
            for a in l['actors']:
                if a['who'] == by: a['talk'] = True
        s.lines.append(l)

def load(path):
    e = Ep(); g = runpy.run_path(path, init_globals=dict(S=e.S, SC=e.SC, E=e)); ep = dict(title=g['TITLE'], description=g['DESCRIPTION'], tags=g['TAGS'], cast=g['CAST'], seed=g.get('SEED', 3), voice=g['VOICE'][0], speed=g['VOICE'][1], lines=e.lines)
    for i, l in enumerate(ep['lines']):
        for a in l['actors']:
            if a['who'] not in ep['cast']: raise SystemExit(f"{i}: cast'da yo'q {a['who']}")
    return ep

def audio(ep, out):
    key = hashlib.md5(json.dumps([[l['text'], l.get('say'), l.get('voice'), l.get('speed'), l.get('gap')] for l in ep['lines']]).encode()).hexdigest()[:10]; f = out / f'voice_{key}.pkl'
    if f.exists(): v, tm, env = pickle.loads(f.read_bytes())
    else:
        v = M.voice(ep); env = ep['env']; tm = [[l[k] for k in ('t0', 't1', 'v0', 'v1')] for l in ep['lines']]; f.write_bytes(pickle.dumps((v, tm, env)))
    for l, t in zip(ep['lines'], tm): l['t0'], l['t1'], l['v0'], l['v1'] = t
    ep['env'] = env; return v

def mix(ep, v, p):
    n = len(v); s = np.zeros(n); L = ep['lines']; i = 0
    while i < len(L):
        j = i
        while j < len(L) and L[j]['music'] == L[i]['music']: j += 1
        a = int(L[i]['t0'] * SR); b = n if j == len(L) else int(L[j]['t0'] * SR)
        sub = [dict(l, t0=l['t0'] - a / SR, t1=l['t1'] - a / SR) for l in L[i:j]]; x = M.score(dict(lines=sub, music=L[i]['music'], seed=i + 1), b - a); s[a:b] += x; i = j
    e = np.convolve(np.abs(v), np.ones(2400) / 2400, 'same'); m = v + s * (1 - .6 * np.minimum(1, e / .06)); wavfile.write(p, SR, (np.tanh(m) * 32000).astype(np.int16))

def subs(ep, out, N):
    ts = lambda s: f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'; sr = lambda s: f'{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s % 1 * 1000):03d}'
    o = ['[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: A,Poppins,62,&H00FFFFFF,&H00181014,&H96000000,1,1,5,2,2,80,80,58\n[Events]\nFormat: Layer,Start,End,Style,Text']; q = []; n = 0
    for l in ep['lines']:
        w = l['text'].split(); c = np.cumsum([0] + [len(re.sub(r'\W', '', x)) + 1.6 + 2.2 * bool(re.search(r'[.,!?:]"?$', x)) for x in w]); T = l['v0'] + (l['v1'] - l['v0']) * c / c[-1]; g = []; cur = []
        for i, x in enumerate(w):
            cur.append(i); k = sum(len(w[j]) + 1 for j in cur)
            if k > 30 or (re.search(r'[.,!?:]"?$', x) and k > 14) or re.search(r'[.!?]"?$', x): g.append(cur); cur = []
        if cur: g.append(cur)
        for a in g:
            t0, t1, x = T[a[0]], (T[a[-1] + 1] if a is not g[-1] else l['t1']), ' '.join(w[j] for j in a); o.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},A,{x}'); n += 1; q.append(f'{n}\n{sr(t0)} --> {sr(t1)}\n{x}\n')
    (out / f'{N}.ass').write_text('\n'.join(o), encoding='utf-8'); (out / f'{N}.srt').write_text('\n'.join(q), encoding='utf-8')

async def shots(ep, jobs, w=W, h=H):
    """jobs: [(vaqtlar, sink)]"""
    from playwright.async_api import async_playwright
    class Q(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=str(M.HERE), **k)
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        for times, sink, done in jobs:
            pg = await b.new_page(); err = []; pg.on('pageerror', lambda e: err.append(str(e))); await pg.goto(f'http://127.0.0.1:{srv.server_port}/town.html?w={w}&h={h}'); await pg.wait_for_function('window.ready', timeout=30000); await pg.evaluate('e=>load(e)', ep)
            for t in times:
                try: d = await pg.evaluate('t=>shot(t,.93)', t)
                except Exception as x: raise SystemExit(f'SAHNA XATO t={t}: {err or x}')
                sink(base64.b64decode(d.split(',')[1]))
            done(); await pg.close()
        await b.close()
    srv.shutdown()

def main():
    a = argparse.ArgumentParser(); a.add_argument('ep'); a.add_argument('--sheet', nargs=2, type=int); a.add_argument('--render', action='store_true'); a.add_argument('--part', default='0/1'); a.add_argument('--mux', action='store_true'); a.add_argument('--info', action='store_true'); a = a.parse_args()
    N = Path(a.ep).stem; out = M.ROOT / 'out' / N; out.mkdir(parents=True, exist_ok=True); ep = load(a.ep); v = audio(ep, out); dur = len(v) / SR; L = ep['lines']; words = sum(len(l['text'].split()) for l in L); print(f'{len(L)} kadr, {words} soz, {dur / 60:.2f} daqiqa')
    if a.sheet:
        A, B = a.sheet; T = [l['t0'] + (l['t1'] - l['t0']) * .6 for l in L[A:B]]; f = out / f'sheet_{A:03d}.jpg'
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-i', '-', '-vf', f'scale=400:-2,tile=5x{-(-len(T) // 5)}:padding=4', '-frames:v', '1', str(f)], stdin=subprocess.PIPE); asyncio.run(shots(ep, [(T, ff.stdin.write, lambda: None)], 640, 360)); ff.stdin.close(); ff.wait(); print(f)
    if a.render:
        F = int(dur * FPS); i, n = map(int, a.part.split('/')); S = [k for k in range(0, F, SEG)][i::n]; vis = json.dumps([{k: x for k, x in l.items() if k not in ('text', 'music', 'sfx')} for l in L], sort_keys=True) + (M.HERE / 'town.html').read_text(); jobs = []
        for k in S:
            fr = range(k, min(F, k + SEG)); inn = [l for l in L if l['t1'] * FPS >= k and l['t0'] * FPS <= k + SEG]; hh = hashlib.md5((json.dumps([{q: x for q, x in l.items() if q not in ('text', 'music', 'sfx')} for l in inn], sort_keys=True) + (M.HERE / 'town.html').read_text()).encode()).hexdigest()[:8]; f = out / f'seg_{k:06d}_{hh}.mp4'
            if f.exists(): continue
            for old in out.glob(f'seg_{k:06d}_*'): old.unlink()
            class J:
                p = None
                def __init__(s, f): s.f = f
                def w(s, b):
                    s.p = s.p or subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', str(s.f.with_suffix('.tmp.mp4'))], stdin=subprocess.PIPE); s.p.stdin.write(b)
                def d(s): s.p.stdin.close(); assert s.p.wait() == 0; s.f.with_suffix('.tmp.mp4').rename(s.f); print(s.f.name, flush=True)
            j = J(f); jobs.append(([x / FPS for x in fr], j.w, j.d))
        asyncio.run(shots(ep, jobs)); print('RENDER TAYYOR', a.part)
    if a.mux:
        mix(ep, v, out / f'{N}.wav'); subs(ep, out, N); G = sorted(out.glob('seg_*[0-9a-f].mp4')); F = int(dur * FPS); assert len(G) == -(-F // SEG), (len(G), F); (out / 'list.txt').write_text('\n'.join(f"file '{g.name}'" for g in G))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-i', str(out / 'list.txt'), '-i', str(out / f'{N}.wav'), '-vf', f"scale=1920:1080:flags=lanczos,ass={out / (N + '.ass')}", '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '900k', '-bufsize', '5000k', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '48000', '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', str(out / f'{N}.mp4')], check=True); print(out / f'{N}.mp4', round((out / f'{N}.mp4').stat().st_size / 1e6, 1), 'MB')
if __name__ == '__main__': main()
