"""Ejemplo completo: 12 segundos, cuatro planos. Copiar esta carpeta de scripts al proyecto y cambiar los planos.
blender -b -noaudio -P escena.py -- hoja        (primero siempre)
blender -b -noaudio -P escena.py -- choques
blender -b -noaudio -P escena.py -- final"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from estudio import *

def prota(): return Persona('prota', ropa='#c8372d', peinado='rizos', gafas=True)
def salon():
    limpia('#2b4a86', .8); habitacion(4.4, 3.6, 3.0, '#93a586', ventana=(-.75, 1.5, 1.0, 1.0)); alfombra((0, -.35, 0))
    luz((-2.2, -3.2, 3.0), (0, 0, .8), 1.8, 190, '#ffe0b8'); luz((2.6, -2.6, 2.2), (0, 0, .8), 1.6, 85, '#9fc0ff')

# A · trabaja solo de noche
def A():
    salon(); mesa((0, -.42, 0)); portatil((0, -.44, MESA), PI, '#8fbcff'); silla((0, .20, 0)); p = prota(); n = Nieve((-.75, 3.2, 1.6), (3, 1.4, 3), 90)
    luz((0, -.62, .94), (0, .1, 1.05), .3, 2.5, '#9cc4ff')
    def f(t):
        p.pon((0, .22, 0), 0, tecleando(t=t), mira=(0, -.7), animo=-.3, t=t); n.pon(t)
        k = suave(t, -.2, 3.2); camara(mezcla((1.25, -2.9, 1.65), (.80, -2.3, 1.45), k), (0, 0, .98), 32, (0, 0, 1.2), 4)
    return f
# B · el agente salta a la mesa
def B():
    salon(); mesa((0, -.42, 0)); portatil((0, -.44, MESA), PI, '#8fbcff'); silla((0, .20, 0)); p = prota(); r = Robot('claude'); n = Nieve((-.75, 3.2, 1.6), (3, 1.4, 3), 90)
    def f(t):
        s_ = tecleando(); k = suave(t, 3.85, 4.3); q = mezcla(s_, dict(s_, tronco=(-.05, 0, 0), cabeza=(0, 0, .45)), k)
        p.pon((0, .22, 0), 0, q, mira=(k, -.3), animo=mezcla(-.3, 1, k), boca=.8 * k * (1 - suave(t, 4.8, 5.2)), t=t); n.pon(t)
        x = lim((t - 3.3) / .5); z, a = salto(t, 3.3, .5, .45)
        r.pon((mezcla(1.0, .40, x), mezcla(-.9, -.44, x), mezcla(0, MESA, x) + z), -.25, a, t > 4.3, suave(t, 4.2, 4.5), t)
        camara(mezcla((.40, -3.15, 1.45), (.25, -2.8, 1.3), suave(t, 2.8, 6.4)), (.18, 0, .98), 32, (.1, 0, 1.1), 4, giro=.02)
    return f
# C · juntos en el sofá
def C():
    salon(); sofa((0, .55, 0)); lampara_pie((1.45, .75, 0)); abeto((-1.62, .85, 0), 1.5); p = prota(); r = Robot('claude'); g = Robot('gpt', '#49b890'); n = Nieve((-.75, 3.2, 1.6), (3, 1.4, 3), 90)
    def f(t):
        q = saludando(t, sentado(t=t)); q['cabeza'] = (0, .06 * math.sin(3 * t), .12 * math.sin(1.7 * t)); p.pon((0, .47, 0), 0, q, animo=1, boca=.8 * max(0, math.sin(9 * t)), t=t); n.pon(t)
        for x, o, w in ((-.58, r, 0), (.60, g, .25)): o.pon((x, .42, ASIENTO + .005 + bote((t + w) % .6, 0, .5, .10)), -.2 * x, 0, True, .8, t)
        k = suave(t, 5.8, 9.2); camara(mezcla((-.8, -3.75, 1.4), (.5, -3.75, 1.3), k), (0, .4, .78), 33, (0, .3, 1), 4)
    return f
# D · desde la calle
def D():
    limpia('#22386b', .75); suelo('#eaf1ff'); casita((0, 2.5, 0)); abeto((-1.95, .7, 0), 1.7, True, True); abeto((2.35, 3.2, 0), 2.9, False, True); n = Nieve((0, .5, 2.5), (8, 6, 6), 260, .022)
    luz((-5, -5, 7), (0, 2, 1), 3, 650, '#a9c4ff')
    def f(t): n.pon(t); k = suave(t, 8.6, 12.4); camara(mezcla((.65, -3.4, 1.15), (0, -10.5, 2.4), k), mezcla((.6, 2, 1.1), (0, 2, 2.0), k), 35)
    return f

PLANOS = [('A', A, 0, 3, 30), ('B', B, 3, 6, 60), ('C', C, 6, 9, 30), ('D', D, 9, 12, 30)]
if __name__ == '__main__': rueda(PLANOS, AQUI)
