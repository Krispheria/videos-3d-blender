"""Del render al vídeo: palabras de la voz, fotogramas intermedios y montaje con música y subtítulos.

uv run --with faster-whisper montar.py palabras voz.mp3 --guion guion.txt -> palabras.json (texto y segundo de cada palabra)
uv run --with librosa montar.py pulsos cancion.mp3      -> pulsos.json (velocidad, golpes y silencios de la canción)
uv run --with opencv-python-headless montar.py medir         -> malos.json (los que hay que dibujar de verdad)
uv run --with opencv-python-headless montar.py video --voz voz.mp3 --musica musica.mp3 --salida video.mp4
Se ejecuta dentro de la carpeta del proyecto (la de escena.py). Necesita ffmpeg."""
import argparse, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
FPS = 60

def ruta(d, k): return os.path.join(d, f'f{k:05d}.jpg')
def plan():
    P = json.load(open('planos.json')); return P, round(P[0][1] * FPS), round(P[-1][2] * FPS)
def faltan():
    """fotogramas sin dibujar, con sus dos vecinos. Si falta un vecino, el render no está completo"""
    P, _, _ = plan(); r = []; roto = []
    for n, a, b, _f in P:
        i, f = round(a * FPS), round(b * FPS)
        for k in range(i, f):
            if os.path.exists(ruta('cuadros', k)): continue
            if k > i and k < f - 1 and os.path.exists(ruta('cuadros', k - 1)) and os.path.exists(ruta('cuadros', k + 1)): r.append(k)
            else: roto.append((n, k))
    if roto: sys.exit(f'faltan {len(roto)} fotogramas por dibujar (el primero, {roto[0][1]}, del plano {roto[0][0]}): vuelve a lanzar «final», sigue por donde iba')
    return r

def lee(k):
    import cv2, numpy as np
    return cv2.imdecode(np.fromfile(ruta('cuadros', k), np.uint8), cv2.IMREAD_COLOR)   # así admite rutas con acentos en Windows
def flujo(a, b):
    import cv2
    g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setUseSpatialPropagation(True)
    return d.calc(g[0], g[1], None), d.calc(g[1], g[0], None)
def lados(a, b):
    """la imagen del medio vista desde la de antes y desde la de después"""
    import cv2, numpy as np
    h, w = a.shape[:2]; f, g = flujo(a, b); X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    m = lambda i, q, s, modo=1: cv2.remap(i, X + s * q[..., 0], Y + s * q[..., 1], modo, borderMode=1)
    fm, gm = m(f, f, -.5), m(g, g, -.5); A, B = m(a, fm, -.5, 2), m(b, gm, -.5, 2)
    ea = np.linalg.norm(fm + m(g, fm, .5), axis=2); eb = np.linalg.norm(gm + m(f, gm, .5), axis=2); wa, wb = np.exp(-ea) + 1e-3, np.exp(-eb) + 1e-3
    return A, B, cv2.GaussianBlur((wa / (wa + wb)).astype(np.float32), (0, 0), 1.5)[..., None]
def medio(k):
    import numpy as np
    A, B, p = lados(lee(k - 1), lee(k + 1)); return np.clip(A * p + B * (1 - p), 0, 255).astype(np.uint8)
def nota(k):
    """píxeles (a 360 de ancho) en que las dos versiones no coinciden: ahí saldría un halo"""
    import cv2, numpy as np
    a, b = [cv2.resize(lee(q), (360, 640), interpolation=cv2.INTER_AREA) for q in (k - 1, k + 1)]; A, B, _ = lados(a, b)
    return k, int(cv2.erode((np.abs(A.astype(int) - B).max(2) > 45).astype(np.uint8), np.ones((2, 2), np.uint8)).sum())

def medir(a):
    F = faltan()
    with ThreadPoolExecutor(4) as p: r = list(p.map(nota, F))
    M = sorted(k for k, n in r if n > a.limite); json.dump(M, open('malos.json', 'w'))
    print(f'{len(F)} intermedios; {len(M)} saldrían mal.', 'Dibújalos con: escena.py -- malos' if M else 'Se puede montar.')

def con_guion(W, guion):
    """deja los tiempos de la voz y pone las palabras del guion: el transcriptor escribe «ida» donde se dice «IA»"""
    from difflib import SequenceMatcher
    G = [g for g in re.sub(r'\[[^\]]*\]', ' ', guion).split() if re.search(r'\w', g)]; n = lambda x: re.sub(r'\W', '', x).lower(); R = []
    for _, i, j, k, l in SequenceMatcher(None, [n(w[0]) for w in W], [n(g) for g in G], False).get_opcodes():
        if k == l: continue
        if i == j: a = b = W[i - 1][2] if i else 0.; b = max(a + .05, W[i][1] if i < len(W) else a + .3)
        else: a, b = W[i][1], W[j - 1][2]
        if j - i == l - k: R += [[g, w[1], w[2]] for g, w in zip(G[k:l], W[i:j])]
        else: L = sum(len(g) for g in G[k:l]); c = a; R += [[g, round(c, 3), round(c := c + (b - a) * len(g) / L, 3)] for g in G[k:l]]
    return R

def palabras(a):
    from faster_whisper import WhisperModel
    import numpy as np
    x = subprocess.run(['ffmpeg', '-loglevel', 'error', '-nostdin', '-i', a.voz, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    seg, _ = WhisperModel(a.modelo, device='cpu', compute_type='int8').transcribe(np.frombuffer(x, np.float32), language=a.idioma, word_timestamps=True)
    W = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in seg for w in s.words]
    if a.guion: W = con_guion(W, open(a.guion, encoding='utf-8').read())
    json.dump(W, open('palabras.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print(len(W), 'palabras:', ' '.join(w[0] for w in W))

def pulsos(a):
    """segundo de cada golpe, golpes fuertes (los que más suben) y silencios de la canción"""
    import librosa, numpy as np
    x = subprocess.run(['ffmpeg', '-loglevel', 'error', '-nostdin', '-i', a.cancion, '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    y = np.frombuffer(x, np.float32); o = librosa.onset.onset_strength(y=y, sr=22050); _, b = librosa.beat.beat_track(onset_envelope=o, sr=22050, units='frames'); t = librosa.frames_to_time(b, sr=22050)
    if len(t) < 4: sys.exit('no se oye un compás claro en esta canción')
    f = np.array([o[max(0, k - 2):k + 3].max() for k in b]); fuerte = [round(float(s), 3) for s, v in zip(t, f) if v > np.percentile(f, 80)]
    r = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]; bajo = 20 * np.log10(r + 1e-6) < 20 * np.log10(np.percentile(r, 90) + 1e-6) - 26; S = []; i = None
    for k, q in enumerate(list(bajo) + [False]):
        if q and i is None: i = k
        elif not q and i is not None:
            if (k - i) * 512 / 22050 > .18: S.append([round(i * 512 / 22050, 2), round(k * 512 / 22050, 2)])
            i = None
    d = dict(bpm=round(60 / float(np.median(np.diff(t))), 1), dura=round(len(y) / 22050, 2), pulsos=[round(float(s), 3) for s in t], fuertes=fuerte, silencios=S); json.dump(d, open('pulsos.json', 'w'))
    print(f"{d['bpm']} pulsos por minuto; {len(t)} golpes, {len(fuerte)} fuertes; silencios: {S}")

def subtitulos(W, color, fuente, tam):
    """de una a tres palabras a la vez, con la que suena en color"""
    G = []; g = []
    for i, w in enumerate(W):
        g.append(w); sig = W[i + 1] if i + 1 < len(W) else None
        if len(g) == 3 or not sig or re.search(r'[.,;:!?…]$', w[0]) or sig[1] - w[2] > .4: G.append(g); g = []
    T = lambda s: f'{int(s // 3600)}:{int(s // 60 % 60):02d}:{s % 60:05.2f}'; h = color.lstrip('#'); c = f'&H{h[4:]}{h[2:4]}{h[:2]}&'.upper(); L = []
    limpio = lambda s: s.replace('\\', '').replace('{', '(').replace('}', ')')
    for n, g in enumerate(G):
        tope = G[n + 1][0][1] if n + 1 < len(G) else g[-1][2] + .4
        for i, w in enumerate(g):
            fin = g[i + 1][1] if i + 1 < len(g) else min(w[2] + .25, tope)
            L.append(f'Dialogue: 0,{T(w[1])},{T(max(fin, w[1] + .03))},S,,0,0,0,,' + ' '.join((r'{\c' + c + '}' + limpio(q[0]) + r'{\c&HFFFFFF&}') if j == i else limpio(q[0]) for j, q in enumerate(g)))
    open('subtitulos.ass', 'w', encoding='utf-8').write('[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n'
        f'Style: S,{fuente},{tam},&H00FFFFFF,&H00151515,&H80000000,-1,1,5,2,2,90,90,470\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n' + '\n'.join(L) + '\n')

def volumen(f):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', t)
    if not m: sys.exit(f'no se puede leer el audio de {f}')
    return float(m[-1])

def video(a):
    import cv2
    F = set(faltan()); _, ini, fin = plan(); dur = (fin - ini) / FPS; h, w = lee(ini).shape[:2]
    if a.voz and os.path.exists('palabras.json') and not a.sin_subtitulos: subtitulos(json.load(open('palabras.json', encoding='utf-8')), a.color, a.fuente, a.tam); sub = ',ass=subtitulos.ass'
    else: sub = ''
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-']; fa = ''; n = 1
    if a.voz: cmd += ['-i', a.voz]; fa += f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,apad[v];'; n += 1
    if a.musica:
        g = (volumen(a.voz) - a.debajo if a.voz else -16) - volumen(a.musica); cmd += ['-stream_loop', '-1', '-i', a.musica]
        fa += f'[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g:.1f}dB,afade=t=in:d=0.3,afade=t=out:st={max(0, dur - 1.5):.2f}:d=1.5[m];'
    mez = {(1, 1): '[v][m]amix=inputs=2:duration=first:normalize=0,', (1, 0): '[v]', (0, 1): '[m]'}.get((bool(a.voz), bool(a.musica)))
    fv = f'[0:v]scale=1080:1920:flags=lanczos{sub},format=yuv420p[o]'
    cmd += ['-filter_complex', fa + (mez + 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a];' if mez else '') + fv, '-map', '[o]'] + (['-map', '[a]', '-c:a', 'aac', '-b:a', '192k'] if mez else [])
    cmd += ['-t', f'{dur:.3f}', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-movflags', '+faststart', a.salida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        with ThreadPoolExecutor(4) as ex:
            for i in range(ini, fin, 32):       # de 32 en 32 para no llenar la memoria
                for im in ex.map(lambda k: medio(k) if k in F else lee(k), range(i, min(i + 32, fin))): p.stdin.write(im.tobytes())
        p.stdin.close()
    except BrokenPipeError: pass
    if p.wait(): sys.exit('ffmpeg ha fallado: mira el mensaje de arriba')
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.salida], capture_output=True, text=True).stdout)
    print(f'{a.salida}: {d:.2f} s (el plan pide {dur:.2f}), {len(F)} intermedios calculados')
    if a.voz and a.debajo < 10: print('AVISO: con la música a menos de 10 LU de la voz cuesta entender lo que se dice')

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='orden', required=True)
q = s.add_parser('palabras'); q.add_argument('voz'); q.add_argument('--guion'); q.add_argument('--modelo', default='small'); q.add_argument('--idioma', default='es')
q = s.add_parser('pulsos'); q.add_argument('cancion')
q = s.add_parser('medir'); q.add_argument('--limite', type=int, default=220)
q = s.add_parser('video'); q.add_argument('--voz'); q.add_argument('--musica'); q.add_argument('--salida', default='video.mp4'); q.add_argument('--debajo', type=float, default=12.); q.add_argument('--color', default='#ffc95c')
q.add_argument('--fuente', default='Arial'); q.add_argument('--tam', type=int, default=84); q.add_argument('--sin-subtitulos', action='store_true')
a = p.parse_args(); globals()[a.orden](a)
