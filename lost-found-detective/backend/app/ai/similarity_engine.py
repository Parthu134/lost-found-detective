from datetime import datetime
import logging
from typing import Any

from rapidfuzz.fuzz import token_set_ratio

from app.utils.helpers import nearest_color_name

logger = logging.getLogger(__name__)

RELATED_CATEGORIES = {
    frozenset({"Wallet", "ID Card"}),
    frozenset({"Bag", "Clothing"}),
    frozenset({"Electronics", "Accessories"}),
}


class SimilarityEngine:
    """Computes visual, color, location, timestamp, and category similarity signals."""

    def compare_visual(self, lost: dict[str, Any], found: dict[str, Any]) -> tuple[float, str]:
        hash_a = lost.get("visual_hash")
        hash_b = found.get("visual_hash")
        if not hash_a or not hash_b:
            return 0.0, "Missing visual fingerprint on one or both items."
        try:
            distance = (int(hash_a, 16) ^ int(hash_b, 16)).bit_count()
        except ValueError:
            return 0.0, "Invalid visual hash format."
        score = max(0.0, 100.0 * (1.0 - distance / 64.0))
        if score >= 80:
            note = f"Strong perceptual hash alignment (Hamming distance {distance}/64)."
        elif score >= 55:
            note = f"Moderate structural similarity (Hamming distance {distance}/64)."
        else:
            note = f"Low structural hash overlap (Hamming distance {distance}/64)."
        return round(score, 1), note

    def compare_color(self, lost: dict[str, Any], found: dict[str, Any]) -> tuple[float, str]:
        col_a = lost.get("dominant_color")
        col_b = found.get("dominant_color")
        if not col_a or not col_b or len(col_a) < 3 or len(col_b) < 3:
            return 0.0, "Dominant color profile unavailable."

        r1, g1, b1 = int(col_a[0]), int(col_a[1]), int(col_a[2])
        r2, g2, b2 = int(col_b[0]), int(col_b[1]), int(col_b[2])
        rmean = (r1 + r2) / 2.0
        dr, dg, db = r1 - r2, g1 - g2, b1 - b2
        dist = (
            ((2 + rmean / 256.0) * dr * dr)
            + 4 * dg * dg
            + ((2 + (255 - rmean) / 256.0) * db * db)
        ) ** 0.5
        max_dist = 764.83
        score = max(0.0, 100.0 * (1.0 - dist / max_dist))

        name_a = nearest_color_name(col_a)
        name_b = nearest_color_name(col_b)
        return round(score, 1), f"Lost tone: {name_a} vs Found tone: {name_b}."

    def compare_context(self, lost: dict[str, Any], found: dict[str, Any]) -> dict[str, Any]:
        loc_a = (lost.get("location") or "").strip().lower()
        loc_b = (found.get("location") or "").strip().lower()

        if loc_a and loc_a == loc_b:
            location_score = 100.0
            location_detail = f"Exact campus location match ({lost.get('location')})."
        elif loc_a and loc_b and (loc_a in loc_b or loc_b in loc_a):
            location_score = 80.0
            location_detail = (
                f"Closely related location ({lost.get('location')} vs {found.get('location')})."
            )
        elif loc_a and loc_b:
            fuzzy_loc = float(token_set_ratio(loc_a, loc_b))
            location_score = round(fuzzy_loc * 0.75, 1) if fuzzy_loc >= 50 else 0.0
            location_detail = (
                f"Partial campus zone overlap ({lost.get('location')} vs {found.get('location')})."
                if location_score > 0
                else f"Different campus locations ({lost.get('location')} vs {found.get('location')})."
            )
        else:
            location_score = 0.0
            location_detail = "Location metadata incomplete."

        time_score = 0.0
        hours_apart = None
        time_detail = "Timestamp could not be parsed."
        try:
            t_lost = datetime.fromisoformat(str(lost["reported_at"]).replace("Z", "+00:00"))
            t_found = datetime.fromisoformat(str(found["reported_at"]).replace("Z", "+00:00"))
            delta_hours = (t_found - t_lost).total_seconds() / 3600.0
            hours_apart = round(abs(delta_hours), 1)

            if delta_hours < -6.0:
                time_score = max(0.0, 75.0 * (1.0 - abs(delta_hours) / 120.0))
                time_detail = f"Found timestamp is {hours_apart}h before reported lost time."
            else:
                if hours_apart <= 24:
                    time_score = 100.0 - (hours_apart / 24.0) * 18.0
                elif hours_apart <= 72:
                    time_score = 82.0 - ((hours_apart - 24.0) / 48.0) * 32.0
                else:
                    time_score = max(0.0, 50.0 * (1.0 - (hours_apart - 72.0) / 168.0))
                time_detail = f"Reported {hours_apart}h apart."
        except (KeyError, TypeError, ValueError) as exc:
            logger.debug("Could not parse item timestamps for context scoring: %s", exc)

        cat_a = (lost.get("category") or "").strip()
        cat_b = (found.get("category") or "").strip()
        if cat_a and cat_a.lower() == cat_b.lower():
            category_score = 100.0
            category_detail = f"Exact category match ({cat_a})."
        elif frozenset({cat_a, cat_b}) in RELATED_CATEGORIES:
            category_score = 45.0
            category_detail = f"Related categories ({cat_a} / {cat_b})."
        else:
            category_score = 0.0
            category_detail = f"Different categories ({cat_a} vs {cat_b})."

        return {
            "location_score": round(location_score, 1),
            "location_detail": location_detail,
            "time_score": round(time_score, 1),
            "time_detail": time_detail,
            "hours_apart": hours_apart,
            "category_score": round(category_score, 1),
            "category_detail": category_detail,
        }
