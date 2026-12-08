from datetime import datetime
import re

from app.core.exceptions import ValidationError

COLOR_NAMES = [
    ("Black", (25, 25, 28)),
    ("Charcoal", (62, 66, 72)),
    ("Slate Grey", (120, 126, 134)),
    ("Silver", (188, 194, 200)),
    ("White", (240, 240, 242)),
    ("Navy Blue", (28, 48, 92)),
    ("Blue", (46, 108, 196)),
    ("Teal", (34, 138, 142)),
    ("Forest Green", (38, 105, 58)),
    ("Lime Green", (148, 198, 62)),
    ("Yellow", (232, 198, 52)),
    ("Orange", (224, 120, 44)),
    ("Red", (190, 44, 48)),
    ("Maroon", (112, 32, 42)),
    ("Pink", (214, 118, 152)),
    ("Purple", (116, 68, 162)),
    ("Brown", (118, 76, 46)),
    ("Beige", (206, 188, 156)),
]

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]")
_WORD_RE = re.compile(r"[a-z0-9]+")


def sanitize_filename(filename: str) -> str:
    """Return a filesystem- and URL-safe filename derived from user input."""
    return _SAFE_FILENAME_RE.sub("_", filename or "item.jpg")


def validate_iso_datetime(value: str) -> str:
    """Validate and return an ISO-8601 timestamp string or raise ValidationError."""
    cleaned = (value or "").strip()
    try:
        datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        return cleaned
    except ValueError as exc:
        raise ValidationError("reported_at must be a valid ISO-8601 date/time string.") from exc


def nearest_color_name(rgb: list[int] | tuple[int, int, int] | None) -> str:
    """Map an RGB triplet to the closest named palette color."""
    if not rgb or len(rgb) < 3:
        return "Unknown"
    r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
    best_name = "Unknown"
    best_dist = float("inf")
    for name, ref in COLOR_NAMES:
        dist = (r - ref[0]) ** 2 + (g - ref[1]) ** 2 + (b - ref[2]) ** 2
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def tokenize_alnum(text: str) -> list[str]:
    """Extract lowercase alphanumeric word tokens from text."""
    return _WORD_RE.findall((text or "").lower())


def classify_confidence_tier(score: float) -> str:
    """Convert a numeric match score (0-100) into Strong, Moderate, or Low confidence."""
    if score >= 70.0:
        return "Strong"
    if score >= 45.0:
        return "Moderate"
    return "Low"
