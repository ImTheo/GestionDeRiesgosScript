# Asset Report Checker

Script de escritorio en Python para consolidar el avance de calificación de activos de información desde archivos Excel.

## Requisitos

- Python 3.11 o superior.
- Archivos `.xlsx` con una hoja llamada `Activos de Información`.

## Instalación

Crear y activar un entorno virtual:

```bash
python -m venv .venv
source .venv/bin/activate
```

En Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Uso

Coloca los archivos Excel dentro de la carpeta `input`.

### Interfaz gráfica

Ejecuta:

```bash
python gui.py
```

En la ventana, selecciona la carpeta con los archivos Excel y luego elige la ubicación y nombre del archivo `.xlsx` de salida.

### Línea de comandos

Ejecuta:

```bash
python main.py process --input ./input --output ./output/resumen.xlsx
```

También puedes usar rutas absolutas:

```bash
python main.py process --input "C:/ruta/reportes" --output "C:/ruta/resumen.xlsx"
```

Opciones disponibles:

- `--recursive`: busca archivos `.xlsx` en subcarpetas.
- `--verbose`: muestra más detalle durante el proceso.
- `--fail-fast`: detiene el proceso al primer error grave.

## Resultado

El script genera un archivo `.xlsx` con una sola hoja llamada `Resumen`.

La hoja contiene únicamente estas columnas:

- `nombre_archivo`
- `area`
- `total_activos`
- `activos_calificados`
- `activos_no_calificados`
- `porcentaje_avance`

Abre el archivo generado y verifica que la única hoja sea `Resumen`.

## Compilar como ejecutable Windows

Para distribuir la interfaz gráfica como `.exe`, compila desde Windows.

Activa el entorno virtual:

```powershell
.venv\Scripts\activate
```

Instala las dependencias y PyInstaller:

```powershell
pip install -r requirements.txt
pip install pyinstaller
```

Genera el ejecutable:

```powershell
pyinstaller --onefile --windowed --name GestorActivos gui.py
```

El archivo final quedará en:

```text
dist\GestorActivos.exe
```

Para probarlo:

```powershell
dist\GestorActivos.exe
```

Nota: lo recomendable es generar el `.exe` desde Windows. Si compilas desde Linux, PyInstaller generará un ejecutable para Linux, no para Windows.
