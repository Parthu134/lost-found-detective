from io import BytesIO
from time import perf_counter

import imagehash
import numpy as np
from PIL import Image, ImageFilter, ImageStat

from app.core.exceptions import ValidationError
from app.models.item import VisionFeatures
from app.utils.helpers import nearest_color_name


class ImageAnalyzer:
    """Extracts perceptual hashes, color profiles, and visual traits from uploaded images."""

    agent_name = "Vision Agent"

    def analyze(self, file_bytes: bytes, category_hint: str = "") -> VisionFeatures:
        t0 = perf_counter()
        try:
            image = Image.open(BytesIO(file_bytes)).convert("RGB")
        except Exception as exc:
            raise ValidationError(
                "Could not read image. Upload a valid JPG, PNG, or WEBP image."
            ) from exc

        orig_w, orig_h = image.size
        thumb = image.copy()
        thumb.thumbnail((512, 512))

        phash = str(imagehash.phash(thumb))
        dhash = str(imagehash.dhash(thumb))

        cw, ch = thumb.size
        crop_box = (int(cw * 0.15), int(ch * 0.15), int(cw * 0.85), int(ch * 0.85))
        center_crop = thumb.crop(crop_box) if cw >= 20 and ch >= 20 else thumb
        dominant_rgb = list(center_crop.resize((1, 1)).getpixel((0, 0)))

        quantized = center_crop.quantize(colors=4, method=Image.Quantize.MEDIANCUT).convert("RGB")
        color_counts = sorted(quantized.getcolors(maxcolors=16) or [], reverse=True)
        palette = [
            {"rgb": list(rgb), "name": nearest_color_name(rgb)}
            for _, rgb in color_counts[:3]
        ]

        gray = thumb.convert("L")
        stat = ImageStat.Stat(gray)
        brightness = round(float(stat.mean[0]) / 255.0 * 100.0, 1)
        contrast = round(float(stat.stddev[0]) / 128.0 * 100.0, 1)

        edges = gray.filter(ImageFilter.FIND_EDGES)
        edge_arr = np.asarray(edges, dtype=np.float32)
        edge_density = round(float(np.mean(edge_arr > 35)) * 100.0, 1)

        aspect = orig_w / max(orig_h, 1)
        if aspect > 1.25:
            orientation = "landscape"
        elif aspect < 0.8:
            orientation = "portrait"
        else:
            orientation = "square"

        characteristics: list[str] = []
        if brightness < 32:
            characteristics.append("dark-toned surface")
        elif brightness > 72:
            characteristics.append("bright/light-toned surface")
        else:
            characteristics.append("mid-tone lighting")

        if edge_density > 22:
            characteristics.append("high structural/textured detail")
        elif edge_density > 10:
            characteristics.append("moderate visual detail")
        else:
            characteristics.append("smooth/minimal surface")

        characteristics.append(f"{orientation} framing ({orig_w}x{orig_h})")

        dominant_name = nearest_color_name(dominant_rgb)
        elapsed_ms = round((perf_counter() - t0) * 1000, 1)

        return VisionFeatures(
            visual_hash=phash,
            dhash=dhash,
            dominant_color=dominant_rgb,
            dominant_color_name=dominant_name,
            palette=palette,
            brightness=brightness,
            contrast=contrast,
            edge_density=edge_density,
            orientation=orientation,
            object_category=category_hint or "Unclassified Object",
            characteristics=characteristics,
            agent_trace=[
                {
                    "agent": self.agent_name,
                    "status": "completed",
                    "duration_ms": elapsed_ms,
                    "summary": (
                        f"Extracted pHash {phash[:8]}..., dominant tone {dominant_name}, "
                        f"and {len(characteristics)} visual traits."
                    ),
                }
            ],
        )
