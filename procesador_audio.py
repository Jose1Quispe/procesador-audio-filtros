"""
Trabajo final - Procesamiento digital de audio
Carga audio (.mp4), añade ruido, aplica filtros (pasa bajos/altos/banda),
reproduce y grafica (exportable a JPG).

Dependencias:
    pip install numpy scipy matplotlib pydub sounddevice pillow
    + ffmpeg instalado y en el PATH (necesario para leer .mp4)
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import numpy as np
import sounddevice as sd
from pydub import AudioSegment
from scipy.signal import butter, sosfiltfilt
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

F_MIN, F_MAX = 20, 20000  # espectro audible humano


class App:
    def __init__(self, root):
        self.root = root
        root.title("Procesador de Audio - Ruido y Filtros")
        self.fs = None
        self.original = None   # señal original
        self.ruidosa = None    # original + ruido
        self.filtrada = None   # tras el filtro

        panel = ttk.Frame(root, padding=10)
        panel.pack(side=tk.LEFT, fill=tk.Y)

        # 1) Cargar
        ttk.Button(panel, text="📂 Cargar audio (.mp4)", command=self.cargar).pack(fill=tk.X)
        self.lbl = ttk.Label(panel, text="Sin archivo", wraplength=220)
        self.lbl.pack(pady=5)

        # 2) Ruido
        f = ttk.LabelFrame(panel, text="Ruido", padding=5)
        f.pack(fill=tk.X, pady=5)
        self.tipo_ruido = tk.StringVar(value="Senoidal")
        ttk.Combobox(f, textvariable=self.tipo_ruido, state="readonly",
                     values=["Senoidal", "Blanco"]).pack(fill=tk.X)
        self.f_ruido = self._entrada(f, "Frecuencia (Hz, 20-20000):", "1000")
        self.a_ruido = self._entrada(f, "Amplitud (0-1):", "0.2")
        ttk.Button(f, text="Añadir ruido", command=self.anadir_ruido).pack(fill=tk.X, pady=2)
        ttk.Button(f, text="Quitar ruido", command=self.quitar_ruido).pack(fill=tk.X)

        # 3) Filtros
        f = ttk.LabelFrame(panel, text="Filtro digital (Butterworth)", padding=5)
        f.pack(fill=tk.X, pady=5)
        self.tipo_filtro = tk.StringVar(value="Pasa bajos")
        ttk.Combobox(f, textvariable=self.tipo_filtro, state="readonly",
                     values=["Pasa bajos", "Pasa altos", "Pasa banda"]).pack(fill=tk.X)
        self.fc1 = self._entrada(f, "Corte / f. inferior (Hz):", "800")
        self.fc2 = self._entrada(f, "f. superior (Hz, solo banda):", "3000")
        self.orden = self._entrada(f, "Orden:", "6")
        ttk.Button(f, text="Aplicar filtro", command=self.filtrar).pack(fill=tk.X, pady=2)

        # Reproducción
        f = ttk.LabelFrame(panel, text="Reproducir", padding=5)
        f.pack(fill=tk.X, pady=5)
        ttk.Button(f, text="▶ Original", command=lambda: self.play(self.original)).pack(fill=tk.X)
        ttk.Button(f, text="▶ Con ruido", command=lambda: self.play(self.ruidosa)).pack(fill=tk.X)
        ttk.Button(f, text="▶ Filtrada", command=lambda: self.play(self.filtrada)).pack(fill=tk.X)
        ttk.Button(f, text="■ Detener", command=sd.stop).pack(fill=tk.X)

        # 4) Exportar
        ttk.Button(panel, text="💾 Guardar gráfica (.jpg)", command=self.guardar_jpg).pack(fill=tk.X, pady=10)

        # Gráfica
        self.fig = Figure(figsize=(9, 7), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def _entrada(self, parent, texto, defecto):
        ttk.Label(parent, text=texto).pack(anchor=tk.W)
        var = tk.StringVar(value=defecto)
        ttk.Entry(parent, textvariable=var).pack(fill=tk.X)
        return var

    def _hay_audio(self):
        if self.original is None:
            messagebox.showwarning("Aviso", "Primero carga un archivo de audio.")
            return False
        return True

    # ---------- 1) Cargar ----------
    def cargar(self):
        ruta = filedialog.askopenfilename(filetypes=[("Audio MP4", "*.mp4 *.m4a"),
                                                     ("Todos", "*.*")])
        if not ruta:
            return
        try:
            seg = AudioSegment.from_file(ruta).set_channels(1)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo leer el archivo (¿ffmpeg instalado?):\n{e}")
            return
        self.fs = seg.frame_rate
        x = np.array(seg.get_array_of_samples(), dtype=np.float64)
        x /= (2 ** (8 * seg.sample_width - 1))  # normalizar a [-1, 1]
        self.original = x
        self.ruidosa = x.copy()
        self.filtrada = None
        self.lbl.config(text=f"{ruta.split('/')[-1]}\n{self.fs} Hz, {len(x)/self.fs:.1f} s")
        self.graficar()

    # ---------- 2) Ruido ----------
    def anadir_ruido(self):
        if not self._hay_audio():
            return
        try:
            amp = float(self.a_ruido.get())
            frec = float(self.f_ruido.get())
        except ValueError:
            messagebox.showerror("Error", "Frecuencia/amplitud inválidas.")
            return
        n = len(self.original)
        if self.tipo_ruido.get() == "Senoidal":
            nyq = self.fs / 2
            if not (F_MIN <= frec <= min(F_MAX, nyq - 1)):
                messagebox.showerror("Error", f"La frecuencia debe estar entre {F_MIN} y {int(min(F_MAX, nyq-1))} Hz.")
                return
            t = np.arange(n) / self.fs
            ruido = amp * np.sin(2 * np.pi * frec * t)
        else:
            ruido = amp * np.random.normal(0, 1, n) / 3
        self.ruidosa = np.clip(self.ruidosa + ruido, -1, 1)  # se acumula: varios ruidos
        self.filtrada = None
        self.graficar()

    def quitar_ruido(self):
        if self._hay_audio():
            self.ruidosa = self.original.copy()
            self.filtrada = None
            self.graficar()

    # ---------- 3) Filtros ----------
    def filtrar(self):
        if not self._hay_audio():
            return
        try:
            f1, f2 = float(self.fc1.get()), float(self.fc2.get())
            orden = int(self.orden.get())
        except ValueError:
            messagebox.showerror("Error", "Parámetros del filtro inválidos.")
            return
        nyq = self.fs / 2
        tipo = self.tipo_filtro.get()
        try:
            if tipo == "Pasa bajos":
                sos = butter(orden, f1, btype="lowpass", fs=self.fs, output="sos")
            elif tipo == "Pasa altos":
                sos = butter(orden, f1, btype="highpass", fs=self.fs, output="sos")
            else:
                if f1 >= f2:
                    raise ValueError("f. inferior debe ser menor que f. superior")
                sos = butter(orden, [f1, f2], btype="bandpass", fs=self.fs, output="sos")
        except ValueError as e:
            messagebox.showerror("Error", f"Filtro inválido (frecuencias entre 0 y {nyq:.0f} Hz):\n{e}")
            return
        self.filtrada = sosfiltfilt(sos, self.ruidosa)
        self.graficar()

    # ---------- Reproducción ----------
    def play(self, senal):
        if senal is None:
            messagebox.showinfo("Info", "No hay señal para reproducir todavía.")
            return
        sd.stop()
        sd.play(senal.astype(np.float32), self.fs)

    # ---------- 4) Gráficas ----------
    def _espectro(self, x):
        X = np.abs(np.fft.rfft(x)) / len(x)
        f = np.fft.rfftfreq(len(x), 1 / self.fs)
        return f, 20 * np.log10(X + 1e-12)

    def graficar(self):
        self.fig.clear()
        ax1 = self.fig.add_subplot(2, 1, 1)
        ax2 = self.fig.add_subplot(2, 1, 2)
        t = np.arange(len(self.original)) / self.fs
        paso = max(1, len(t) // 20000)  # submuestreo solo para dibujar rápido

        ax1.plot(t[::paso], self.ruidosa[::paso], label="Sin filtro", alpha=0.7)
        f, S = self._espectro(self.ruidosa)
        ax2.plot(f, S, label="Sin filtro", alpha=0.7)
        if self.filtrada is not None:
            ax1.plot(t[::paso], self.filtrada[::paso], label="Con filtro", alpha=0.8)
            f, S = self._espectro(self.filtrada)
            ax2.plot(f, S, label="Con filtro", alpha=0.8)

        ax1.set(title="Señal en el tiempo", xlabel="Tiempo (s)", ylabel="Amplitud")
        ax2.set(title="Espectro de frecuencias", xlabel="Frecuencia (Hz)", ylabel="Magnitud (dB)",
                xscale="log", xlim=(F_MIN, min(F_MAX, self.fs / 2)))
        for ax in (ax1, ax2):
            ax.grid(True, alpha=0.3)
            ax.legend(loc="upper right")
        self.fig.tight_layout()
        self.canvas.draw()

    def guardar_jpg(self):
        if not self._hay_audio():
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".jpg",
                                            filetypes=[("Imagen JPG", "*.jpg")])
        if ruta:
            self.fig.savefig(ruta, format="jpg", dpi=150)
            messagebox.showinfo("Listo", f"Gráfica guardada en:\n{ruta}")


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1250x750")
    App(root)
    root.mainloop()
