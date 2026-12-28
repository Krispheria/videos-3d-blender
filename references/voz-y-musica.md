# Voz, música y derechos

## Voz

- **Propia, con el móvil:** habitación con cortinas o ropa, móvil a un palmo, sin música de fondo. Leer una vez
  entero antes de grabar. Es gratis y es la que más conecta.
- **Generada:** cualquier servicio de voz que permita uso comercial. Solo clonar la voz propia o la de alguien que
  haya dado permiso.
- Guion para el oído: frases cortas, unas 2,5 palabras por segundo, y puntos suspensivos donde deba haber silencio.
- Las siglas se comprueban escuchando. Si una voz generada lee mal «IA», escribirla `"IA"` entre comillas o «i a»
  en el texto que se le da, y dejar «IA» en `guion.txt`, que es de donde salen los subtítulos.
- Varios personajes: un solo fichero de audio con todas las voces ya colocadas en su segundo.

`palabras.json` queda como `[["Hola", 0.12, 0.45], ...]` y se puede corregir a mano. La primera vez descarga el
modelo de voz (unos 500 MB); si la descarga falla por límite de peticiones, esperar unos minutos y repetir. Con
`--modelo base` pesa menos y se equivoca más; con `--idioma en` cambia el idioma.

**Cortar los planos con la voz:** el corte va en la pausa, unas décimas antes de la palabra que nombra lo nuevo.
Usar esos segundos en `PLANOS` y en los `suave(t, a, b)` de los gestos importantes.

## Boca

`boca` va de 0 a 1. Para que hable mientras suena la voz, leer `palabras.json` y abrirla solo durante las palabras:

```python
W = json.load(open(os.path.join(AQUI, 'palabras.json'), encoding='utf-8'))
def habla(t): return max((.7 * abs(math.sin(PI * (t - a) / max(b - a, .08) * max(1, round((b - a) / .16)))) for _, a, b in W if a <= t <= b), default=0)
```

## Música y sonidos

- Una sola pieza que cambie cuando cambia la historia. Colocar el giro del guion en su subida.
- Solo música con permiso: propia, de dominio público o de una biblioteca con licencia para redes. Una melodía
  antigua puede ser de dominio público y **la grabación** no serlo: mirar las dos cosas. Si la licencia
  pide citar al autor, ponerlo en la descripción.
- `montar.py` la baja 12 LU respecto a la voz. Si tapa palabras, `--debajo 15`. Menos de 10 cuesta entenderlo.
- Efectos (pasos, tecleo, salto): pocos, cortos y más bajos que la voz. Mezclarlos antes con la voz en un solo fichero
  para que entren por `--voz`.

## Antes de publicar

- Marcas, logos y personajes conocidos: no son libres por estar hechos en 3D.
- Si aparece alguien real, que lo sepa y esté de acuerdo.
- Algunas redes piden avisar de que el contenido está hecho con IA: marcar esa casilla si la voz o las imágenes
  pueden pasar por reales.
