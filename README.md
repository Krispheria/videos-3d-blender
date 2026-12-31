# videos-3d-blender

Skill de Claude Code para hacer vídeos cortos en 3D con Blender, aunque nunca lo hayas abierto.
Tú cuentas la historia y opinas sobre imágenes; Claude escribe el código, dibuja y monta.

![Cuatro planos del ejemplo incluido](ejemplo.jpg)

Sale un MP4 vertical de 1080×1920 a 60 fotogramas, con voz, música y subtítulos si se los das.

## Instalar la skill

Mac y Linux:

```
git clone https://github.com/Krispheria/videos-3d-blender ~/.claude/skills/videos-3d-blender
```

Windows (PowerShell):

```
git clone https://github.com/Krispheria/videos-3d-blender "$HOME\.claude\skills\videos-3d-blender"
```

Abre una sesión nueva de Claude Code y pide:

> Quiero empezar con Blender. Hazme un vídeo de 12 segundos: una chica sola en su casa, de noche, y un robot que entra a hacerle compañía.

Claude mira qué te falta (Blender 5.1 o superior, ffmpeg, uv y el MCP oficial de Blender) y lo
instala contigo. Los pasos están en [references/instalar.md](references/instalar.md).

## Qué hay dentro

| Archivo | Para qué |
|---|---|
| [SKILL.md](SKILL.md) | El método, de la idea al vídeo |
| [references/instalar.md](references/instalar.md) | Instalar y conectar todo desde cero |
| [references/como-pedirlo.md](references/como-pedirlo.md) | Frases para copiar y pedirle cosas a Claude |
| [references/piezas.md](references/piezas.md) | Muñecos, robots, muebles, luces y cámaras |
| [references/cine.md](references/cine.md) | Cuánto dura un plano, suspense, golpes, transiciones, dibujo a lápiz y musicales |
| [references/movimiento.md](references/movimiento.md) | Andar y bailar con peso, sin arrastrar los pies |
| [references/voz-y-musica.md](references/voz-y-musica.md) | Voz, música y derechos |
| [scripts/](scripts/) | Las piezas, un ejemplo de 12 segundos y el montaje |
| [assets/movimiento/](assets/movimiento/) | Capturas de movimiento de la base de datos libre de CMU |

## Antes de usarla

- Está probada en Windows. En Mac y Linux, la instalación todavía no se ha comprobado.
- El MCP deja que Claude ejecute código en tu ordenador a través de Blender: guarda antes lo que
  te importe y no abras archivos `.blend` de desconocidos.

## Licencia

[MIT](LICENSE): puedes usarla, cambiarla y compartirla si conservas el aviso de autoría.
