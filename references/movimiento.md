# Andar y bailar: que pese y que no arrastre los pies

De dónde sale: en un musical ya montado, el protagonista «arrastraba los pies» al andar y al bailar. Medido: cada pie
patinaba 17 cm por apoyo, ninguna pierna llegaba a estirarse y el pie subía 6,7 cm. Eran senos escritos a ojo. La
solución es partir de gente de verdad y exagerar encima.

## Las reglas, en orden de importancia

1. **El pie que apoya no se mueve.** Hasta un patinazo de 21 mm se nota (Pražák, 2011). El cuerpo avanza exactamente
   la zancada: nunca una velocidad por un lado y un paso por otro.
2. **La suela rueda:** talón con la punta arriba, planta, talón que despega con los dedos planos, punta. Pivota
   sobre el talón y luego sobre la bola del pie. Un pie que sube y baja plano parece que arrastra.
3. **Cuatro posturas por paso:** contacto (piernas abiertas y casi rectas), abajo (justo después de pisar, recibe el
   peso), paso (una pierna estirada, la otra pasa doblada), arriba. El punto más bajo va **después** del contacto.
4. **Apoya el 60 % del ciclo y vuela el 40 %.** Hay un rato con los dos pies en el suelo.
5. **Una pierna se estira en cada paso.** Siempre agachado = cansado o arrastrado. Si la pierna no llega al pie, se
   baja la cadera; nunca se despega ni se desliza el pie (Kovar, 2002).
6. **El peso va al pie que pisa, y primero pisa.** El centro del cuerpo, encima de los pies. El pie de atrás no se
   levanta antes de tiempo: con uno o dos fotogramas ya parece que se cae (Adrien Liv, DreamWorks).
7. **Hombros a la contra de la cadera.** Brazo contrario a la pierna que avanza.

## Bailar

- **Empieza en la cadera y el tronco;** después piernas y pies; brazos y cabeza, al final.
- **La cadera del pie con peso sube y se va hacia fuera;** la otra cae. Dibuja un ocho, no un vaivén plano. Con los
  pies más separados, se ve más grande. El cuerpo no se dobla de lado: gira.
- **El golpe de la canción es el «abajo».** El pie llega un poco antes, para que el peso caiga justo en el golpe.
- **Nada llega a la vez:** cadera, pecho, cabeza y mano, cada uno dos o tres fotogramas después del anterior. Todo a
  la vez = robot. La mano describe un óvalo, no una línea.
- **Romper el patrón.** Todo en cada golpe aburre: dos pequeños y uno grande, un paso doble, una parada en seco,
  un acento un poco antes y otro un poco después. Cambiar de paso cada 4 u 8 golpes.
- **Exagerar la captura.** Copiada tal cual, en un muñeco de cabeza grande se queda sosa: más cadera, más giro de
  hombros, pie más alto. Que la silueta se entienda en negro.
- Si anda y baila a la vez, los pies mandan: primero que ande bien; el baile se suma encima.

## Herramienta

`scripts/mueve.py` (solo numpy) pasa una captura real al muñeco con los pies clavados. Capturas en `assets/movimiento/`.

```python
from mueve import Andar, Baile
A = Andar('82_12.bvh', CUERPO)               # un ciclo real de dos pasos, en bucle
q = A.q(f, brio=1.25, baile=1)               # f = golpes de la canción: un paso por golpe
y = y0 + A.zancada * f                       # el cuerpo avanza con A.zancada, nunca con otro número
C = Baile('93_03.bvh', CUERPO, ini=.3, fin=3.6, anclas=[(.53,0),(1.16,1),(1.81,2),(2.48,3),(3.17,4),(3.59,4.67)])
pos, giro, q = C.q(golpe)                    # anclas: (segundo de la captura, golpe de la canción)
```

- `CUERPO` son las medidas del muñeco: largo de muslo y espinilla, altura de la cadera, y dónde quedan talón, bola y
  punta respecto al tobillo. Sacarlas del esqueleto, no a ojo.
- `q`: cadera (`hips`, `cad`, `ladcad`), tronco (`tor`), cabeza (`cab`), manos (`mL`, `mR`), codos (`polL`, `polR`),
  tobillos (`pL`, `pR`), giro del pie arriba y abajo (`fL`), de los dedos (`tL`) y hacia los lados (`gL`).
- `brio` agranda brazos; `alza` levanta más el pie; `baile` va de 0 (anda) a 1 (baila andando).
- Manos con objeto o con pose propia: cambiar solo `mL`/`mR`. **Después de `A.q` no tocar `hips`, `pL` ni `pR`:** la
  altura de la cadera ya está calculada para que las piernas lleguen.
- El muñeco tiene que respetar `gL`/`gR`. Si su código gira el pie con la cadera, el pie patina aunque el tobillo no se mueva.

**Otra captura:** elegirla por el índice (hay salsa 60 y 61, charlestón 93 y 103, «cool walk» 91, twist 15) y mirar
cuánto tarda en cada paso. Encaja la que pise casi al ritmo de la canción: estirarla más de un 25 % la hace flotar.
«HappyGoLuckyWalk» (104_11) da saltitos: a menos de 130 golpes por minuto parece que está en la Luna.

## Antes de renderizar

1. `python scripts/mide_pasos.py` mide los de ejemplo; con `mide(fn, ini, fin)` y `fallos(...)`, los de la escena.
   No seguir hasta `SIN FALLOS`. Con los de ejemplo, el pie que apoya se mueve 1 mm como mucho; en aquel musical, 169.
2. Tira de 12 fotogramas seguidos, **de lado y de frente**, sobre un suelo con rayas: así se ve si el pie se mueve.
   De lado se juzgan los pies; de frente, el peso.
3. Un clip de 4 segundos a velocidad real, con la canción, y que lo vea la persona antes del render completo.

Fallos que no salen en los números: los dos brazos iguales, la cabeza clavada, el torso como un bloque.

## Fuentes

- Kovar, Schreiner y Gleicher, «Footskate Cleanup for Motion Capture Editing» (SCA 2002): research.cs.wisc.edu/graphics/Gallery/kovar.vol/Cleanup
- Pražák, Hoyet y O'Sullivan, «Perceptual evaluation of footskate cleanup» (SCA 2011): diglib.eg.org/handle/10.2312/SCA.SCA11.287-294
- Adrien Liv (DreamWorks), «10 subtle tricks to improve your character animation»: cgchannel.com/?p=161679
- Autodesk, «Animating a Freeform Walk Cycle» (las posturas del paso): documentación de 3ds Max 2011
- Universidad de Oklahoma, «Kinematic analyses of gait» (el cuerpo sube y baja unos 5 cm y se mueve 6 de lado): ouhsc.edu/bserdac/dthompso/web/gait
- Kaye West y Larry Caves, «Cuban Motion / Latin Hip Action» (2024): home.csulb.edu/~kwest/wido/articles/hips.pdf
- CMU Motion Capture Database: mocap.cs.cmu.edu
