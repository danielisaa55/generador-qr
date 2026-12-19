# 🔳 Generador de QR

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/plataforma-Windows-0078D6?logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/status-funcional-brightgreen)

Programa de Windows para crear códigos QR y guardarlos en PNG, JPG, SVG o PDF.
No necesita internet ni tener Python instalado.

## Usar

1. Descarga `GeneradorQR.exe` de la sección **Releases** y ábrelo.
2. Pega tu link o escribe un texto; el QR aparece al momento.
3. Elige el formato para guardarlo.

Si escribes `ejemplo.com` sin `https://`, se le agrega. Debajo del QR siempre se ve
qué quedó dentro. El QR es estático: no caduca ni depende de ningún servidor.

Antes de imprimir un QR, pruébalo con un celular.

Como el `.exe` no está firmado, Windows puede mostrar el aviso "Windows protegió su PC"
al abrirlo en otra computadora.

## Volver a generar el `.exe`

Necesitas Python 3.12 (de python.org). Ejecuta `build.bat`: instala las dependencias,
corre las pruebas y deja el resultado en `dist\GeneradorQR.exe`.

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `app.py` | La ventana |
| `qr_logic.py` | Crear y guardar el QR |
| `test_qr_logic.py` | Pruebas |
| `requirements.txt` | Librerías que usa el programa |
| `requirements-dev.txt` | Librerías para probar y empaquetar |

"QR Code" es marca registrada de Denso Wave.
