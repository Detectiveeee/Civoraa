"""Image validation for public-notice scanning."""

from PIL import Image, UnidentifiedImageError
from io import BytesIO


MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def validate_image(data: bytes):
    if not data:
        raise ValueError("The uploaded image is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Images must be 5 MB or smaller.")
    try:
        image = Image.open(BytesIO(data))
        image.verify()
        image = Image.open(BytesIO(data))
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("Upload a valid JPEG, PNG, or WebP image.") from exc
    mime_type = ALLOWED_FORMATS.get(image.format)
    if mime_type is None:
        raise ValueError("Upload a valid JPEG, PNG, or WebP image.")
    return image, mime_type
