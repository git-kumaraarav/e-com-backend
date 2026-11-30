from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps


def optimize_product_image(uploaded_file, max_size=(1600, 1600), quality=82):
    img = Image.open(uploaded_file)
    img = ImageOps.exif_transpose(img)

    # Keep alpha channel if PNG/WebP has transparency; otherwise convert to RGB
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
    else:
        img = img.convert("RGB")

    img.thumbnail(max_size, Image.Resampling.LANCZOS)

    buffer = BytesIO()
    img.save(buffer, format="WEBP", quality=quality, method=4)
    buffer.seek(0)

    stem = Path(uploaded_file.name).stem
    return ContentFile(buffer.read(), name=f"{stem}.webp")