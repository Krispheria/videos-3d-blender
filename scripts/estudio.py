"""Estudio 3D para vídeos cortos en Blender (5.1 o superior), solo con formas simples.

Todo se mide en metros. El frente de personajes y muebles mira hacia -Y (hacia la cámara).
Cada plano es una función que monta la escena UNA vez y devuelve otra, f(t), que coloca todo
para el segundo t del vídeo. No hay claves de animación: el mismo t da siempre la misma imagen.
"""
import bpy, math, os, sys, json, time, random
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree

PI = math.pi
V = Vector
FPS = 60            # la línea de tiempo va a 60; un plano a 30 dibuja uno de cada dos fotogramas
ASIENTO = .34       # altura de asiento a la medida de la pierna del muñeco: más alto y los muslos se hunden
MESA = .62
MARCA = 'estudio3d' # etiqueta de todo lo que crea este fichero

# ------------------------------------------------------------------ tiempo y movimiento

def lim(x, a=0., b=1.): return max(a, min(b, x))
def suave(t, a, b):
    """0 antes de a, 1 después de b, con arranque y frenada suaves"""
    x = lim((t - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10)
def frena(t, a, b): x = lim((t - a) / (b - a)); return 1 - (1 - x) ** 4
def acelera(t, a, b): x = lim((t - a) / (b - a)); return x * x
def mezcla(a, b, k):
    if isinstance(a, dict): return {q: mezcla(a[q], b[q], k) for q in a}
    if isinstance(a, (tuple, list, Vector)): return tuple(p + (q - p) * k for p, q in zip(a, b))
    return a + (b - a) * k
def muelle(t, a, frec=3, freno=6):
    """llega a 1 pasándose un poco, como un muelle"""
    x = t - a; return 0. if x <= 0 else 1 - math.exp(-freno * x) * math.cos(2 * PI * frec * x)
def golpe(t, pulsos, dura=.18):
    """1 justo en cada golpe de la canción y baja hasta 0: para que algo lata, bote o se encienda a compás"""
    return max((1 - lim((t - p) / dura) for p in pulsos if p <= t < p + dura), default=0.) ** 2
def bote(t, a, dur, alto):
    """un salto: altura en el segundo t"""
    k = (t - a) / dur; return 4 * alto * k * (1 - k) if 0 < k < 1 else 0.

def salto(t, a, dur, alto):
    """(altura, aplasta) de un salto con peso: se estira en el aire y se chafa y tiembla al caer"""
    x = t - a - dur
    if t < a: return 0., .18 * suave(t, a - .16, a)          # coge impulso
    if x < 0: return bote(t, a, dur, alto), -.14
    return 0., .28 * math.exp(-7 * x) * math.cos(22 * x)
def saltitos(t, a, b, alto=.16, cada=.42):
    """(altura, aplasta, avance 0-1) para ir de un sitio a otro dando botes entre los segundos a y b"""
    n = max(1, round((b - a) / cada)); d = (b - a) / n
    if t <= a: return 0., .18 * suave(t, a - .16, a), 0.
    if t >= b: x = t - b; return 0., .28 * math.exp(-7 * x) * math.cos(22 * x), 1.
    i = int((t - a) / d); k = (t - a) / d - i; q = lim((k - .16) / .84)   # un momento en el suelo antes de cada bote
    return 4 * alto * q * (1 - q), (.20 * (1 - k / .16) if k < .16 else -.12), (i + q) / n

# ------------------------------------------------------------------ escena

_esc = [None]
def escena_actual(): return _esc[0] or bpy.context.scene
def _vivo(): return not bpy.app.background

def limpia(cielo='#eef2fa', fuerza=.9):
    """Escena nueva. En modo fondo reinicia Blender; con Blender abierto solo borra lo suyo,
    porque reiniciar desconectaría el MCP y cerraría el trabajo de la persona."""
    _mats.clear(); GRUPOS.clear(); CARAS.clear()
    if _vivo():
        for o in [o for o in bpy.data.objects if o.get(MARCA)]: bpy.data.objects.remove(o, do_unlink=True)
        for col in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves, bpy.data.worlds):
            for d in [d for d in col if d.get(MARCA) and d.users == 0]: col.remove(d)
        s = bpy.data.scenes.get(MARCA) or bpy.data.scenes.new(MARCA)
        for v in bpy.context.window_manager.windows: v.scene = s
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    _esc[0] = s; s.render.engine = 'CYCLES'
    s.view_settings.view_transform = 'Khronos PBR Neutral'
    w = _m(bpy.data.worlds.new('cielo')); s.world = w; w.use_nodes = True
    fondo = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    fondo.inputs[0].default_value = color(cielo); fondo.inputs[1].default_value = fuerza
    c = _m(bpy.data.cameras.new('camara')); co = _m(bpy.data.objects.new('camara', c)); s.collection.objects.link(co)
    s.camera = co; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.clip_start = .02; c.clip_end = 500
    return s

def _m(d): d[MARCA] = 1; return d

def _grafica(s):
    """usa la tarjeta gráfica si Blender la reconoce; BLENDER_CPU=1 obliga a ir por procesador"""
    s.cycles.device = 'CPU'
    if os.environ.get('BLENDER_CPU') == '1': return False
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for tipo in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'):
            try: p.compute_device_type = tipo
            except TypeError: continue
            p.refresh_devices(); ds = [d for d in p.devices if d.type == tipo]
            if ds:
                for d in p.devices: d.use = d.type == tipo
                s.cycles.device = 'GPU'; return True
    except Exception as e: print('sin gráfica:', e)
    return False

def calidad(s, ancho=720, alto=1280, muestras=None):
    """pocas muestras + limpieza de ruido: es lo que hace que quepa en un ordenador normal"""
    gpu = _grafica(s); r = s.render; r.resolution_x = ancho; r.resolution_y = alto; r.resolution_percentage = 100
    r.use_persistent_data = True; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 90
    c = s.cycles; c.samples = muestras or (12 if gpu else 4); c.use_adaptive_sampling = False
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = gpu; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'FAST'; c.denoising_quality = 'BALANCED' if gpu else 'FAST'
    c.max_bounces = 4; c.diffuse_bounces = 2 if gpu else 1; c.glossy_bounces = 2; c.transmission_bounces = 2
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.seed = 7
    return gpu

# ------------------------------------------------------------------ materiales

_mats = {}
def color(h):
    h = h.lstrip('#'); f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1,)
def mat(col='#ffffff', rugoso=.55, barniz=0., metal=0., luz=0.):
    """material por color; luz>0 hace que brille por sí mismo"""
    k = (col, rugoso, barniz, metal, luz)
    if k in _mats: return _mats[k]
    m = _m(bpy.data.materials.new('m' + col)); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value = color(col); b['Roughness'].default_value = rugoso; b['Metallic'].default_value = metal
    b['Coat Weight'].default_value = barniz
    if luz: b['Emission Color'].default_value = color(col); b['Emission Strength'].default_value = luz
    _mats[k] = m; return m
def imagen(ruta, luz=1.):
    """pantalla o cartel: una imagen (captura, dibujo) que brilla; se pone en la cara de una pantalla()"""
    m = _m(bpy.data.materials.new('img')); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.abspath(ruta), check_existing=True); i.extension = 'EXTEND'
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = .2
    t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = luz
    return m

# ------------------------------------------------------------------ formas

CARAS = {}    # nombre -> (punto, medio ancho, medio alto) de la cara o del robot, para avisar si sale cortado
GRUPOS = {}   # nombre -> objetos; 'personaje:' y 'mueble:' se comparan en la prueba de choques
_grupo = [None]
class grupo:
    """with grupo('mueble:sofa'): todo lo creado dentro queda apuntado para medir choques"""
    def __init__(s, n): s.n = n
    def __enter__(s): s.a = _grupo[0]; _grupo[0] = s.n
    def __exit__(s, *a): _grupo[0] = s.a

def pon_objeto(me, m=None, pos=(0, 0, 0), rot=(0, 0, 0), padre=None, nombre='o'):
    if m is not None and not me.materials: me.materials.append(m)
    o = _m(bpy.data.objects.new(nombre, me)); escena_actual().collection.objects.link(o)
    o.location = pos; o.rotation_euler = rot; o.parent = padre
    if _grupo[0]: GRUPOS.setdefault(_grupo[0], []).append(o)
    return o
def vacio(pos=(0, 0, 0), rot=(0, 0, 0), padre=None):
    """punto invisible del que cuelgan otras piezas"""
    o = _m(bpy.data.objects.new('punto', None)); escena_actual().collection.objects.link(o)
    o.location = pos; o.rotation_euler = rot; o.parent = padre; return o
def _malla(v, f, liso=True):
    me = _m(bpy.data.meshes.new('malla')); me.from_pydata(v, [], f); me.update()
    for p in me.polygons: p.use_smooth = liso
    return me

def caja(tam, m, pos=(0, 0, 0), rot=(0, 0, 0), borde=.02, padre=None):
    """caja centrada en pos con los bordes redondeados (borde en metros). El borde es lo que quita el aspecto de juguete sin acabar"""
    x, y, z = (q / 2 for q in tam); b = min(borde, x * .98, y * .98, z * .98); n = 3; v = []; idx = {}; f = []
    # esfera de 8 octavos estirada: cada octavo se lleva a su esquina
    A = 4 * (n + 1); L = 2 * (n + 1)
    for i in range(L):
        th = PI / 2 * (i if i <= n else i - 1) / n
        sz = 1 if i <= n else -1
        for j in range(A):
            c = j // (n + 1); ph = PI / 2 * (c + (j % (n + 1)) / n)
            sx = 1 if c in (0, 3) else -1; sy = 1 if c in (0, 1) else -1
            v.append((sx * (x - b) + b * math.sin(th) * math.cos(ph), sy * (y - b) + b * math.sin(th) * math.sin(ph), sz * (z - b) + b * math.cos(th)))
    for i in range(L - 1):
        for j in range(A): q = (j + 1) % A; f.append((i * A + j, (i + 1) * A + j, (i + 1) * A + q, i * A + q))
    f.append(tuple(range(A))); f.append(tuple((L - 1) * A + j for j in reversed(range(A))))
    me = _malla(v, f)
    for p in me.polygons:   # caras grandes planas, bordes lisos
        if p.area > 4 * b * b: p.use_smooth = False
    return pon_objeto(me, m, pos, rot, padre)

def esfera(r, m, pos=(0, 0, 0), escala=(1, 1, 1), rot=(0, 0, 0), padre=None, lados=32):
    v = [(0, 0, r)]; f = []; h = lados // 2
    for i in range(1, h):
        for j in range(lados): a = PI * i / h; b = 2 * PI * j / lados; v.append((r * math.sin(a) * math.cos(b), r * math.sin(a) * math.sin(b), r * math.cos(a)))
    v.append((0, 0, -r)); u = len(v) - 1
    for j in range(lados):
        q = (j + 1) % lados; f.append((0, 1 + j, 1 + q)); f.append((u, u - lados + q, u - lados + j))
        for i in range(h - 2): a = 1 + i * lados; f.append((a + j, a + lados + j, a + lados + q, a + q))
    o = pon_objeto(_malla(v, f), m, pos, rot, padre); o.scale = escala; return o

def torneado(perfil, m, pos=(0, 0, 0), rot=(0, 0, 0), padre=None, lados=32):
    """pieza de torno: perfil = [(radio, altura), ...] de abajo arriba. Tazas, lámparas, platos, cuerpos"""
    v = []; f = []
    for r, z in perfil:
        for j in range(lados): a = 2 * PI * j / lados; v.append((max(r, 1e-4) * math.cos(a), max(r, 1e-4) * math.sin(a), z))
    for i in range(len(perfil) - 1):
        for j in range(lados): q = (j + 1) % lados; f.append((i * lados + j, i * lados + q, (i + 1) * lados + q, (i + 1) * lados + j))
    f.append(tuple(reversed(range(lados)))); f.append(tuple((len(perfil) - 1) * lados + j for j in range(lados)))
    return pon_objeto(_malla(v, f), m, pos, rot, padre)
def capsula(r1, r2, largo, m, padre=None, lados=20):
    """tramo de brazo o pierna: del origen hacia +Z, radio r1 abajo y r2 arriba"""
    p = [(r1 * math.cos(a), r1 * math.sin(a)) for a in (-PI / 2 + PI / 2 * k / 6 for k in range(6))]
    p += [(r1, 0), (r2, largo)] + [(r2 * math.cos(a), largo + r2 * math.sin(a)) for a in (PI / 2 * k / 6 for k in range(1, 7))]
    return torneado(p, m, padre=padre, lados=lados)
def pantalla(ancho, alto, m, pos=(0, 0, 0), rot=(0, 0, 0), padre=None):
    """rectángulo vertical que mira a -Y, para una imagen()"""
    a, h = ancho / 2, alto / 2; me = _malla([(-a, 0, -h), (a, 0, -h), (a, 0, h), (-a, 0, h)], [(0, 1, 2, 3)], False)
    u = me.uv_layers.new()
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): u.data[i].uv = q
    return pon_objeto(me, m, pos, rot, padre)
def texto(s, tam, m, pos=(0, 0, 0), rot=(PI / 2, 0, 0), fondo=.03, fuente=None, padre=None):
    """letras con volumen. Ampliarlas en la hoja: algunas fuentes salen con cortes por dentro"""
    c = _m(bpy.data.curves.new('texto', 'FONT')); c.body = s; c.size = tam; c.extrude = fondo; c.bevel_depth = .012 * tam; c.bevel_resolution = 2
    c.align_x = 'CENTER'; c.align_y = 'CENTER'
    if fuente: c.font = bpy.data.fonts.load(os.path.abspath(fuente), check_existing=True)
    return pon_objeto(c, m, pos, rot, padre)

# ------------------------------------------------------------------ luz y cámara

def luz(pos, mira, tam, vatios, col='#ffffff'):
    """foco cuadrado grande = sombra suave. Una cálida de un lado y una fría del otro ya da volumen"""
    l = _m(bpy.data.lights.new('luz', 'AREA')); l.shape = 'DISK'; l.size = tam; l.energy = vatios; l.color = color(col)[:3]
    o = _m(bpy.data.objects.new('luz', l)); escena_actual().collection.objects.link(o); o.location = pos
    o.rotation_euler = (V(mira) - V(pos)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def bombilla(pos, vatios, col='#ffd9a0', r=.05):
    l = _m(bpy.data.lights.new('bombilla', 'POINT')); l.energy = vatios; l.color = color(col)[:3]; l.shadow_soft_size = r
    o = _m(bpy.data.objects.new('bombilla', l)); escena_actual().collection.objects.link(o); o.location = pos; o.visible_camera = False; return o
def camara(pos, mira, mm=35, enfoca=None, f=2.8, giro=0.):
    """se llama dentro de f(t), en cada fotograma. enfoca=punto desenfoca el resto"""
    o = escena_actual().camera; c = o.data; o.location = pos
    q = (V(mira) - V(pos)).to_track_quat('-Z', 'Y'); o.rotation_euler = (q @ Euler((0, 0, giro)).to_quaternion()).to_euler()
    c.lens = mm; c.dof.use_dof = enfoca is not None
    if enfoca is not None: c.dof.focus_distance = (V(enfoca) - V(pos)).length; c.dof.aperture_fstop = f

# ------------------------------------------------------------------ personaje

def _tramo(o, a, b):
    """lleva una cápsula de a hasta b"""
    o.location = a; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (b - a).to_track_quat('Z', 'Y')
def _codo(a, c, l1, l2, polo):
    """dónde cae la rodilla o el codo para que los tramos midan siempre lo mismo"""
    d = c - a; L = min(max(d.length, abs(l1 - l2) + .01), l1 + l2 - .002); u = d.normalized() if d.length > 1e-6 else V((0, 0, -1))
    c = a + u * L; x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - x * x, 0))
    p = polo - u * polo.dot(u); p = p.normalized() if p.length > 1e-6 else V((1, 0, 0))
    return a + u * x + p * h, c

class Persona:
    """Muñeco de 1,5 m con cabeza grande. Se coloca con pon(pos, giro, pose) en cada fotograma."""
    MUSLO, PIERNA, BRAZO, ANTEBRAZO = .30, .30, .23, .22
    def __init__(s, nombre='prota', piel='#e9b48f', ropa='#c8372d', pantalon='#27304a', zapato='#f3efe6', pelo='#241a17',
                 peinado='rizos', gafas=False, barba=False):
        with grupo('personaje:' + nombre):
            s.raiz = vacio(); s.tronco = vacio(padre=s.raiz); s.cab = vacio(padre=s.raiz)
            P, R, T, Z, H = mat(piel, .5), mat(ropa, .75), mat(pantalon, .75), mat(zapato, .5), mat(pelo, .7)
            torneado([(.03, -.10), (.13, -.085), (.165, -.03), (.17, .08), (.155, .22), (.135, .33), (.09, .39), (.02, .41)], R, padre=s.tronco)
            torneado([(.06, .36), (.055, .48)], P, padre=s.tronco)
            torneado([(.03, -.104), (.135, -.09), (.172, -.035), (.174, -.005), (.16, .0)], T, padre=s.tronco)
            s.p = {}
            for l in 'ID':
                s.p['muslo' + l] = capsula(.085, .075, s.MUSLO, T, s.raiz); s.p['pierna' + l] = capsula(.075, .06, s.PIERNA, T, s.raiz)
                s.p['brazo' + l] = capsula(.065, .058, s.BRAZO, R, s.raiz); s.p['ante' + l] = capsula(.058, .05, s.ANTEBRAZO, R, s.raiz)
                s.p['mano' + l] = esfera(.062, P, padre=s.raiz); s.p['pie' + l] = caja((.13, .24, .10), Z, borde=.045, padre=s.raiz)
            # cabeza: su punto de giro está en el cuello
            CARAS[nombre] = (s.cab, (0, 0, .20), .25, .25); c = s.cab; esfera(.235, P, (0, 0, .20), (1, .93, .95), padre=c)
            for x in (-1, 1): esfera(.05, P, (x * .232, .01, .18), (.6, 1, 1.1), padre=c)
            esfera(.028, P, (0, -.225, .165), padre=c, lados=20)
            s.ojos = []; s.parp = []
            for x in (-1, 1):
                esfera(.056, mat('#ffffff', .25), (x * .083, -.182, .215), (1, .55, 1.12), padre=c)
                s.ojos.append((x, esfera(.03, mat('#1c1512', .15, 1), (x * .083, -.207, .215), (1, .5, 1.1), padre=c)))
                s.parp.append(esfera(.0605, P, (x * .083, -.181, .215), (1.02, .62, 1.14), padre=c))
            s.cejas = [caja((.085, .02, .018), H, (x * .083, -.196, .305), borde=.008, padre=c) for x in (-1, 1)]
            s.boca = esfera(.045, mat('#5b1a1a', .4), (0, -.205, .105), (1, .35, .2), padre=c)
            s.sonrisa = [capsula(.0085, .0085, .034, mat('#7a3524', .5), c, 10) for _ in range(4)]
            if peinado == 'rizos':
                rnd = random.Random(4)
                for i in range(70):
                    a = i * 2.39996; h = 1 - i / 69 * 1.05; r = math.sqrt(max(0, 1 - h * h)); d = V((r * math.cos(a), r * math.sin(a), h))
                    if d.y < -.30 and d.z < .72: continue
                    esfera(.052 + .016 * rnd.random(), H, V((0, .012, .205)) + V((d.x * .232, d.y * .222, d.z * .235)), padre=c, lados=14)
            elif peinado in ('corto', 'melena'):
                esfera(.243, H, (0, .055, .245), (1.03, .92, .96), padre=c)
                for x, z, g in ((-.165, .345, .75), (-.085, .375, .45), (0, .385, .15), (.085, .378, -.25), (.16, .35, -.65)):   # flequillo peinado de lado
                    esfera(.075, H, (x, -.112 + 1.5 * x * x, z), (1.15, .62, .62), (0, g, 0), padre=c, lados=20)
                if peinado == 'melena':
                    esfera(.2, H, (0, .13, .02), (1.12, .55, 1.25), padre=c)
                    for x in (-1, 1): esfera(.075, H, (x * .222, .045, .07), (.62, 1, 2.3), (0, x * .08, 0), padre=c, lados=20)
                else:
                    for x in (-1, 1): esfera(.05, H, (x * .222, -.035, .245), (.5, .9, 1.2), padre=c, lados=16)
            if barba:
                for i in range(13):
                    a = PI * (i / 12 - .5) * 1.12
                    esfera(.048, H, (.205 * math.sin(a), -.185 * math.cos(a) + .012, .055 + .075 * abs(math.sin(a)) ** 2), padre=c, lados=14)
            if gafas:
                N = mat('#15181f', .25, .6)
                for x in (-1, 1):
                    for (dx, dz, w, h) in ((0, .062, .136, .015), (0, -.062, .136, .015), (.066, 0, .015, .136), (-.066, 0, .015, .136)):
                        caja((w, .018, h), N, (x * .092 + dx, -.236, .213 + dz), borde=.007, padre=c)
                    caja((.014, .22, .014), N, (x * .185, -.125, .235), (0, 0, x * -.22), borde=.006, padre=c)
                caja((.056, .018, .014), N, (0, -.238, .232), borde=.006, padre=c)
    def pon(s, pos=(0, 0, 0), giro=0., pose=None, mira=(0, 0), animo=1., boca=0., t=0.):
        """giro en radianes (0 = de frente). mira=(lado, arriba) de -1 a 1. animo: 1 contento, -1 triste. boca 0-1 abierta"""
        q = pose or de_pie(); s.raiz.location = pos; s.raiz.rotation_euler = (0, 0, giro)
        pel = V(q['pelvis']); s.tronco.location = pel; R = Euler(q['tronco']); s.tronco.rotation_euler = R; M = R.to_matrix()
        s.cab.location = pel + M @ V((0, 0, .44)); s.cab.rotation_euler = q['cabeza']
        for l, x in (('I', 1), ('D', -1)):
            a = pel + V((x * .085, 0, -.02)); k, c = _codo(a, V(q['pie' + l]) + V((0, .03, .06)), s.MUSLO, s.PIERNA, V((x * .15, -1, .25)))
            _tramo(s.p['muslo' + l], a, k); _tramo(s.p['pierna' + l], k, c)
            s.p['pie' + l].location = c + V((0, -.045, -.01)); s.p['pie' + l].rotation_euler = (q.get('punta' + l, 0), 0, x * .12)
            h = pel + M @ V((x * .165, 0, .31)); k, c = _codo(h, V(q['mano' + l]), s.BRAZO, s.ANTEBRAZO, V((x * .8, .8, -.5)))
            _tramo(s.p['brazo' + l], h, k); _tramo(s.p['ante' + l], k, c); s.p['mano' + l].location = c + (c - k).normalized() * .035
        for x, o in s.ojos: o.location = (x * .083 + .02 * mira[0], -.207, .215 + .02 * mira[1])
        ci = max(0, 1 - abs(((t + .7) % 3.3) - .1) / .09)        # parpadeo cada 3,3 s
        for o in s.parp: o.scale = (1.02, .62, 1.14) if ci > .5 else (.5, .3, .5)
        for x, o in zip((-1, 1), s.cejas): o.location.z = .305 + .012 * animo; o.rotation_euler = (0, x * (-.30 * animo if animo < 0 else -.04), 0)
        s.boca.scale = (1.15, .35, max(.02, .75 * boca)) if boca > .05 else (.01, .01, .01)
        pts = [V((.062 * x, -.203 + .012 * x * x, .108 + (.024 * animo) * (x * x - .5))) for x in (-1, -.5, 0, .5, 1)]
        for o, a, b in zip(s.sonrisa, pts, pts[1:]): _tramo(o, a, b); o.scale = (1, 1, (b - a).length / .034) if boca <= .05 else (.001,) * 3

def de_pie(t=0.):
    r = .006 * math.sin(2.2 * t)
    return dict(pelvis=(0, 0, .70 + r), tronco=(0, 0, 0), cabeza=(0, 0, 0), pieI=(.10, 0, .05), pieD=(-.10, 0, .05), manoI=(.27, -.05, .60 + r), manoD=(-.27, -.05, .60 + r))
def sentado(asiento=ASIENTO, t=0.):
    """asiento = altura del cojín. La cadera va encima y las rodillas por delante del borde"""
    z = asiento + .115; r = .005 * math.sin(2 * t)
    return dict(pelvis=(0, 0, z), tronco=(.04 + r, 0, 0), cabeza=(0, 0, 0), pieI=(.12, -.36, .05), pieD=(-.12, -.36, .05), manoI=(.15, -.24, z + .10), manoD=(-.15, -.24, z + .10))
def tecleando(asiento=ASIENTO, mesa=MESA, t=0., lejos=.50):
    q = sentado(asiento, t); q['tronco'] = (.12, 0, 0); q['cabeza'] = (.10, 0, 0)
    for l, x, w in (('I', 1, 0), ('D', -1, 1.9)): q['mano' + l] = (x * .085, -lejos, mesa + .085 + .012 * abs(math.sin(11 * t + w)))
    return q
def andando(t, ritmo=1.7):
    """paso en el sitio; mover también pos hacia delante a unos 0,42 m por zancada x ritmo"""
    a = 2 * PI * ritmo / 2 * t; q = de_pie(); q['pelvis'] = (0, 0, .675 + .018 * abs(math.sin(a)))
    for l, x, f in (('I', 1, 0), ('D', -1, PI)):
        q['pie' + l] = (x * .09, -.20 * math.sin(a + f), .05 + .09 * max(0, math.cos(a + f))); q['punta' + l] = -.35 * max(0, math.cos(a + f))
        q['mano' + l] = (x * .25, .17 * math.sin(a + f) - .03, .64)
    q['tronco'] = (.05, 0, .10 * math.sin(a)); return q
def saludando(t, base=None):
    q = dict(base or de_pie(t)); q['manoI'] = (.45 + .06 * math.sin(9 * t), -.08, q['pelvis'][2] + .56); return q
def celebrando(t):
    q = de_pie(t); z = .06 * abs(math.sin(6 * t)); q['pelvis'] = (0, 0, .67 + z)
    for l, x in (('I', 1), ('D', -1)): q['mano' + l] = (x * (.30 + .04 * math.sin(12 * t)), -.06, 1.37 + z); q['pie' + l] = (x * .12, 0, .05 + z * .8)
    return q
def abatido(base=None):
    q = dict(base or de_pie()); q['tronco'] = (.24, 0, 0); q['cabeza'] = (.34, 0, 0); return q

class Robot:
    """Agente de IA: un cubo blando de unos 40 cm con patas, brazos y antena"""
    def __init__(s, nombre='robot', col='#f08a5d', tam=.36):
        with grupo('personaje:' + nombre):
            s.raiz = vacio(); s.c = vacio(padre=s.raiz); C = mat(col, .45, .25); N = mat('#17181d', .2, .6); s.tam = tam; s.pie = []
            CARAS[nombre] = (s.c, (0, 0, tam * .60), tam * .55, tam * .45)
            caja((tam, tam * .86, tam * .82), C, (0, 0, tam * .60), borde=tam * .17, padre=s.c)
            s.ojo = [caja((tam * .10, tam * .05, tam * .2), N, (x * tam * .21, -tam * .425, tam * .66), borde=tam * .02, padre=s.c) for x in (-1, 1)]
            s.feliz = [caja((tam * .13, tam * .05, tam * .045), N, (x * tam * .21 + d * tam * .045, -tam * .425, tam * .68), (0, d * .75, 0), borde=tam * .015, padre=s.c) for x in (-1, 1) for d in (-1, 1)]
            caja((tam * .16, tam * .05, tam * .05), N, (0, -tam * .425, tam * .47), borde=tam * .02, padre=s.c)
            capsula(tam * .018, tam * .018, tam * .2, N, s.c, 10).location = (0, 0, tam)
            esfera(tam * .065, mat('#8ff0ff', .3, 0, 0, 2.5), (0, 0, tam * 1.24), padre=s.c, lados=20)
            for x in (-1, 1): s.pie.append(caja((tam * .2, tam * .26, tam * .22), C, (x * tam * .23, 0, tam * .11), borde=tam * .07, padre=s.raiz))
            s.brz = [capsula(tam * .075, tam * .085, tam * .2, C, s.c, 14) for _ in (0, 1)]
    def pon(s, pos=(0, 0, 0), giro=0., aplasta=0., feliz=False, brazos=0., t=0., escala=1.):
        """aplasta: -0.2 estirado, 0.2 chafado (para saltos). brazos: 0 abajo, 1 arriba"""
        s.raiz.location = pos; s.raiz.rotation_euler = (0, 0, giro); s.raiz.scale = (max(escala, .001),) * 3
        s.c.scale = (1 + aplasta * .5, 1 + aplasta * .5, 1 - aplasta); s.c.rotation_euler = (0, .03 * math.sin(3 * t), 0)
        for o in s.ojo: o.scale = (.001,) * 3 if feliz else (1, 1, .12 if ((t + 1.1) % 2.7) < .11 else 1)
        for o in s.feliz: o.scale = (1, 1, 1) if feliz else (.001,) * 3
        for x, o in zip((-1, 1), s.brz):
            a = V((x * s.tam * .48, 0, s.tam * .58)); d = V((x * .75, -.15, mezcla(-.75, .95, brazos) + .12 * math.sin(10 * t) * brazos)); _tramo(o, a, a + d)

# ------------------------------------------------------------------ decorado

def habitacion(ancho=4.2, fondo=3.6, alto=3.0, pared='#6f7f63', suelo='#8a5a3a', ventana=(.0, 1.45, 1.1, 1.0), techo=False):
    """cuarto abierto por delante. La pared del fondo está en y=fondo/2. ventana=(x, z, ancho, alto) o None"""
    W = mat(pared, .85); g = .12; y = fondo / 2 + g / 2; a = ancho / 2
    n = 12; an = ancho / n     # tablas del suelo
    for i in range(n): caja((an - .006, fondo + 1.6, .05), mat(suelo if i % 2 else _tono(suelo, .9), .5, .15), (-a + an * (i + .5), -.8, -.025), borde=.006)
    if ventana:
        x, z, w, h = ventana
        for (cx, cz, sx, sz) in ((-a + (x - w / 2 + a) / 2, alto / 2, x - w / 2 + a, alto), (a - (a - x - w / 2) / 2, alto / 2, a - x - w / 2, alto),
                                 (x, (z - h / 2) / 2, w, z - h / 2), (x, (alto + z + h / 2) / 2, w, alto - z - h / 2)):
            caja((sx, g, sz), W, (cx, y, cz), borde=1e-5)
        B = mat('#f1ece0', .5)
        for (cx, cz, sx, sz) in ((x, z + h / 2, w + .1, .07), (x, z - h / 2, w + .2, .07), (x - w / 2, z, .07, h), (x + w / 2, z, .07, h), (x, z, .035, h), (x, z, w, .035)):
            caja((sx, g + (.10 if sz == .07 and cz < z else .03), sz), B, (cx, y - .02, cz), borde=.01)
    else: caja((ancho, g, alto), W, (0, y, alto / 2), borde=.002)
    for x in (-1, 1): caja((g, fondo, alto), W, (x * (a + g / 2), 0, alto / 2), borde=.002)
    caja((ancho, .03, .11), mat('#f1ece0', .5), (0, fondo / 2 - .015, .055), borde=.008)
    if techo: caja((ancho + .2, fondo, .08), mat('#e8e3d6', .9), (0, 0, alto + .04), borde=.002)
def _tono(h, k): return '#' + ''.join(f'{int(lim(int(h[i:i + 2], 16) * k, 0, 255)):02x}' for i in (1, 3, 5))
def sofa(pos=(0, 0, 0), giro=0., col='#2f8f9d', ancho=1.7, asiento=ASIENTO):
    """asiento en `asiento` m de alto; el borde delantero queda en y = pos.y - 0,34"""
    with grupo('mueble:sofa'):
        e = vacio(pos, (0, 0, giro)); C = mat(col, .85); D = mat(_tono(col, .82), .85)
        caja((ancho, .74, asiento - .20), D, (0, .06, .06 + (asiento - .20) / 2), borde=.05, padre=e)
        for x in (-1, 1):
            caja((ancho / 2 - .02, .68, .16), C, (x * ancho / 4, 0, asiento - .08), borde=.06, padre=e)
            caja((ancho / 2 - .03, .18, .46), C, (x * ancho / 4, .36, asiento + .19), (-.14, 0, 0), borde=.07, padre=e)
            caja((.18, .80, asiento + .17), D, (x * (ancho / 2 + .07), .06, (asiento + .17) / 2 + .04), borde=.075, padre=e)
    return e
def mesa(pos=(0, 0, 0), giro=0., tam=(1.3, .62, MESA), col='#b9793f'):
    with grupo('mueble:mesa'):
        e = vacio(pos, (0, 0, giro)); C = mat(col, .45, .2); w, d, h = tam; caja((w, d, .05), C, (0, 0, h - .025), borde=.015, padre=e)
        for x in (-1, 1):
            for y in (-1, 1): caja((.055, .055, h - .05), C, (x * (w / 2 - .06), y * (d / 2 - .06), (h - .05) / 2), borde=.012, padre=e)
    return e
def silla(pos=(0, 0, 0), giro=0., col='#8b5a30', asiento=ASIENTO):
    """el respaldo queda en +Y, a la espalda de quien se sienta"""
    with grupo('mueble:silla'):
        e = vacio(pos, (0, 0, giro)); C = mat(col, .5, .15); caja((.44, .42, .05), C, (0, .02, asiento - .025), borde=.018, padre=e)
        for x in (-1, 1):
            for y in (-1, 1): caja((.045, .045, asiento - .05), C, (x * .185, .02 + y * .17, (asiento - .05) / 2), borde=.01, padre=e)
            caja((.045, .045, .50), C, (x * .185, .235, asiento + .22), borde=.012, padre=e)
        for z in (.20, .40): caja((.34, .03, .09), C, (0, .235, asiento + z), borde=.012, padre=e)
    return e
def portatil(pos=(0, 0, 0), giro=0., brillo='#7fb4ff', img=None):
    """pos = centro de la base, apoyada en la mesa; la pantalla mira hacia -Y"""
    e = vacio(pos, (0, 0, giro)); G = mat('#c9ced8', .3, .3, .6); caja((.36, .25, .018), G, (0, 0, .009), borde=.007, padre=e)
    for i in range(4): caja((.29, .028, .006), mat('#1b1d24', .5), (0, .06 - .036 * i, .020), borde=.002, padre=e)
    p = vacio((0, .125, .02), (-.24, 0, 0), e); caja((.36, .014, .24), G, (0, .008, .12), borde=.006, padre=p)
    pantalla(.335, .215, imagen(img, 1.2) if img else mat(brillo, .3, 0, 0, 1.6), (0, -.0005, .12), padre=p); return e
def lampara_pie(pos=(0, 0, 0), vatios=28):
    with grupo('mueble:lampara'):
        e = vacio(pos); N = mat('#2a2b31', .4); torneado([(.15, 0), (.15, .02), (.02, .035), (.013, .05), (.013, 1.28)], N, padre=e)
        torneado([(.19, 1.20), (.13, 1.47)], mat('#ffe2ad', .8, 0, 0, 1.3), padre=e)
    bombilla(V(pos) + V((0, 0, 1.55)), vatios * .5); bombilla(V(pos) + V((0, 0, 1.12)), vatios); return e
def alfombra(pos=(0, 0, 0), radio=.95, cols=('#b8352c', '#efe6d2', '#d9a441')):
    for i, c in enumerate(cols): r = radio * (1 - .27 * i); torneado([(r, 0), (r, .012 + .003 * i), (r - .01, .016 + .003 * i)], mat(c, .95), pos, lados=64)
def abeto(pos=(0, 0, 0), alto=1.6, luces=True, nevado=False):
    e = vacio(pos); torneado([(alto * .05, 0), (alto * .04, alto * .2)], mat('#6b4428', .8), padre=e); rnd = random.Random(2)
    for i in range(4):
        r = alto * (.31 - .062 * i); z = alto * (.14 + .19 * i); torneado([(r * .9, z), (r, z + .02 * alto), (r * .35, z + alto * .23), (.004, z + alto * .32)], mat('#2c6b45', .85), padre=e, lados=14)
        if nevado: torneado([(r * .72, z + alto * .105), (r * .37, z + alto * .235), (.004, z + alto * .33)], mat('#f4f8ff', .8), padre=e, lados=14)
        if luces:
            for k in range(7 - i): a = 2 * PI * k / (7 - i) + i * .6; esfera(alto * .017, mat(rnd.choice(('#ffd35c', '#ff6b5c', '#6cc7ff')), .3, 0, 0, 3), (r * math.cos(a), r * math.sin(a), z + .035 * alto), padre=e, lados=12)
    if luces: esfera(alto * .04, mat('#ffd35c', .3, 0, 0, 3), (0, 0, alto * 1.04), padre=e, lados=16)
    return e
class Nieve:
    """copos en una caja de aire. pon(t) en cada fotograma"""
    def __init__(s, centro=(0, 4, 1.5), tam=(8, 4, 5), n=160, r=.018):
        rnd = random.Random(9); s.c = centro; s.tam = tam; o = esfera(r, mat('#ffffff', .6, 0, 0, .8), lados=8); s.o = [o]
        for _ in range(n - 1): s.o.append(pon_objeto(o.data))
        s.d = [(rnd.random(), rnd.random(), rnd.random(), .35 + .4 * rnd.random(), rnd.random() * 6) for _ in s.o]
    def pon(s, t):
        for o, (x, y, z, v, w) in zip(s.o, s.d):
            h = (z - v * t / s.tam[2]) % 1; o.location = (s.c[0] + (x - .5) * s.tam[0] + .10 * math.sin(1.3 * t + w), s.c[1] + (y - .5) * s.tam[1], s.c[2] + (h - .5) * s.tam[2])
def casita(pos=(0, 0, 0), pared='#c9b98f', tejado='#9b3b30', nevada=True):
    """fachada para el plano de fuera: 3 m de ancho, frente en y = pos.y - 1,2, ventana encendida a la derecha de la puerta"""
    e = vacio(pos); W = mat(pared, .85); B = mat('#f5f0e4', .6); caja((3, 2.4, 1.9), W, (0, 0, .95), borde=.03, padre=e)
    pon_objeto(_malla([(-1.5, -1.19, 1.88), (1.5, -1.19, 1.88), (0, -1.19, 3.05), (-1.5, 1.19, 1.88), (1.5, 1.19, 1.88), (0, 1.19, 3.05)], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (1, 4, 5, 2)], False), W, padre=e)
    a = math.atan2(1.17, 1.5); L = 2.28
    for x in (-1, 1):       # dos faldones de teja y, encima, la nieve
        n = V((x * math.sin(a), 0, math.cos(a))); c = V((x * .86, 0, 2.38))
        caja((L, 2.9, .10), mat(tejado, .8), c + n * .06, (0, x * a, 0), borde=.03, padre=e)
        if nevada: caja((L - .10, 2.94, .11), mat('#f4f8ff', .9), c + n * .15, (0, x * a, 0), borde=.05, padre=e)
    caja((.34, .34, .95), mat('#8a4b3c', .9), (.85, .2, 2.95), borde=.02, padre=e); caja((.42, .42, .12), mat('#f4f8ff' if nevada else '#6e3a2e', .9), (.85, .2, 3.45), borde=.05, padre=e)
    caja((.76, .07, 1.36), B, (-.65, -1.2, .68), borde=.02, padre=e); caja((.62, .08, 1.25), mat('#1f7f86', .5, .2), (-.65, -1.22, .63), borde=.02, padre=e); esfera(.035, mat('#e8c25a', .3, 0, 1), (-.44, -1.28, .62), padre=e, lados=14)
    caja((.95, .06, .80), B, (.65, -1.2, 1.0), borde=.02, padre=e); caja((.80, .04, .65), mat('#ffcf7a', .5, 0, 0, 1.5), (.65, -1.225, 1.0), borde=.005, padre=e)
    for w, h in ((.035, .65), (.80, .035)): caja((w, .03, h), B, (.65, -1.25, 1.0), borde=.006, padre=e)
    esfera(.17, mat('#ffcf7a', .5, 0, 0, 1.5), (0, -1.19, 2.42), (1, .12, 1), padre=e)
    bombilla(V(pos) + V((.65, -1.7, 1.0)), 12); return e
def suelo(col='#f1f3f8', tam=120, rugoso=.8): return pon_objeto(_malla([(-tam / 2, -tam / 2, 0), (tam / 2, -tam / 2, 0), (tam / 2, tam / 2, 0), (-tam / 2, tam / 2, 0)], [(0, 1, 2, 3)], False), mat(col, rugoso))

# ------------------------------------------------------------------ choques

def _arbol(objs, dg):
    v, f = [], []
    for o in objs:
        if o.type != 'MESH' or o.hide_render: continue
        M = o.evaluated_get(dg).matrix_world
        if min(M.to_scale()) < .02: continue
        b = len(v); v += [M @ q.co for q in o.data.vertices]; f += [tuple(i + b for i in p.vertices) for p in o.data.polygons]
    return v, BVHTree.FromPolygons(v, f) if f else None
def _dentro(p, arbol, dirs):
    """está dentro si en dos de tres direcciones el rayo cruza la superficie un número impar de veces"""
    k = 0
    for u in dirs:
        c = 0; q = p.copy()
        while c < 40:
            h = arbol.ray_cast(q, u)
            if h[0] is None: break
            c += 1; q = h[0] + u * 1e-5
        k += c % 2
    return k >= 2
def choques(tolera=.01):
    """centímetros que cada personaje se mete en un mueble o en otro personaje, tal como está la escena"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); dirs = [V(d).normalized() for d in ((.31, .52, .79), (-.71, .2, .67), (.1, -.9, .42))]; sale = []
    A = {n: [(o, _arbol([o], dg)) for o in os_] for n, os_ in GRUPOS.items() if n.split(':')[0] in ('personaje', 'mueble')}
    for n, piezas in A.items():
        if not n.startswith('personaje:'): continue
        for m, otras in A.items():
            if m == n or (m.startswith('personaje:') and m < n): continue
            peor = 0
            for _, (vs, _a) in piezas:
                for _, (_v, arb) in otras:
                    if arb is None: continue
                    for p in vs:
                        c = arb.find_nearest(p, max(peor, tolera) + .25)
                        if c[0] is None or c[3] <= max(peor, tolera) or (p - c[0]).dot(c[1]) >= 0: continue
                        if _dentro(p, arb, dirs): peor = c[3]
            if peor: sale.append((n.split(':')[1], m.split(':')[1], round(peor * 100, 1)))
    return sale
def ocupa(nombre):
    """sitio que ocupa ahora mismo un mueble o personaje: 'x de .. a .., y de .. a ..' en metros"""
    C = [o.matrix_world @ V(b) for n, os_ in GRUPOS.items() if n.split(':')[1] == nombre for o in os_ if min(o.matrix_world.to_scale()) > .02 for b in o.bound_box]
    return ', '.join(f'{e} de {min(c[i] for c in C):.2f} a {max(c[i] for c in C):.2f}' for i, e in enumerate('xyz'))

# ------------------------------------------------------------------ mandos

def guia(s, ruta):
    """imagen auxiliar para dibujo.py: rojo y verde = hacia dónde mira cada superficie; azul = qué pieza es"""
    m = bpy.data.materials.get('guia')
    if not m:
        m = _m(bpy.data.materials.new('guia')); m.use_nodes = True; N = m.node_tree; N.nodes.clear(); n = N.nodes.new; une = N.links.new
        g = n('ShaderNodeNewGeometry'); v = n('ShaderNodeVectorTransform'); v.vector_type = 'NORMAL'; v.convert_from = 'WORLD'; v.convert_to = 'CAMERA'; une(g.outputs['Normal'], v.inputs[0])
        x = n('ShaderNodeVectorMath'); x.operation = 'MULTIPLY_ADD'; x.inputs[1].default_value = x.inputs[2].default_value = (.5, .5, .5); une(v.outputs[0], x.inputs[0])
        a = n('ShaderNodeSeparateXYZ'); une(x.outputs[0], a.inputs[0]); o = n('ShaderNodeObjectInfo'); z = n('ShaderNodeMath'); z.operation = 'MULTIPLY'; z.inputs[1].default_value = .618034; une(o.outputs['Object Index'], z.inputs[0])
        q = n('ShaderNodeMath'); q.operation = 'FRACT'; une(z.outputs[0], q.inputs[0]); c = n('ShaderNodeCombineXYZ'); une(a.outputs[0], c.inputs[0]); une(a.outputs[1], c.inputs[1]); une(q.outputs[0], c.inputs[2])
        e = n('ShaderNodeEmission'); une(c.outputs[0], e.inputs[0]); une(e.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
    ids = {}; de = {o.name: n for n, os_ in GRUPOS.items() for o in os_}      # mismo grupo y mismo material = una sola pieza, sin línea en las juntas
    for o in s.objects:
        if o.type == 'MESH': o.pass_index = ids.setdefault((de.get(o.name, o.name), o.active_material.name if o.active_material else ''), len(ids) + 1)
    vl = s.view_layers[0]; r, c, w = s.render, s.cycles, s.world; antes = (r.image_settings.file_format, c.samples, c.use_denoising, s.view_settings.view_transform, r.filepath)
    vl.material_override = m; s.world = None; r.image_settings.file_format = 'PNG'; c.samples = 4; c.use_denoising = False; s.view_settings.view_transform = 'Raw'; r.filepath = ruta
    luces = [o for o in s.objects if o.type == 'LIGHT' and not o.hide_render]
    for o in luces: o.hide_render = True
    try: bpy.ops.render.render(write_still=True)
    finally:
        for o in luces: o.hide_render = False
        vl.material_override = None; s.world = w; r.image_settings.file_format, c.samples, c.use_denoising, s.view_settings.view_transform, r.filepath = antes

def cortados():
    """caras y robots que el borde del cuadro parte por la mitad"""
    s = escena_actual(); s.view_layers[0].update(); c = s.camera; inv = c.matrix_world.inverted(); r = s.render; mv = 12 / c.data.lens; mh = mv * r.resolution_x / r.resolution_y; sale = []
    for n, (o, p, a, h) in CARAS.items():
        e = o.matrix_world.to_scale().x; q = inv @ (o.matrix_world @ V(p))
        if q.z > -.1 or e < .05: continue
        x, y, w, z = q.x / -q.z / mh, q.y / -q.z / mv, a * e / -q.z / mh, h * e / -q.z / mv
        if abs(x) - w > 1 or abs(y) - z > 1: continue       # fuera del todo: no molesta
        if abs(x) + w * .8 > 1: sale.append((n, 'la derecha' if x > 0 else 'la izquierda'))
        elif y + z * .8 > 1: sale.append((n, 'arriba'))
    return sale

OSCURO = .22
def _brillo(r):
    """luz media de la imagen, de 0 a 1, tal como se ve"""
    import numpy as np
    i = bpy.data.images.load(r); a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); a = a.reshape(-1, 4)
    return float((a[:, 0] * .3 + a[:, 1] * .59 + a[:, 2] * .11).mean())
QUIETO = .012; AGUANTA = 3.
def _quieto(rutas, ts):
    """primer tramo de más de AGUANTA segundos en que la imagen apenas cambia. Un plano largo es bueno si dentro pasan cosas"""
    import numpy as np
    A = []
    for r in rutas:
        i = bpy.data.images.load(r); a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); A.append(a)
    desde = 0
    for k in range(1, len(A)):
        if float(np.abs(A[k] - A[k - 1]).mean()) > QUIETO: desde = k
        elif ts[k] - ts[desde] > AGUANTA: return ts[desde], ts[k]
def _hoja(rutas, salida, columnas=5):
    """junta las imágenes en una sola para verlas de un vistazo"""
    import numpy as np
    ims = []
    for r in rutas:
        i = bpy.data.images.load(r, check_existing=False); w, h = i.size; a = np.empty(w * h * 4, dtype=np.float32); i.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4)[::-1]); bpy.data.images.remove(i)
    h, w = ims[0].shape[:2]; f = -(-len(ims) // columnas); T = np.ones((f * h, columnas * w, 4), np.float32) * .1; T[..., 3] = 1
    for k, a in enumerate(ims): y, x = divmod(k, columnas); T[y * h:(y + 1) * h, x * w:(x + 1) * w] = a
    o = bpy.data.images.new('hoja', columnas * w, f * h); o.pixels.foreach_set(T[::-1].ravel()); o.filepath_raw = salida; o.file_format = 'JPEG'; o.save()

def rueda(PLANOS, carpeta):
    """PLANOS = [(nombre, funcion, inicio, fin, fps)], seguidos y sin huecos, fps 30 o 60.
    blender -b -noaudio -P escena.py -- hoja|choques|final|malos|trazo [planos separados por comas] [imágenes por plano]"""
    for (n, _, a, b, f), sig in zip(PLANOS, PLANOS[1:] + [None]):
        if f not in (30, 60) or b <= a or (sig and abs(sig[2] - b) > 1e-6): raise SystemExit(f'plano {n}: revisa inicio, fin y fps (los planos van seguidos y a 30 o 60)')
    arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['hoja']; modo = arg[0]
    cual = None if len(arg) < 2 or arg[1] == 'todo' else arg[1].split(','); num = int(arg[2]) if len(arg) > 2 else 0
    for x in cual or []:
        if x not in [p[0] for p in PLANOS]: raise SystemExit(f'no hay ningún plano {x}')
    for d in ('hoja', 'cuadros'): os.makedirs(os.path.join(carpeta, d), exist_ok=True)
    json.dump([[p[0], p[2], p[3], p[4]] for p in PLANOS], open(os.path.join(carpeta, 'planos.json'), 'w')); hojas = []; avisos = []; vistos = set(); mal = 0
    for n, monta, a, b, fps in PLANOS:
        if cual and n not in cual: continue
        f = monta(); s = escena_actual(); T0 = time.time(); hechos = 0
        def dibuja(t, ruta):
            f(t); s.render.filepath = ruta; bpy.ops.render.render(write_still=True)
        if modo in ('hoja', 'choques'):
            N = num or (max(3, round((b - a) / .6)) if modo == 'hoja' else max(4, round((b - a) / .25)))
            ts = [a + (b - a - .02) * i / max(1, N - 1) for i in range(N)]
        if modo == 'hoja':
            calidad(s, 270, 480, 8); corta = {}
            for i, t in enumerate(ts):
                r = os.path.join(carpeta, 'hoja', f'{n}_{i:02d}.jpg'); dibuja(t, r); hojas.append(r); hechos += 1
                for q in cortados(): corta.setdefault(q, []).append(f'{t:.1f}')
            for (quien, lado), ss in corta.items(): avisos.append(f'plano {n}: {quien} sale cortado por {lado} en los segundos {", ".join(ss)} (si está entrando o saliendo, no pasa nada)')
            q = _quieto(hojas[-hechos:], ts)
            if q: avisos.append(f'plano {n}: entre el {q[0]:.1f} y el {q[1]:.1f} no cambia casi nada. Que pase algo ahí (una acción, un dato nuevo, la cámara) o acórtalo')
            L = [_brillo(r) for r in hojas[-hechos:]]
            if sum(L) / len(L) < OSCURO: avisos.append(f'plano {n}: está demasiado oscuro ({sum(L) / len(L):.2f}; el mínimo es {OSCURO}). En un móvil no se verá: sube los vatios de luz()')
        elif modo == 'choques':
            for t in ts:
                f(t)
                for quien, donde, cm in choques():
                    mal += 1; print(f'CHOQUE plano {n} segundo {t:.2f}: {quien} se mete {cm} cm en {donde}', flush=True)
                    if (n, quien, donde) not in vistos: vistos.add((n, quien, donde)); print(f'   {quien} ocupa {ocupa(quien)}\n   {donde} ocupa {ocupa(donde)}', flush=True)
        elif modo in ('final', 'malos'):
            calidad(s, 720, 1280); paso = FPS // fps; ini, fin = round(a * FPS), round(b * FPS)
            M = set(json.load(open(os.path.join(carpeta, 'malos.json')))) if modo == 'malos' else None
            for k in range(ini, fin):
                r = os.path.join(carpeta, 'cuadros', f'f{k:05d}.jpg')
                if M is not None:
                    if k not in M: continue
                elif (k - ini) % paso and k != fin - 1: continue
                if os.path.exists(r): continue      # si se corta, se vuelve a lanzar y sigue por donde iba
                dibuja(k / FPS, r); hechos += 1
        elif modo == 'trazo':
            os.makedirs(os.path.join(carpeta, 'trazos'), exist_ok=True); calidad(s, 720, 1280)
            for k in range(round(a * FPS), round(b * FPS), 6):      # 10 poses por segundo, las que usa dibujo.py
                r = os.path.join(carpeta, 'trazos', f'g{k:05d}.png')
                if not os.path.exists(r): f(k / FPS); guia(s, r); hechos += 1
        else: raise SystemExit(f'modo desconocido: {modo}')
        print(f'PLANO {n}: {hechos} imágenes en {time.time() - T0:.1f} s ({s.cycles.device})', flush=True)
    if hojas: _hoja(hojas, os.path.join(carpeta, 'hoja.jpg')); print('HOJA', os.path.join(carpeta, 'hoja.jpg'))
    for x in avisos: print('AVISO', x)
    if modo == 'choques': print('SIN CHOQUES' if not mal else f'{mal} choques: arréglalos antes del render final')

def en_vivo(PLANOS, nombre):
    """con Blender abierto (MCP): monta un plano y deja mover la línea de tiempo para verlo"""
    n, monta, a, b, fps = [p for p in PLANOS if p[0] == nombre][0]
    for h in [h for h in bpy.app.handlers.frame_change_pre if getattr(h, MARCA, 0)]: bpy.app.handlers.frame_change_pre.remove(h)
    f = monta(); s = escena_actual(); calidad(s, 720, 1280, 16)
    s.render.fps = FPS; s.frame_start = round(a * FPS); s.frame_end = round(b * FPS) - 1
    def cambia(sc, *_):
        if sc.name == s.name: f(sc.frame_current / FPS)
    setattr(cambia, MARCA, 1); bpy.app.handlers.frame_change_pre.append(cambia); s.frame_set(s.frame_start)
    for v in bpy.context.window_manager.windows:      # que la ventana enseñe lo que ve la cámara
        for z in v.screen.areas:
            if z.type == 'VIEW_3D': z.spaces.active.region_3d.view_perspective = 'CAMERA'; z.spaces.active.shading.type = 'MATERIAL'; z.spaces.active.overlay.show_overlays = False
    return dict(plano=n, desde=s.frame_start, hasta=s.frame_end, objetos=len(s.objects))
