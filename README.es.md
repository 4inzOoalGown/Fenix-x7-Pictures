[English](README.md) · [Deutsch](README.de.md) · **Español** · [Français](README.fr.md)

# Fenix 7 / 7X Pictures – galería de fotos para relojes Garmin

> **Estado (4 de diciembre de 2026, versión 1.5.0):** Este proyecto está terminado y ya no se desarrolla activamente. La versión actual funciona y sigue disponible. Las preguntas en las Discussions son bienvenidas, pero no se pueden prometer respuestas ni correcciones.

Mira tus propias fotos **sin conexión** en un Garmin Fenix 7 / 7X, con zoom de hasta 4× y desplazamiento
con los botones o la pantalla táctil. No necesitas smartphone, ni wifi, ni cuenta en el reloj.

Las fotos llegan al reloj con el **Foto-Uploader**:
1. Conecta el reloj por USB.
2. Arrastra las fotos a la ventana y recórtalas si quieres.
3. Pulsa «Enviar al reloj».

![Foto-Uploader: las fotos tal como las muestra el reloj](docs/screenshot.png)

![Recorte con vista previa del reloj en directo](docs/crop.png)

## Descarga e instalación (Windows)

1. En **[Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest)**, descarga **`Foto-Uploader-Setup.exe`** y ábrelo.
2. Si Windows muestra «Windows protegió su PC»: haz clic en **Más información** y luego en **Ejecutar de todas formas**. El aviso aparece porque el programa no está firmado con un certificado de pago.
3. Instálalo. No se necesitan permisos de administrador; Python y Java ya están incluidos.
4. Abre **Foto-Uploader** desde el acceso directo del escritorio. La primera vez, un asistente te guía por la configuración inicial del Connect IQ SDK gratuito de Garmin. Tarda unos 10 minutos y necesita una cuenta de Garmin. Garmin no permite incluir el SDK.

Después: conecta el reloj por USB, arrastra las fotos y pulsa **Enviar al reloj**.

El programa y los textos del reloj están en **español, inglés, alemán y francés**. El idioma sigue al de Windows y se puede cambiar arriba a la derecha.

## Versión portátil (memoria USB)

1. Descarga **`Foto-Uploader-portable.zip`** en [Releases](https://github.com/4inzOoalGown/fenix-x7-pictures/releases/latest) y descomprímelo en una memoria USB.
2. Inicia **`Foto-Uploader.exe`** desde la memoria. Las fotos, el archivo, los ajustes y la clave de desarrollador se guardan en la memoria.
3. Para usarla en PC sin la configuración de Garmin: en un PC con el Garmin SDK configurado, abre **Ajustes → Versión portátil** y pulsa **Copiar el Garmin SDK a la carpeta del programa** (una vez, unos 300–700 MB). Después la memoria funciona en cualquier PC con Windows.

Copia el Garmin SDK solo para tu propio uso: no compartas una memoria o carpeta que lo contenga.

## Funciones

- **Foto-Uploader** (Windows, ventana propia):
  - Añadir, ordenar y quitar fotos arrastrándolas. Admite JPG, PNG, WEBP y HEIC.
  - **Vista del reloj:** cada foto se muestra como se verá en la pantalla redonda con sus 64 colores.
  - **Recorte** con vista previa del reloj en directo. El círculo amarillo muestra lo que se ve en el reloj. El original no cambia.
  - Siete fotos de ejemplo para probar, cargadas con un clic.
  - **Archivo:** las fotos que quitas van a un archivo (con su recorte); puedes recuperarlas o borrarlas para siempre.
  - Detecta automáticamente si el reloj está conectado por USB y avisa si el modelo no coincide.
  - Un clic procesa las fotos, crea la app y la copia al reloj.
  - Si el reloj aún no está conectado, el programa espera hasta detectarlo.
  - Si las fotos y los ajustes no han cambiado, no se vuelve a crear la app y se copia directamente.
  - La versión anterior se guarda automáticamente en `backup\`.
- **Esfera «Photo Face»:** tu foto como esfera con hora, fecha, batería, pasos, pulso o texto propio; todo se activa, desactiva y ordena en el PC. En color, escala de grises o blanco y negro de alto contraste, imagen fija o presentación con intervalo a elegir.
- **App en el reloj:**
  - Pasar fotos con UP/DOWN o deslizando.
  - Zoom de 1× a 4×: los niveles se calculan a partir de las fotos originales y por eso son nítidos.
  - **Doble toque** amplía el punto tocado. También hay botones +/− en la pantalla y START/UP/DOWN.
  - Mover la parte visible con los botones, deslizando o arrastrando con el dedo.
  - Presentación de diapositivas e información de la foto.
  - Ajuste de imagen para la pantalla MIP de 64 colores: saturación, contraste, nitidez, tramado.

## Relojes compatibles

| Modelo | Ajuste |
|---|---|
| Fenix 7X, 7X Solar, 7X Sapphire Solar | `fenix7x` (por defecto) |
| Fenix 7, 7 Solar, 7 Sapphire Solar | `fenix7` |

No compatibles: Fenix 7S y los modelos Pro, que tienen perfiles de dispositivo propios.

## Manejo en el reloj

| | Botones | Pantalla táctil |
|---|---|---|
| Foto siguiente / anterior | DOWN / UP | deslizar a la izquierda / derecha |
| Ampliar | START y luego UP | doble toque (amplía ese punto) o (+) |
| Reducir | DOWN (por debajo de 1,5× vuelve a la vista normal) | (−), o doble toque en el nivel máximo |
| Mover la parte visible | START cambia a Arriba/Abajo o Izq./Der. | arrastrar o deslizar con el dedo |
| Volver a la vista normal | BACK | |
| Información, presentación | mantener UP | |

El zoom con dos dedos no es posible porque los relojes Garmin no pasan gestos multitáctiles a las apps.

## Sin instalador (para desarrolladores, unos 20 minutos una vez)

1. Instala **Python 3** desde [python.org](https://www.python.org/downloads/) y marca **«Add python.exe to PATH»**.
2. Instala **Java**, p. ej. [Eclipse Temurin](https://adoptium.net/), y marca «Add to PATH» y «Set JAVA_HOME».
3. Configura el **Garmin Connect IQ SDK**: instala el [SDK Manager](https://developer.garmin.com/connect-iq/sdk/) y descarga el SDK más reciente y, en «Devices», tu modelo de reloj (p. ej. *fenix 7X*).
4. Descarga este proyecto: botón verde **Code → Download ZIP** y descomprímelo.
5. Haz doble clic en **`FOTO_UPLOADER.bat`**. La interfaz se abre en el navegador; deja abierta la ventana negra.

El programa instala los paquetes Pillow y cryptography y crea la clave de firma (developer key) por sí solo al iniciarse por primera vez.
`BUILD_APP.bat`, `INSTALL_APP.bat` y `TEST_SIMULATOR.bat` siguen funcionando sin interfaz.
La primera creación con zoom tarda unos minutos; con «hasta 2×» o «sin zoom» es mucho más rápida.
Todos los ajustes, solución de problemas y detalles técnicos: [manual (inglés)](docs/manual.md).

## Cómo funciona

Las apps de Connect IQ no pueden leer archivos de imagen cualesquiera de la memoria del reloj. Por eso las fotos
se **integran en la app** como recursos al crearla:

- `tools/build.py` adapta las fotos a la pantalla redonda.
- Para cada nivel de zoom divide la foto en teselas.
- Después compila la app con el compilador de Garmin `monkeyc`.

El reloj solo carga las teselas visibles, así necesita poca memoria.

| Archivo | Función |
|---|---|
| `tools/uploader.py`, `tools/uploader.html`, `FOTO_UPLOADER.bat` | Foto-Uploader (servidor web local solo en `127.0.0.1`) |
| `tools/i18n.py` | textos en inglés, alemán, español y francés |
| `tools/build.py` | procesamiento de imágenes, teselas de zoom, compilación |
| `tools/install_app.ps1` | detectar el reloj y copiar la app por USB (MTP) a `GARMIN\Apps` |
| `source/*.mc` | la app del reloj (Monkey C) |
| `einstellungen.ini` | ajustes (los nombres de los ajustes están en alemán por compatibilidad) |
| `samples/` | fotos de ejemplo |
| `tests/` | pruebas automáticas (se ejecutan en GitHub antes de cada build) |
| `packaging/`, `.github/workflows/windows.yml` | crean el programa de Windows y el instalador (GitHub Actions) |

## Ayuda

- **Preguntas y ayuda:** [Discussions](https://github.com/4inzOoalGown/fenix-x7-pictures/discussions) – puedes escribir en español.
- **Algo no funciona:** [abre una incidencia](https://github.com/4inzOoalGown/fenix-x7-pictures/issues/new/choose). Añade el texto de «Mostrar detalles» del Foto-Uploader.
- No publiques nunca tu clave de desarrollador.

## Privacidad

Tus fotos se quedan en tu PC y en tu reloj. Solo se puede acceder al Foto-Uploader desde tu propio PC y
no envía nada a internet. Solo la instalación única de paquetes de Python con `pip` (versión para desarrolladores) usa internet.

Las carpetas `photos/`, `resources/photos/`, `vorschau/`, `bin/` y `developer_key/` están excluidas del repositorio con
`.gitignore`. **No subas ni compartas nunca la clave de desarrollador.**

## Fotos de ejemplo

Los paisajes de `samples/` están generados por un programa, no son fotos. Igual que el código, están bajo la licencia MIT.

## Exención de responsabilidad

El uso es bajo tu propia responsabilidad. El Foto-Uploader y la app del reloj son un proyecto aficionado gratuito sin ninguna garantía. No se asume ninguna responsabilidad por daños en el reloj, el PC o los datos, en la medida en que la ley lo permita. No es un producto oficial de Garmin y Garmin no ofrece soporte para él.

## Licencia

[MIT](LICENSE). Puedes usar, modificar y compartir el programa libremente, pero sin ninguna garantía.

El programa de Windows incluye Python y el entorno de Java Eclipse Temurin (GPLv2 con Classpath Exception, textos de licencia en la carpeta `jre\legal`).

Garmin, Fenix y Connect IQ son marcas de Garmin Ltd. o sus filiales. Este es un proyecto aficionado privado
y no tiene relación con Garmin. El Connect IQ SDK no está incluido y está sujeto a la licencia de Garmin.
