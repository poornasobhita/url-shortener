"""
QR code generation utility.

Uses the `qrcode` library to generate QR codes as PNG images.  When
integrated with FastAPI, the function returns bytes that can be served
directly as a response.  The QR code encodes the provided URL.
"""

import io
from typing import Optional

import qrcode
from qrcode.image.pil import PilImage


def generate_qr_code(url: str) -> bytes:
    """Generate a QR code for the given URL and return it as PNG bytes.

    Args:
        url: The URL to encode in the QR code.

    Returns:
        PNG image data representing the QR code.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img: PilImage = qr.make_image(fill_color="black", back_color="white")
    with io.BytesIO() as buf:
        img.save(buf, format="PNG")
        return buf.getvalue()