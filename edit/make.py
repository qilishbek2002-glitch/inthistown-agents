"""EDIT: epizod JSON -> tayyor Shorts (1080x1920 MP4).
  python make.py episodes/0001.json           to'liq video -> out/0001.mp4
  python make.py episodes/0001.json --sheet   faqat kadrlar varag'i -> out/0001.jpg
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, subprocess, threading
from pathlib import Path
import numpy as np
from scipy.io import wavfile
HERE = Path(__file__).parent; ROOT = HERE.parent; SR = 24000; FPS = 24
K = Path(os.environ.get('FACELESS_HOME', Path.home() / '.faceless-shorts')) / 'kokoro'
SETS = {'street', 'porch', 'square', 'school', 'home', 'mars'}

def check(ep):
    e = []; L = ep['lines']; words = sum(len(l['text'].split()) for l in L)
    if not L[0]['text'].lower().startswith('in this town'): e.append('birinchi qator "In this town" bilan boshlansin')
    if not 55 <= words <= 125: e.append(f"so'zlar soni {words}, 55-125 bo'lsin")
    if not 5 <= len(ep['title']) <= 95: e.append('title 5-95 belgi')
    for i, l in enumerate(L):
        if l.get('set', 'street') not in SETS: e.append(f'{i}: set')
        for a in l.get('actors', []):
            if a['who'] not in ep['cast']: e.append(f"{i}: cast'da yo'q: {a['who']}")
    if e: raise SystemExit('EPIZOD XATO: ' + '; '.join(e))

def voice(ep):
    from kokoro_onnx import Kokoro
    k = Kokoro(str(K / 'kokoro-v1.0.onnx'), str(K / 'voices-v1.0.bin')); buf = [np.zeros(int(.12 * SR), np.float32)]; n = len(buf[0])
    for l in ep['lines']:
        l['t0'] = n / SR if l is not ep['lines'][0] else 0
        x, sr = k.create(l.get('say', l['text']), voice=l.get('voice', ep.get('voice', 'am_michael')), speed=l.get('speed', ep.get('speed', 1.05)), lang='en-us')
        i = np.where(np.abs(x) > .008)[0]; x = x[max(0, i[0] - 240):i[-1] + 900].astype(np.float32); x *= .8 / np.abs(x).max()
        l['v0'], l['v1'] = n / SR, (n + len(x)) / SR; g = np.zeros(int(l.get('gap', .16) * SR), np.float32); buf += [x, g]; n += len(x) + len(g); l['t1'] = n / SR
    v = np.concatenate(buf); h = SR // FPS; e = np.array([np.sqrt(np.mean(v[i:i + h] ** 2)) for i in range(0, len(v), h)]); ep['env'] = [round(float(x), 3) for x in np.minimum(1, e / (np.percentile(e, 95) + 1e-6))]
    return v

def score(ep, n):
    """musiqa va effektlar: hammasi shu yerda sintez qilinadi, mualliflik huquqi muammosi yo'q"""
    t = np.arange(n) / SR; m = np.zeros(n); r = np.random.default_rng(ep.get('seed', 1)); mood = ep.get('music', 'mystery')
    ch = {'mystery': [[110, 130.8, 164.8], [98, 123.5, 146.8], [87.3, 110, 130.8], [82.4, 103.8, 123.5]], 'fun': [[130.8, 164.8, 196], [146.8, 174.6, 220], [98, 123.5, 146.8], [130.8, 164.8, 196]], 'sad': [[110, 130.8, 164.8], [87.3, 110, 130.8], [130.8, 155.6, 196], [98, 116.5, 146.8]], 'tense': [[82.4, 98, 123.5], [87.3, 103.8, 130.8], [82.4, 98, 123.5], [77.8, 92.5, 116.5]], 'warm': [[130.8, 164.8, 196], [110, 130.8, 164.8], [87.3, 110, 130.8], [98, 123.5, 146.8]]}[mood]
    B = 3.2
    for i in range(int(n / SR / B) + 1):
        a = int(i * B * SR); b = min(n, a + int(B * 1.25 * SR)); q = np.arange(max(0, b - a)) / SR
        if len(q) < 10: continue
        w = np.minimum(1, q / .7) * np.minimum(1, (q[-1] - q) / .7)
        for f in ch[i % 4]: m[a:b] += .05 * w * (np.sin(2 * np.pi * f * q) + .5 * np.sin(2 * np.pi * f * 1.004 * q) + .25 * np.sin(4 * np.pi * f * q))
        for j in range(8):
            p = a + int(j * B / 8 * SR); d = min(n - p, int(.5 * SR))
            if d > 10: z = np.arange(d) / SR; f = ch[i % 4][[0, 2, 1, 2, 0, 1, 2, 1][j]] * 4; m[p:p + d] += .035 * np.exp(-z * 7) * np.sin(2 * np.pi * f * z)
    def add(at, x, g):
        p = int(max(0, at) * SR); x = x[:max(0, n - p)]; m[p:p + len(x)] += g * x
    for i, l in enumerate(ep['lines']):
        q = np.arange(int(.22 * SR)) / SR
        if i: add(l['t0'] - .1, np.convolve(r.normal(size=len(q)), np.ones(9) / 9, 'same') * np.sin(np.pi * q / .22) ** 2, .16)
        s = l.get('sfx')
        if s == 'boom': q = np.arange(int(1.6 * SR)) / SR; add(l['t0'], np.sin(2 * np.pi * (38 * q + 9 * (1 - np.exp(-q * 9)))) * np.exp(-q * 2.6), .6)
        if s == 'lock':
            for d in (0, .11): q = np.arange(int(.08 * SR)) / SR; add(l['t0'] + .25 + d, r.normal(size=len(q)) * np.exp(-q * 70), .35)
        if s == 'ding': q = np.arange(int(1.2 * SR)) / SR; add(l['t0'] + .1, (np.sin(2 * np.pi * 1318 * q) + .5 * np.sin(2 * np.pi * 1976 * q)) * np.exp(-q * 4), .16)
        if s == 'wind': q = np.arange(int((l['t1'] - l['t0']) * SR)) / SR; add(l['t0'], np.convolve(r.normal(size=len(q)), np.ones(60) / 60, 'same') * np.sin(np.pi * q / q[-1]), .5)
    return m

def ass(ep, p):
    ts = lambda s: f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'
    o = ['[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: A,Poppins Black,92,&H00FFFFFF,&H00181014,&H96000000,1,1,9,4,2,80,80,520\n[Events]\nFormat: Layer,Start,End,Style,Text']
    for l in ep['lines']:
        w = l['text'].split(); c = np.cumsum([0] + [len(re.sub(r'\W', '', x)) + 1.6 + 2.2 * bool(re.search(r'[.,!?…:]$', x)) for x in w]); T = l['v0'] + (l['v1'] - l['v0']) * c / c[-1]
        g = []; cur = []
        for i, x in enumerate(w):
            cur.append(i)
            if len(cur) == 3 or re.search(r'[.,!?…:]"?$', x) or sum(len(w[j]) for j in cur) > 13: g.append(cur); cur = []
        if cur: g.append(cur)
        for a in g:
            for i in a:
                s = ' '.join((r'{\c&H3DD3FF&}' + w[j] + r'{\c&HFFFFFF&}') if j == i else w[j] for j in a).upper().replace(r'{\C&H', r'{\c&H')
                pop = r'{\fscx88\fscy88\t(0,90,\fscx100\fscy100)}' if i == a[0] else ''
                o.append(f'Dialogue: 0,{ts(T[i])},{ts(T[i + 1] if i != g[-1][-1] else l["t1"])},A,{pop}{s}')
    p.write_text('\n'.join(o), encoding='utf-8')

async def frames(ep, times, sink, workers=2):
    from playwright.async_api import async_playwright
    H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE)); H.log_message = lambda *a: None
    class Q(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a, **k): super().__init__(*a, directory=str(HERE), **k)
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Q); threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = await b.new_page(); err = []; pg.on('pageerror', lambda e: err.append(str(e)))
        await pg.goto(f'http://127.0.0.1:{srv.server_port}/town.html'); await pg.wait_for_function('window.ready', timeout=20000); await pg.evaluate('e=>load(e)', ep)
        for t in times:
            d = await pg.evaluate('t=>shot(t)', t)
            if err: raise SystemExit('SAHNA XATO: ' + err[0])
            sink(base64.b64decode(d.split(',')[1]))
        await b.close()
    srv.shutdown()

def main():
    a = argparse.ArgumentParser(); a.add_argument('episode'); a.add_argument('--sheet', action='store_true'); a = a.parse_args()
    ep = json.loads(Path(a.episode).read_text(encoding='utf-8')); check(ep); out = ROOT / 'out'; out.mkdir(exist_ok=True); N = Path(a.episode).stem; v = voice(ep); dur = len(v) / SR; print(f'{dur:.1f} s')
    if dur > 58: raise SystemExit('58 soniyadan uzun, matnni qisqartiring')
    if a.sheet:
        T = [l['t0'] + (l['t1'] - l['t0']) * f for l in ep['lines'] for f in (.3, .85)]; ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-i', '-', '-vf', f'scale=270:-2,tile=8x{-(-len(T) // 8)}', '-frames:v', '1', str(out / f'{N}.jpg')], stdin=subprocess.PIPE)
        asyncio.run(frames(ep, T, ff.stdin.write)); ff.stdin.close(); ff.wait(); return
    s = score(ep, len(v)); e = np.convolve(np.abs(v), np.ones(2400) / 2400, 'same'); mix = v + s * (1 - .55 * np.minimum(1, e / .06)); wavfile.write(out / f'{N}.wav', SR, (np.tanh(mix) * 32000).astype(np.int16)); ass(ep, out / f'{N}.ass')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-i', str(out / f'{N}.wav'), '-vf', f"scale=1080:1920:flags=lanczos,ass={out / (N + '.ass')}", '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out / f'{N}.mp4')], stdin=subprocess.PIPE)
    asyncio.run(frames(ep, [i / FPS for i in range(int(dur * FPS))], ff.stdin.write)); ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg xato')
    print(out / f'{N}.mp4', round((out / f'{N}.mp4').stat().st_size / 1e6, 1), 'MB')
if __name__ == '__main__': main()
