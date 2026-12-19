import xml.etree.ElementTree as ET

import pytest
import zxingcpp
from PIL import Image

import qr_logic


@pytest.mark.parametrize(
    "text, expected",
    [
        ("ejemplo.com", "https://ejemplo.com"),
        ("www.x.mx/ruta", "https://www.x.mx/ruta"),
        ("  Ejemplo.COM  ", "https://Ejemplo.COM"),
        ("ejemplo.com\r\n", "https://ejemplo.com"),
        ("sub.dominio.com.mx:8080/a?b=1#c", "https://sub.dominio.com.mx:8080/a?b=1#c"),
        ("peña.mx/menú", "https://peña.mx/menú"),
        ("ejemplo.com/carta.pdf", "https://ejemplo.com/carta.pdf"),
    ],
)
def test_bare_domain_gets_https(text, expected):
    assert qr_logic.normalize(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "http://ejemplo.com",
        "https://ejemplo.com",
        "mailto:juan@correo.com",
        "juan@correo.com",
        "tel:+526141234567",
        "WIFI:T:WPA;S:Mi.Red;P:clave.com;;",
        "Hola mundo",
        "Visita ejemplo.com hoy",
        "foto.jpg",
        "3.14",
        "localhost",
    ],
)
def test_other_text_is_unchanged(text):
    assert qr_logic.normalize(text) == text


@pytest.mark.parametrize("fmt", ["png", "jpg"])
@pytest.mark.parametrize(
    "text",
    [
        "ejemplo.com",
        "https://www.ejemplo.com/ruta?a=1&b=2",
        "ñ",
        "Año nuevo en Chihuahua: ñandú, café, ¿qué tal? ü É",
        "https://peña.mx/menú",
        "Sí 😀",
        "WIFI:T:WPA;S:Mi Casa;P:contraseña123;;",
        "mailto:juan@correo.com",
        "1234567890",
        "a" * 2000,
    ],
)
def test_round_trip(tmp_path, fmt, text):
    data = qr_logic.normalize(text)
    path = tmp_path / f"qr.{fmt}"
    qr_logic.save(qr_logic.make_qr(data), path, fmt)

    with Image.open(path) as image:
        assert image.width == image.height >= qr_logic.MIN_PIXELS
        results = zxingcpp.read_barcodes(image)

    assert [r.text for r in results] == [data]


def test_png_is_crisp_with_quiet_zone(tmp_path):
    qr = qr_logic.make_qr("https://ejemplo.com")
    path = tmp_path / "qr.png"
    qr_logic.save(qr, path, "png")
    with Image.open(path) as image:
        assert {color for _, color in image.getcolors()} == {0, 255}
        scale = image.width // qr.symbol_size(border=qr_logic.BORDER)[0]
        margin = qr_logic.BORDER * scale
        assert image.width % scale == 0
        assert image.crop((0, 0, image.width, margin)).getextrema() == (255, 255)
        assert image.crop((0, 0, margin, image.height)).getextrema() == (255, 255)
        assert image.getpixel((margin, margin)) == 0


@pytest.mark.parametrize("text", ["a", "https://ejemplo.com", "x" * 500])
def test_error_correction_is_m_or_better(text):
    qr = qr_logic.make_qr(text)
    assert qr.error in ("M", "Q", "H")
    assert not qr.is_micro


def test_svg_is_valid(tmp_path):
    path = tmp_path / "qr.svg"
    qr_logic.save(qr_logic.make_qr("https://ejemplo.com"), path, "svg")
    root = ET.parse(path).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    background, modules = root.iter("{http://www.w3.org/2000/svg}path")
    assert background.get("fill") == "#fff"
    assert modules.get("stroke") == "#000"


def test_pdf_looks_valid(tmp_path):
    path = tmp_path / "qr.pdf"
    qr_logic.save(qr_logic.make_qr("https://ejemplo.com"), path, "pdf")
    content = path.read_bytes()
    assert content.startswith(b"%PDF-")
    assert content.rstrip().endswith(b"%%EOF")


def test_too_long_text():
    with pytest.raises(qr_logic.TextTooLongError):
        qr_logic.make_qr("a" * 5000)


def test_unwritable_path(tmp_path):
    with pytest.raises(OSError):
        qr_logic.save(qr_logic.make_qr("hola"), tmp_path / "no-existe" / "qr.png", "png")


@pytest.mark.parametrize(
    "data, expected",
    [
        ("https://www.ejemplo.com/ruta", "qr-ejemplo-com"),
        ("WIFI:T:WPA;S:Casa;P:secreta;;", "qr-wifi"),
        ("Hola mundo", "codigo-qr"),
        ("http://[", "codigo-qr"),
    ],
)
def test_default_filename(data, expected):
    assert qr_logic.default_filename(data) == expected
