# Instalar desde cero

Hacerlo por orden y comprobar cada paso antes del siguiente. Claude ejecuta lo que pueda por
terminal y pide permiso antes de instalar; a la persona se le deja solo lo que va con el ratón.

**Qué es cada cosa, para explicarlo:** Blender es el estudio de cine (gratis). Claude es quien
dirige. El MCP es el teléfono entre los dos. `ffmpeg` es la sala de montaje y `uv`, quien trae
las herramientas de Python sin ensuciar el ordenador.

Hace falta **Claude Code** (terminal, app de escritorio o editor), porque el render y el montaje
van por terminal. En un chat de Claude sin terminal solo se puede montar y ver la escena.

## 1. Blender 5.1 o superior

Descargar de https://www.blender.org/download/ o:

| Sistema | Orden |
|---|---|
| Windows | `winget install BlenderFoundation.Blender` |
| macOS | `brew install --cask blender` |
| Linux | `snap install blender --classic`, o el paquete de la web |

Comprobar la versión con `blender --version`; la de algunas tiendas va atrasada. Si la terminal no
encuentra `blender`, usar la ruta completa: en Windows suele estar en
`C:\Program Files\Blender Foundation\Blender 5.x\blender.exe`; en Mac, en
`/Applications/Blender.app/Contents/MacOS/Blender`. En PowerShell, con ruta entre comillas, poner
`&` delante.

## 2. ffmpeg y uv

| Sistema | ffmpeg | uv |
|---|---|---|
| Windows | `winget install Gyan.FFmpeg` | `winget install astral-sh.uv` |
| macOS | `brew install ffmpeg` | `brew install uv` |
| Linux | `sudo apt install ffmpeg` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Cerrar y abrir la terminal, y comprobar `ffmpeg -version` y `uv --version`.

## 3. El complemento dentro de Blender

El MCP oficial es de **Blender Lab**, de la propia Fundación Blender:
https://www.blender.org/lab/mcp-server/. Existe otro proyecto de terceros llamado también
«blender-mcp», con otro complemento: no se mezclan. El bueno se descarga siempre de `blender.org`.

La persona, en Blender:

1. *Edit → Preferences → System*: activar **Allow Online Access**. Sin esto el complemento no arranca.
2. *Edit → Preferences → Get Extensions → Repositories → + → Add Remote Repository*, y pegar
   `https://lab.blender.org/`.
3. Buscar **MCP**, pulsar *Install* y dejarlo activado.
4. En sus preferencias, *Auto Start* viene marcado: el teléfono se descuelga solo unos segundos
   después de abrir Blender. Escucha en `localhost`, puerto `9876`, solo dentro del ordenador.

Si algún menú no se llama igual, mirar la página oficial: cambia entre versiones.

## 4. El servidor y Claude

```
uv tool install "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp"
claude mcp add --transport stdio --scope user blender -- blender-mcp
claude mcp list
```

La primera orden tarda uno o dos minutos en «Building blender-mcp»: es normal, trae el manual entero.
Si Claude no encuentra `blender-mcp`, poner su ruta completa (`uv tool dir --bin` dice la carpeta).
Cerrar y volver a abrir Claude Code para que aparezcan las herramientas.

## 5. Prueba

Con Blender abierto, pedir a Claude: «¿Qué objetos hay en mi escena de Blender?». Con un archivo
nuevo debe contestar un cubo, una cámara y una luz. Si contesta eso, está conectado.

## 6. Esta skill

Copiar la carpeta `videos-3d-blender` en `~/.claude/skills/` (en Windows,
`C:\Users\TU_USUARIO\.claude\skills\`) y abrir una sesión nueva.

## Aviso que hay que dar

El MCP permite a Claude ejecutar código en el ordenador a través de Blender. Usarlo con proyectos
propios, guardar antes lo que importe y no abrir con él archivos `.blend` de desconocidos.
