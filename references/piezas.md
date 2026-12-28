# Piezas de `estudio.py`

Metros y radianes (`PI` = media vuelta). El suelo está en z = 0. El frente de todo mira hacia -Y, que es donde se pone
la cámara. `pos` de un mueble o personaje es su punto de apoyo en el suelo.

## Personaje

```python
p = Persona('ana', piel='#e9b48f', ropa='#f2b63c', pantalon='#27304a', pelo='#5a3420', peinado='melena', gafas=False, barba=False)
p.pon(pos, giro, postura, mira=(lado, arriba), animo=1, boca=0, t=t)      # en cada fotograma
```

`peinado`: `rizos`, `corto`, `melena`. `animo`: 1 contento, 0 neutro, -1 triste. `boca`: 0 cerrada, 1 abierta. `mira`: de -1 a 1
(1 = hacia su izquierda, que en pantalla es la derecha). Pasar siempre `t`: sin él no parpadea.

| Postura | Uso |
|---|---|
| `de_pie(t)` | quieto, respirando |
| `sentado(t=t)` | sofá o silla; la cadera en `pos`, las rodillas 0,3 m por delante |
| `tecleando(t=t)` | sentado con las manos en un portátil a 0,5 m |
| `andando(t)` | paso; mover además `pos` unos 0,35 m por segundo |
| `saludando(t, base)` | levanta la mano izquierda sobre la postura `base` |
| `celebrando(t)` | brazos arriba y saltitos |
| `abatido(base)` | espalda y cabeza caídas sobre la postura `base` |

Una postura es un diccionario: `pelvis`, `tronco`, `cabeza`, `pieI`, `pieD`, `manoI`, `manoD`. Se cambia una parte con
`dict(de_pie(t), manoI=(.2, -.35, .9))` y se pasa de una a otra con `mezcla(p1, p2, suave(t, 2, 2.6))`. Codos y rodillas se doblan solos.
Medidas: 1,6 m de alto; hombros a 1,0; brazo 0,45; de pie, la cadera a 0,70. La mano no llega más lejos que el brazo.

Cabeza: `cabeza=(asentir, 0, girar)`; positivo asiente hacia delante y gira hacia su izquierda. De 0,1 a 0,5 basta.

```python
r = Robot('agente', col='#49b890', tam=.36)
r.pon(pos, giro, aplasta=0, feliz=False, brazos=0, t=t, escala=1)
```

**Saltos con peso**, en planos a 60. `z` va en `pos` y `a` en `aplasta`:

```python
z, a = salto(t, 3.3, .5, .45)                 # empieza en 3,3 s, dura 0,5 s, sube 0,45 m
z, a, k = saltitos(t, 1, 3.1)                 # va dando botes del segundo 1 al 3,1; k = camino hecho, de 0 a 1
r.pon((mezcla(1.6, .5, k), -.1, z), -.4, a, t=t)
```

**Hacia dónde mira cada uno:** `giro` 0 es de frente a la cámara, negativo hacia la izquierda de la pantalla, positivo hacia la derecha.
Entre personajes que se hablan, de 0,3 a 0,7: con `PI / 2` quedan de perfil y se pierde la cara. El resto lo hace la mirada.

## Decorado

| Pieza | Notas |
|---|---|
| `habitacion(ancho, fondo, alto, pared, suelo, ventana=(x, z, ancho, alto))` | abierta por delante; la pared del fondo en y = fondo/2; `ventana=None` para quitarla |
| `sofa(pos, giro, col)` | dos plazas; quien se sienta va a `pos.y - .08` |
| `silla(pos, giro)` | quien se sienta va a `pos.y + .02` |
| `mesa(pos, giro, tam)` | tablero a `MESA` (0,62 m) |
| `portatil(pos, giro, brillo, img)` | la pantalla mira a -Y; con giro `PI`, hacia quien teclea. `img` = ruta de una captura |
| `lampara_pie(pos)`, `alfombra(pos)`, `abeto(pos, alto, luces, nevado)`, `casita(pos)`, `suelo(col)` | `casita`: el frente en `pos.y - 1.2` |
| `Nieve(centro, tam, n)` + `n.pon(t)` | sirve para lluvia, chispas o confeti cambiando tamaño y color |

**Cuánto ocupa cada pieza** desde su `pos`, para no chocar: sofá, 0,34 m hacia la cámara y 1,05 a cada lado; persona de pie, 0,33 a
cada lado; persona sentada, 0,55 hacia la cámara; robot, media anchura (`tam / 2`) en todas direcciones, y 0,75 × `tam` a los lados con los
brazos abiertos. Alguien de pie delante del sofá va, como poco, a `sofa.y - .34 - .20`. Si algo choca, `choques` dice qué sitio ocupa cada uno.

**Sentar a alguien:** muebles y muñeco comparten `ASIENTO` (0,34 m). Si se cambia uno, cambiar el otro, y pasar los choques.

## Hacer una pieza nueva

`caja(tam, material, pos, rot, borde, padre)`, `esfera(r, material, pos, escala)`, `torneado([(radio, altura), ...], material)`,
`capsula(r1, r2, largo, material)`, `pantalla(ancho, alto, imagen(ruta))`, `texto('Hola', .4, material)`.
`mat(color, rugoso, barniz, metal, luz)`; con `luz` mayor que 0, brilla.

```python
def taza(pos, col='#d94f45'):
    with grupo('mueble:taza'):
        e = vacio(pos); torneado([(.035, 0), (.042, .01), (.042, .095), (.036, .095), (.034, .015)], mat(col, .35, .4), padre=e)
        for a in range(5): b = -1.2 + .6 * a; esfera(.009, mat(col, .35, .4), (.043 + .026 * math.cos(b), 0, .05 + .03 * math.sin(b)), padre=e, lados=12)
    return e
```

Colgar todas las partes de un `vacio(pos)` y mover solo ese punto. De dos a seis formas por objeto: se reconoce por la silueta,
no por el detalle. Enseñarla sola en una hoja antes de meterla en la historia.

## Luz

`luz(pos, mira, tamaño, vatios, color)`, `bombilla(pos, vatios)` y `limpia(color_del_cielo, fuerza)`.

| Ambiente | Cielo | Luz principal | Luz contraria |
|---|---|---|---|
| Noche en casa | `'#2b4a86', .8` | 190 W cálida `#ffe0b8` | 85 W azul `#9fc0ff` |
| Noche en la calle | `'#22386b', .75` | 650 W azul `#a9c4ff`, desde lejos | ventanas encendidas |
| Día | `'#eef2fa', .9` | 260 W `#fff3df` | la del cielo basta |
| Tristeza | `'#2b4a86', .7` | 150 W azul `#a9c0ff` | 45 W cálida `#ffd9a0` y una `lampara_pie(pos, 34)` lejos |

Son para focos a unos 3 m del personaje; al doble de lejos, cuatro veces más vatios. **La tristeza y la noche se cuentan con el color, no
quitando luz**: por debajo de 0,22 de luz media la hoja avisa, porque en un móvil no se ve nada.

## Cámara

`camara(pos, mira, mm, enfoca=None, f=2.8, giro=0)`, siempre dentro de `f(t)`. En vertical entra poco a lo ancho: con 35 mm, a 3 m
de distancia caben 1,15 m; a 10 m, 3,9 m.

| Encuadre | Dónde | mm |
|---|---|---|
| Cara | a 1,3 m, a la altura de los ojos | 45 |
| Dos en el sofá | a 3,9 m | 34 |
| Medio cuerpo | a 2,3 m | 32 |
| Entero con decorado | a 3,2 m | 32 |
| Casa desde la calle | a 10 m | 35 |

Movimientos: acercarse (emoción), alejarse (soledad, final), lateral de 0,5 a 1,5 m (presentar), desde abajo (alguien crece),
`giro=.03` (algo va mal). Uno por plano, con `suave()` a lo largo de todo el plano y un poco más, para que nunca se pare en seco.

## Tiempo

`suave(t, a, b)` arranca y frena; `frena` entra rápido y se posa; `acelera` para lo que cae; `muelle(t, a)` llega y rebota;
`mezcla(x, y, k)` va de una cosa a otra (números, posiciones, posturas). Primero reacciona la mirada, 0,1 s después la
cabeza y luego el cuerpo: es lo que hace que parezca vivo.
