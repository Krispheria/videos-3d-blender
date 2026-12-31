---
name: videos-3d-blender
description: Crea desde cero vídeos cortos en 3D con Blender, el MCP oficial y Claude, con el estilo de los microdramas «Una Navidad agéntica» y «Año Nuevo agéntico» (muñeco de cabeza grande, robots, casa, nieve, luz cálida y fría, cámara siempre en movimiento). Lleva a la persona paso a paso aunque nunca haya abierto Blender - instalar y conectar, contar la historia en planos, construir la escena con formas simples, hoja de contacto, prueba de choques, render rápido, voz, música, subtítulos, recursos de cine (plano largo de dron, falso susto, transiciones con motivo), estilo dibujo a lápiz y musicales a compás. Usar cuando se pida un vídeo, microdrama, animación o escena en 3D con Blender, «hazlo en Blender», «como el de Navidad», «quiero empezar con Blender», «conecta Blender con Claude», «instala el MCP de Blender», «que parezca dibujado a mano», «hazlo más cinematográfico», «un musical» o arreglar uno ya hecho (atraviesa el sofá, arrastra los pies, baila mal, va a tirones, tarda mucho en renderizar).
---

# Vídeos 3D con Blender y Claude

Resultado: un MP4 vertical de 1080×1920 a 60 fotogramas, con voz, música y subtítulos, hecho
con código de Blender. La persona cuenta la historia y opina sobre imágenes; Claude escribe
el código. Nadie tiene que modelar ni animar a mano.

Hablar siempre sin tecnicismos. Enseñar una imagen antes de pedir opinión y hacer una sola
pregunta cada vez. Si la persona empieza de cero, no saltar pasos.

## Paso 0. Comprobar qué hay

1. Ejecutar `blender --version` (en Windows, buscar también `blender.exe`), `ffmpeg -version` y
   `uv --version`. Hace falta Blender 5.1 o superior.
2. Si hay herramientas del MCP de Blender, llamar a `get_objects_summary`. Si contesta, está conectado.
3. Si falta algo, abrir `references/instalar.md` y hacerlo con la persona. Hay otro proyecto
   llamado «blender-mcp» que no es el oficial: la guía dice cómo distinguirlos.

**Qué hace cada pieza.** La terminal dibuja: hoja de contacto, choques, render y montaje. El MCP
enseña: monta un plano en el Blender abierto para que la persona lo vea y pida cambios. Sin MCP
se puede hacer el vídeo entero; sin terminal, no.

## Paso 1. La historia

Pedir la idea en una frase, qué debe sentir quien lo vea y cuánto dura. Para un primer vídeo,
proponer de 10 a 20 segundos y un solo decorado. Con eso, escribir una tabla y esperar el visto bueno. Si la
persona ha dicho que no puede contestar, escribir la tabla igual, decidir y seguir:

| Plano | Segundos | Qué pasa | Qué se oye | Cámara |
|---|---|---|---|---|
| A | 0-3 | Teclea solo, de noche | «Todos se habían ido» | se acerca despacio |

- **Cada plano dura lo que tenga que contar.** Los que presentan un sitio, dejan venir un peligro o una emoción aguantan de 6 a 15
  segundos sin cortar, con algo nuevo cada 2 o 3. Los golpes y las reacciones, 1 o 2. Un vídeo entero de planos cortos se siente
  atropellado: alternar. El primero ya enseña algo raro o emotivo.
- La historia cambia a mitad: solo → acompañado, dentro → fuera, alegre → triste.
- Cada plano con un encuadre y un movimiento de cámara distintos del anterior.
- Antes de cerrar la tabla, abrir `references/cine.md`: duración, apertura, suspense, golpes y transiciones.
- Lo que se oye y lo que se ve se refuerzan: si nombra un objeto, el objeto está en pantalla.

Si la persona no sabe qué contar o cómo pedirlo, usar `references/como-pedirlo.md`.

## Paso 2. La voz antes que la imagen

Con voz, grabarla o generarla **antes** de fijar los segundos: los planos se cortan donde
respira la voz, no al revés. Preparación, música y derechos en `references/voz-y-musica.md`.

```
uv run --with faster-whisper montar.py palabras voz.mp3 --guion guion.txt
```

Deja en `palabras.json` el segundo de cada palabra. Pasar siempre `--guion`: el transcriptor se
equivoca con siglas y nombres («IA» sale «ida») y ese error acabaría en los subtítulos.
Sin voz, repartir los segundos de la tabla tal cual. **En un musical, primero la canción:** `references/cine.md`, «Musical hablado».

## Paso 3. Montar la escena

1. Crear una carpeta para el vídeo y copiar dentro los ficheros de `scripts/`.
2. `escena.py` es un ejemplo completo de 12 segundos que funciona. Sacar su hoja (paso 4) para
   comprobar que todo está bien instalado y enseñarle a la persona el estilo.
3. Cambiar los planos por los de la tabla. Piezas disponibles, medidas y recetas:
   `references/piezas.md`.

Cómo se escribe un plano:

```python
def A():
    limpia('#2b4a86', .8); habitacion(); mesa((0, -.42, 0)); silla((0, .20, 0)); p = Persona('prota', gafas=True)   # se monta una vez
    luz((-2.2, -3.2, 3), (0, 0, .8), 1.8, 190, '#ffe0b8'); luz((2.6, -2.6, 2.2), (0, 0, .8), 1.6, 85, '#9fc0ff')
    def f(t):                                                              # se llama en cada fotograma
        p.pon((0, .22, 0), 0, tecleando(t=t), animo=-.3, t=t)
        k = suave(t, 0, 3); camara(mezcla((1.25, -2.9, 1.65), (.8, -2.3, 1.45), k), (0, 0, .98), 32)
    return f
PLANOS = [('A', A, 0, 3, 30)]
```

- `f(t)` coloca **todo** lo que se mueve a partir de `t`, el segundo del vídeo entero, sin
  acumular nada de una llamada a otra. Así cualquier fotograma se puede repetir suelto.
- Los planos van seguidos y sin huecos. 30 para lo tranquilo; 60 si algo salta, cae o cruza rápido.
- `limpia()` al principio de cada plano: evita que un objeto de otro plano se quede en escena.
- Todo mueble y personaje nuevo se crea dentro de `with grupo('mueble:nombre'):` o
  `grupo('personaje:nombre')`; si no, la prueba de choques no lo ve.
- No importar modelos ajenos sin comprobar su licencia. Con formas simples bien iluminadas basta.

**Lo que da el estilo:** bordes redondeados en todo; una luz cálida y otra fría en lados opuestos;
pocos colores y mates; cabeza grande y gestos claros; movimientos que arrancan y frenan suave,
con rebote al aterrizar; algo pequeño siempre vivo (nieve, parpadeo, respiración).

## Paso 4. Hoja de contacto, antes de cualquier render

```
blender -b -noaudio -P escena.py -- hoja            # todos los planos
blender -b -noaudio -P escena.py -- hoja B,C 6      # solo B y C, 6 imágenes de cada uno
```

Deja `hoja.jpg` en menos de un minuto y escribe `AVISO` si un plano está oscuro, pasa más de 3 segundos sin cambiar o corta una cara o un
robot. Resolver cada aviso (salvo quien está entrando o saliendo) y repetir la hoja hasta que no salga ninguno. Después mirarla ampliada:

- [ ] Se entiende qué pasa sin leer ni oír nada.
- [ ] La cara se ve, no de perfil, y el gesto es el de ese momento. Los robots también tienen cara.
- [ ] Nada flota, nada queda cortado sin querer, nada está a oscuras.
- [ ] El tercio de abajo aguanta los subtítulos sin tapar lo importante.
- [ ] Dos planos seguidos no se parecen, y no duran todos lo mismo.

Enseñársela a la persona y preguntar qué cambiaría. Repetir hasta que diga que sí: cambiar aquí
cuesta segundos; después del render, mucho más.

**Con Blender abierto y el MCP**, para verlo en vivo, usar `execute_blender_code`:

```python
import sys, importlib; sys.path.insert(0, r'RUTA/DEL/VIDEO')
import estudio, escena; importlib.reload(estudio); importlib.reload(escena)
result = estudio.en_vivo(escena.PLANOS, 'B')     # la persona mueve la línea de tiempo y lo ve
```

`en_vivo` trabaja en una escena propia y no toca lo que hubiera abierto. Mirar con
`get_screenshot_of_window_as_image`. Los retoques que la persona haga con el ratón se pierden al
volver a montar el plano: leer los valores nuevos y pasarlos a `escena.py`.

## Paso 5. Prueba de choques

```
blender -b -noaudio -P escena.py -- choques
```

Mide cuántos centímetros se mete cada personaje en un mueble o en otro personaje. A ojo no se ve:
en el primer microdrama las piernas iban 9 cm dentro del sofá y se descubrió con el vídeo
terminado. No seguir hasta leer `SIN CHOQUES`. Arreglos habituales: bajar el asiento (a la medida
de la pierna del muñeco, `ASIENTO`), adelantar los pies o separar a los personajes.

**Si alguien anda o baila,** nunca escribir el paso a ojo: `references/movimiento.md`, y medirlo antes del render.

## Paso 6. Render

```
blender -b -noaudio -P escena.py -- final
uv run --with opencv-python-headless montar.py medir
blender -b -noaudio -P escena.py -- malos           # solo si «medir» dice que hay alguno
```

- Avisar de cuánto va a tardar **midiendo un plano corto**, no a ojo: `-- final A`.
  Medido con el ejemplo: 0,7 s por imagen con una gráfica RTX 2060 y 4 s solo con procesador.
- Lanzarlo en segundo plano. Si se corta, repetir la misma orden: sigue por donde iba.
- **Al cambiar un plano ya renderizado, borrar antes sus imágenes de `cuadros/`** (del segundo de
  inicio × 60 al de fin × 60); si no, se quedan las viejas.
- `medir` busca los fotogramas intermedios que saldrían con halo; `malos` los dibuja de verdad.
- No renderizar por el MCP: sus llamadas se cortan a los pocos minutos y bloquean Blender.

Si va lento, por este orden: comprobar que la salida pone `(GPU)`; cerrar otros programas; planos
tranquilos a 30; menos objetos. No subir las muestras: la limpieza de ruido ya hace ese trabajo.

**Plano dibujado a lápiz** (opcional), después de `final`: `-- trazo A` y `dibujo.py A`. Opciones y cuándo usarlo: `references/cine.md`.

## Paso 7. Montaje

```
uv run --with opencv-python-headless montar.py video --voz voz.mp3 --musica musica.mp3 --salida video.mp4
```

Todo es opcional menos `--salida`. Junta imágenes, rellena los intermedios, baja la música 12 LU
por debajo de la voz y pone los subtítulos con la palabra que suena en color. Cambiar
aspecto con `--color`, `--fuente` y `--tam`.

## Paso 8. Revisar antes de entregar

1. Sacar un fotograma por segundo con `ffmpeg` y mirarlos todos.
2. Comprobar que la duración coincide con la del plan (lo dice `montar.py`) y que los
   subtítulos dicen lo mismo que el guion.
3. Pedir a la persona que lo vea en el móvil y con sonido. Decirle con claridad qué se ha
   comprobado y qué no: Claude mira imágenes sueltas, no oye la mezcla ni ve el movimiento.

## Fallos conocidos

| Pasa esto | Hacer esto |
|---|---|
| `Cannot connect to Blender` | Blender cerrado, complemento apagado o sin acceso a internet permitido: `references/instalar.md`, paso 3 |
| Una herramienta del MCP acabada en `_for_cli` se queda colgada 2 minutos | Usar la terminal; en Windows puede fallar hasta con una orden de una línea |
| Blender se cierra o se desconecta al montar un plano | No usar `read_factory_settings` con Blender abierto; `limpia()` ya lo evita |
| `render_viewport_to_path` no deja la imagen donde se pidió | La guarda en una carpeta temporal: leer la ruta que devuelve |
| Halo o doble imagen en un movimiento rápido | Ese plano a 60, o `medir` y `malos` |
| Letras 3D con cortes por dentro | Otra fuente, o poner el texto en el montaje |
| El vídeo va a tirones | Un movimiento sin `suave`/`frena`, o una cámara que se para en seco |
| `HIPEW initialization failed` al arrancar | Nada: Blender busca una gráfica AMD que no hay y sigue con la que tenga |
| Imágenes negras u oscuras | Falta `luz()`, tiene pocos vatios, o la cámara está dentro de una pared |

## Recursos

- `references/instalar.md` — instalar y conectar Blender, el MCP oficial y Claude desde cero.
- `references/como-pedirlo.md` — indicaciones para copiar: primera escena, cambios y microdrama.
- `references/piezas.md` — catálogo de piezas, posturas, medidas, luces y cámaras.
- `references/cine.md` — cuánto dura un plano, apertura, suspense, golpes, transiciones, dibujo a mano y musical.
- `references/voz-y-musica.md` — voz, tiempos, música y derechos.
- `scripts/estudio.py` — piezas y mandos. `scripts/escena.py` — ejemplo de 12 s. `scripts/montar.py` — voz, compás y montaje.
- `scripts/dibujo.py` — pasa un plano a lápiz sobre papel.
- `references/movimiento.md` — andar y bailar con peso, sin arrastrar los pies. `scripts/mueve.py` y `scripts/mide_pasos.py` — pasan capturas reales al muñeco y miden los pasos.
