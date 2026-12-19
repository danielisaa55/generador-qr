"""Generador de códigos QR: ventana principal."""

import ctypes
import sys
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

import qr_logic

FILE_TYPES = {
    "png": ("Imagen PNG", "*.png"),
    "jpg": ("Imagen JPG", "*.jpg *.jpeg"),
    "svg": ("Vector SVG", "*.svg"),
    "pdf": ("Documento PDF", "*.pdf"),
}


def enable_dpi_awareness():
    """Evita que Windows muestre la ventana borrosa con escalado de 125 % o 150 %."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()


def shorten(text, limit=110):
    text = text.replace("\r", "").replace("\n", " ↵ ")
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]} … {text[-half:]}"


class App:
    def __init__(self, root):
        self.root = root
        self.qr = None
        self.data = ""
        self._pending = None

        scaling = root.winfo_fpixels("1i") / 96

        def px(value):
            return round(value * scaling)

        # En pantallas bajas se achica la vista previa para que los botones no queden fuera
        self.preview_size = min(px(340), root.winfo_screenheight() * 2 // 5)

        root.title("Generador de QR")
        root.resizable(False, False)
        main = ttk.Frame(root, padding=px(24))
        main.pack()

        ttk.Label(main, text="Pega tu link o escribe un texto:").pack(anchor="w")
        self.text = tk.StringVar()
        entry = ttk.Entry(main, textvariable=self.text, font=("Segoe UI", 11))
        entry.pack(fill="x", ipady=px(3), pady=(px(6), px(16)))

        box = tk.Frame(
            main,
            width=self.preview_size,
            height=self.preview_size,
            bg="white",
            highlightthickness=1,
            highlightbackground="#c8c8c8",
        )
        box.pack()
        box.pack_propagate(False)
        self.preview = tk.Label(box, bg="white", fg="#777777", bd=0)
        self.preview.pack(expand=True)

        background = ttk.Style().lookup("TFrame", "background")
        self.status = tk.Label(
            main, height=3, wraplength=self.preview_size, justify="center", bg=background
        )
        self.status.pack(fill="x", pady=px(10))

        ttk.Label(main, text="Guardar como:").pack(anchor="w")
        row = ttk.Frame(main)
        row.pack(fill="x", pady=(px(6), 0))
        self.buttons = []
        for column, fmt in enumerate(qr_logic.FORMATS):
            button = ttk.Button(row, text=fmt.upper(), width=7, command=lambda f=fmt: self.save(f))
            button.grid(row=0, column=column, sticky="ew", padx=px(3), ipady=px(4))
            row.columnconfigure(column, weight=1, uniform="format")
            self.buttons.append(button)

        self.text.trace_add("write", self._on_change)
        self.refresh()
        entry.focus_set()

    def _on_change(self, *_):
        # Espera una pausa corta al escribir para que los textos largos no traben la ventana
        self._cancel_pending()
        self._pending = self.root.after(120, self.refresh)

    def _cancel_pending(self):
        if self._pending is not None:
            self.root.after_cancel(self._pending)
            self._pending = None

    def refresh(self):
        self._cancel_pending()
        text = self.text.get()
        self.qr = None
        self.data = ""
        if not text.strip():
            self._show_message("Aquí aparecerá tu código QR", "Escribe o pega algo para empezar.")
            return
        data = qr_logic.normalize(text)
        try:
            qr = qr_logic.make_qr(data)
        except qr_logic.TextTooLongError:
            self._show_message(
                "Texto demasiado largo",
                "No cabe en un código QR. Acórtalo e inténtalo de nuevo.",
                error=True,
            )
            return
        except UnicodeError:
            self._show_message(
                "Texto no válido",
                "Hay un carácter que no se puede codificar. Bórralo e inténtalo de nuevo.",
                error=True,
            )
            return

        self.qr, self.data = qr, data
        modules = qr.symbol_size(border=qr_logic.BORDER)[0]
        image = qr_logic.to_image(qr, scale=max(1, self.preview_size // modules))
        photo = ImageTk.PhotoImage(image, master=self.root)
        self.preview.configure(image=photo, text="")
        self.preview.image = photo  # sin esta referencia Tk pierde la imagen
        self._set_status(f"El QR contiene: {shorten(data)}")
        self._set_buttons("!disabled")

    def _show_message(self, preview_text, status_text, error=False):
        self.preview.configure(image="", text=preview_text)
        self.preview.image = None
        self._set_status(status_text, error)
        self._set_buttons("disabled")

    def _set_status(self, text, error=False):
        self.status.configure(text=text, fg="#b00020" if error else "#222222")

    def _set_buttons(self, state):
        for button in self.buttons:
            button.state([state])

    def save(self, fmt):
        if self._pending is not None:
            self.refresh()
        if self.qr is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title=f"Guardar como {fmt.upper()}",
            initialfile=f"{qr_logic.default_filename(self.data)}.{fmt}",
            defaultextension=f".{fmt}",
            filetypes=[FILE_TYPES[fmt]],
        )
        if not path:
            return
        valid_suffixes = {s.lstrip("*") for s in FILE_TYPES[fmt][1].split()}
        if Path(path).suffix.lower() not in valid_suffixes:
            path = f"{path}.{fmt}"
            if Path(path).exists() and not messagebox.askyesno(
                "Reemplazar archivo",
                f"Ya existe {Path(path).name}. ¿Quieres reemplazarlo?",
                parent=self.root,
            ):
                return
        try:
            qr_logic.save(self.qr, path, fmt)
        except OSError as exc:
            self._set_status("No se pudo guardar el archivo.", error=True)
            messagebox.showerror(
                "No se pudo guardar",
                "No se pudo escribir el archivo. Revisa que no esté abierto en otro programa "
                f"y que tengas permiso en esa carpeta.\n\nDetalle: {exc.strerror or exc}",
                parent=self.root,
            )
            return
        self._set_status(f"Guardado: {shorten(str(Path(path)))}")


def selftest(out_dir):
    """Prueba sin intervención: arma la ventana (oculta) y guarda los 4 formatos."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        root = tk.Tk()
        root.withdraw()
        app = App(root)
        app.text.set("ejemplo.com/menú-ñ")
        app.refresh()
        root.update()
        for fmt in qr_logic.FORMATS:
            qr_logic.save(app.qr, out_dir / f"selftest.{fmt}", fmt)
        root.destroy()
    except Exception:
        (out_dir / "selftest-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return 1
    return 0


def main(argv):
    enable_dpi_awareness()
    if len(argv) == 2 and argv[0] == "--selftest":
        return selftest(argv[1])
    root = tk.Tk()
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
