"""Convierte un plano ya renderizado en un dibujo a lápiz sobre papel que tiembla como hecho a mano.

blender -b -noaudio -P escena.py -- final A          el plano en 3D, como siempre
blender -b -noaudio -P escena.py -- trazo A          las guías de las líneas (formas y bordes)
uv run --with opencv-python-headless dibujo.py A     deja el plano dibujado en cuadros/

--nace 1.5        el dibujo se traza solo durante los primeros 1,5 s, empezando por la hoja en blanco
--a3d 6.5 1.2     desde el segundo 6,5 del vídeo, y durante 1,2 s, el dibujo se convierte en 3D (plano a 60)
--color .35       0 = solo lápiz; 1 = lápices de colores muy cargados
El 3D original se guarda en cuadros_3d/: se puede repetir las veces que haga falta con otros valores.
Se ejecuta dentro de la carpeta del proyecto (la de escena.py)."""
import argparse, glob, json, os, shutil, sys
import cv2, numpy as np
FPS = 60; CADA = 6            # una pose cada 6 fotogramas (10 por segundo): se nota la mano; el 3D sigue a 60
TINTA = np.array([58, 48, 46], np.float32); PAPEL = np.array([214, 232, 240], np.float32)   # azul, verde, rojo

def lee(r): return cv2.imdecode(np.fromfile(r, np.uint8), cv2.IMREAD_COLOR)
def guarda(r, im): cv2.imencode('.jpg', im, [1, 93])[1].tofile(r)
def escalon(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def ruido(h, w, grano, semilla):
    """manchas suaves de 0 a 1, de unos `grano` píxeles"""
    r = np.random.default_rng(semilla).random((max(2, int(h / grano) + 2), max(2, int(w / grano) + 2)), np.float32)
    return cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC)
def tiembla(im, fuerza, semilla):
    h, w = im.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); g = w / 12
    return cv2.remap(im, X + fuerza * (ruido(h, w, g, semilla) - .5) * 2, Y + fuerza * (ruido(h, w, g, semilla + 1) - .5) * 2, 1, borderMode=1)

def lineas(guia):
    """borde de cada pieza (grueso) y pliegues dentro de ella (fino), de 0 a 1"""
    g = cv2.GaussianBlur(guia, (0, 0), .7).astype(np.float32) / 255
    d = lambda c: np.hypot(cv2.Sobel(c, cv2.CV_32F, 1, 0), cv2.Sobel(c, cv2.CV_32F, 0, 1))
    borde = cv2.dilate(escalon(d(g[..., 0]), .03, .10), np.ones((2, 2), np.uint8)); pliegue = escalon(np.maximum(d(g[..., 1]), d(g[..., 2])), .45, 1.2)
    L = np.maximum(borde, .75 * pliegue); junto = cv2.GaussianBlur(L, (0, 0), guia.shape[1] / 90)
    return L * (1 - .55 * escalon(junto, .30, .60))      # donde se amontonan (una cara pequeña), el lápiz va más flojo

def rayado(luz, semilla):
    """sombra hecha con rayas: cuanto más oscuro, más capas cruzadas"""
    h, w = luz.shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); S = np.zeros((h, w), np.float32); e = w / 720
    for n, (ang, tope) in enumerate(((.80, .50), (-.62, .30), (.12, .16))):
        onda = (X * np.cos(ang) + Y * np.sin(ang)) / (7.5 * e) + 1.6 * ruido(h, w, w / 9, semilla + 10 * n)
        S = np.maximum(S, escalon(.5 + .5 * np.sin(2 * np.pi * onda), .45, .95) * escalon(tope - luz, 0, .16))
    return S * (.78 + .22 * ruido(h, w, w / 5, semilla + 5))      # la mano no aprieta siempre igual

_papel = {}
def papel(h, w):
    if (h, w) not in _papel:
        fibra = .5 * ruido(h, w, 2.2, 1) + .3 * ruido(h, w, 5, 2) + .2 * ruido(h, w, 90, 3); _papel[h, w] = (fibra - fibra.mean()) / fibra.std()
    return _papel[h, w]

def lamina(im3d, guia, semilla=0, color=0., trazado=1.):
    """una imagen 3D + su guía -> la misma imagen dibujada. trazado: 0 = hoja en blanco, 1 = dibujo terminado"""
    h, w = im3d.shape[:2]; guia = cv2.resize(guia, (w, h)); e = w / 720; P = papel(h, w)
    base = cv2.bilateralFilter(im3d, 7, 40, 7); luz = cv2.GaussianBlur(cv2.cvtColor(base, cv2.COLOR_BGR2GRAY), (0, 0), 6 * e).astype(np.float32) / 255      # sombreado por zonas: los ojos y la boca quedan limpios
    a, b = np.percentile(luz, (2, 97)); luz = np.clip((luz - a) / max(b - a, .15), 0, 1)
    L = lineas(guia); trazo = np.maximum(tiembla(L, 2.6 * e, 100 + semilla), .5 * tiembla(L, 5.5 * e, 500 + semilla))   # dos pasadas de lápiz que no coinciden
    sombra = .62 * rayado(luz, 900 + semilla)
    if trazado < 1:
        orden = .55 * escalon(np.linalg.norm(np.stack(np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h)), 2), axis=2), 0, 1.45).astype(np.float32) + .45 * ruido(h, w, w / 7, 77)
        trazo = trazo * escalon(trazado * 1.75 - orden, 0, .12); sombra = sombra * escalon(trazado * 1.75 - .62 - orden, 0, .2)
    grano = np.clip(1 - .20 * np.clip(P + .3, 0, 3), .35, 1); tinta = np.clip(np.maximum(trazo, sombra) * grano, 0, 1)[..., None]
    hoja = PAPEL * (1 + .022 * P[..., None])
    if color: c = color * (escalon(trazado * 1.75 - .7 - orden, 0, .2)[..., None] if trazado < 1 else 1) * (.72 + .28 * grano[..., None]); hoja = hoja * (1 - c) + (hoja / 255) * tiembla(base, 5 * e, 300 + semilla).astype(np.float32) * 1.12 * c
    return np.clip(hoja * (1 - .92 * tinta) + TINTA * .92 * tinta, 0, 255).astype(np.uint8)

def funde(dibujo, im3d, k):
    """k de 0 a 1: el 3D sube por la hoja como tinta que empapa el papel"""
    h, w = dibujo.shape[:2]; orden = .76 * np.linspace(1, 0, h, dtype=np.float32)[:, None] + .24 * (.7 * ruido(h, w, w / 6, 41) + .3 * ruido(h, w, w / 30, 42)); f = k * 1.25 - orden
    m = escalon(f, 0, .10)[..., None]; filo = (escalon(f, -.03, .03) * (1 - escalon(f, .03, .12)))[..., None]
    return np.clip((dibujo * (1 - m) + im3d * m) * (1 - .30 * filo), 0, 255).astype(np.uint8)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('plano'); p.add_argument('--color', type=float, default=0.); p.add_argument('--nace', type=float, default=0.); p.add_argument('--a3d', type=float, nargs=2, metavar=('SEGUNDO', 'DURA')); a = p.parse_args()
    q = [x for x in json.load(open('planos.json')) if x[0] == a.plano]
    if not q: sys.exit(f'no hay ningún plano {a.plano}')
    _, i, f, fps = q[0]
    if a.a3d and fps != 60: sys.exit('para convertirlo en 3D, el plano tiene que ir a 60')
    ini, fin = round(i * FPS), round(f * FPS); os.makedirs('cuadros_3d', exist_ok=True); r = lambda d, k: os.path.join(d, f'f{k:05d}.jpg'); g = lambda k: os.path.join('trazos', f'g{k:05d}.png')
    for k in range(ini, fin):
        if os.path.exists(r('cuadros', k)) and not os.path.exists(r('cuadros_3d', k)): shutil.copy2(r('cuadros', k), r('cuadros_3d', k))
    poses = range(ini, fin, CADA); falta = [k for k in poses if not (os.path.exists(r('cuadros_3d', k)) and os.path.exists(g(k)))]
    if falta: sys.exit(f'faltan {len(falta)} poses (la primera, {falta[0]}): lanza «final {a.plano}» y «trazo {a.plano}»')
    n = 0
    for j, h in enumerate(poses):
        A, B = lee(r('cuadros_3d', h)), lee(g(h)); trazado = min(1, (h - ini) / FPS / a.nace) if a.nace else 1; ya = None
        for k in range(h, min(h + CADA, fin)):
            t = k / FPS; c = (t - a.a3d[0]) / a.a3d[1] if a.a3d else 0
            if c >= 1: shutil.copy2(r('cuadros_3d', k), r('cuadros', k)); continue
            if ya is None: ya = lamina(A, B, (j % 4) * 7, a.color, trazado)
            guarda(r('cuadros', k), funde(ya, lee(r('cuadros_3d', k)), c) if c > 0 else ya); n += 1
    print(f'plano {a.plano}: {n} fotogramas dibujados')
if __name__ == '__main__': main()
