"""Lógica del generador de QR (sin interfaz gráfica)."""

import io
import re
from pathlib import Path
from urllib.parse import urlsplit

import segno
from PIL import Image

FORMATS = ("png", "jpg", "svg", "pdf")
BORDER = 4  # zona blanca obligatoria alrededor del QR, en módulos
MIN_PIXELS = 1000  # ancho mínimo de PNG y JPG

_DOMAIN = re.compile(
    r"(?:(?:[^\W_]|-)+\.)+(?P<tld>[^\W\d_]{2,24})"  # ejemplo.com, www.peña.mx
    r"(?::\d{1,5})?(?P<rest>[/?#]\S*)?"
)
# "foto.jpg" tiene forma de dominio, pero es un nombre de archivo
_FILE_EXTENSIONS = {
    "doc", "docx", "exe", "gif", "jpeg", "jpg", "mp3", "mp4",
    "pdf", "png", "ppt", "pptx", "svg", "txt", "xls", "xlsx",
}


class TextTooLongError(ValueError):
    """El texto no cabe en un código QR."""


def normalize(text):
    """Devuelve lo que irá dentro del QR: a un dominio suelto le antepone https://."""
    text = text.rstrip("\r\n")  # al pegar suele colarse un salto de línea invisible
    candidate = text.strip()
    match = _DOMAIN.fullmatch(candidate)
    if match and (match["rest"] or match["tld"].lower() not in _FILE_EXTENSIONS):
        return "https://" + candidate
    return text


def make_qr(data):
    """Crea el QR (corrección de errores M o mejor)."""
    options = {}
    if not data.isascii():
        # UTF-8 sin ECI: es lo que los celulares reconocen mejor para acentos y ñ
        options = {"mode": "byte", "encoding": "utf-8"}
    try:
        return segno.make_qr(data, error="m", **options)
    except segno.DataOverflowError as exc:
        raise TextTooLongError(data[:50]) from exc


def to_image(qr, scale):
    """Imagen en blanco y negro; cada módulo mide exactamente `scale` píxeles."""
    size = qr.symbol_size(border=BORDER)[0]
    pixels = bytes(0 if dark else 255 for row in qr.matrix_iter(border=BORDER) for dark in row)
    image = Image.frombytes("L", (size, size), pixels)
    return image.resize((size * scale, size * scale), Image.Resampling.NEAREST)


def save(qr, path, fmt):
    """Guarda el QR en `path` con el formato pedido. Lanza OSError si no se puede escribir."""
    if fmt not in FORMATS:
        raise ValueError(f"Formato no soportado: {fmt}")
    buffer = io.BytesIO()
    if fmt in ("png", "jpg"):
        size = qr.symbol_size(border=BORDER)[0]
        image = to_image(qr, scale=-(-MIN_PIXELS // size))  # división redondeada hacia arriba
        if fmt == "png":
            image.save(buffer, "PNG")
        else:
            image.save(buffer, "JPEG", quality=95)
    else:
        qr.save(buffer, kind=fmt, scale=10, border=BORDER, dark="#000", light="#fff")
    Path(path).write_bytes(buffer.getvalue())


def default_filename(data):
    """Nombre sugerido (sin extensión). No incluye texto libre ni contraseñas de wifi."""
    if data.upper().startswith("WIFI:"):
        return "qr-wifi"
    if data.lower().startswith(("http://", "https://")):
        try:
            host = urlsplit(data).hostname or ""
        except ValueError:
            host = ""
        slug = re.sub(r"\W+", "-", host.removeprefix("www.")).strip("-")[:40]
        if slug:
            return "qr-" + slug
    return "codigo-qr"
