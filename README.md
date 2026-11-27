# Procesador de Audio: ruido y filtros digitales

Trabajo final de Redes y Comunicación. Aplicación en Python con interfaz gráfica (tkinter) que permite:

1. Cargar archivos de audio en formato **.mp4** (también .m4a).
2. Añadir **ruido** senoidal (frecuencia de 20 Hz a 20 kHz, el espectro audible) o ruido blanco, con amplitud ajustable, y reproducir el audio.
3. Aplicar **filtros digitales Butterworth** (`scipy.signal`): pasa bajos, pasa altos y pasa banda.
4. **Graficar** la señal sin filtro y con filtro (en el tiempo y su espectro) y **guardar la gráfica en .jpg**.

## Requisitos

- Python 3.10 o superior
- **ffmpeg** (necesario para leer los .mp4)

### 1. Instalar ffmpeg

Windows:
```powershell
winget install Gyan.FFmpeg
```
Después cierra y vuelve a abrir la terminal. Para comprobarlo, ejecuta `ffmpeg -version`.

Linux: `sudo apt install ffmpeg`. macOS: `brew install ffmpeg`.

### 2. Instalar las librerías de Python

```powershell
pip install -r requirements.txt
```

> En Python 3.13 se eliminó el módulo `audioop`, que usa `pydub`. Por eso `requirements.txt` incluye `audioop-lts`. Si ves el error `No module named 'pyaudioop'`, ejecuta `pip install audioop-lts`.

## Uso

```powershell
python procesador_audio.py
```

1. Pulsa **Cargar audio (.mp4)** y elige un archivo.
2. Elige el tipo de ruido, la frecuencia y la amplitud, y pulsa **Añadir ruido**. Puedes añadir varios ruidos uno encima de otro.
3. Escucha el resultado con **▶ Original**, **▶ Con ruido** o **▶ Filtrada**.
4. Elige el tipo de filtro y las frecuencias de corte, y pulsa **Aplicar filtro**.
5. Pulsa **Guardar gráfica (.jpg)** para exportar la comparación.

**Ejemplo:** añade ruido senoidal de 5000 Hz y aplica un filtro pasa bajos de 2000 Hz. El pico de ruido desaparece del espectro.
