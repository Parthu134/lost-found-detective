from typing import Any

from app.utils.helpers import nearest_color_name

from .similarity_engine import SimilarityEngine
from .text_analyzer import TextAnalyzer


class MatchScorer:
    """Combines multimodal signals into weighted investigator scores and student-safe explanations."""

    agent_name = "Matching Agent"

    WEIGHTS = {
        "visual": 0.25,
        "color": 0.10,
        "text": 0.30,
        "category": 0.10,
        "location": 0.15,
        "time": 0.10,
    }

    def __init__(
        self,
        similarity_engine: SimilarityEngine | None = None,
        text_analyzer: TextAnalyzer | None = None,
    ) -> None:
        self.similarity_engine = similarity_engine or SimilarityEngine()
        self.text_analyzer = text_analyzer or TextAnalyzer()

    def _build_student_explanations(
        self,
        lost: dict[str, Any],
        found: dict[str, Any],
        *,
        visual_score: float,
        color_score: float,
        text_score: float,
        category_score: float,
        location_score: float,
        time_score: float,
        shared_keywords: list[str],
    ) -> tuple[list[str], str]:
        """Generate 2-3 factual plain-English reasons grounded strictly in measured evidence."""
        reasons: list[str] = []
        color_name = nearest_color_name(found.get("dominant_color"))
        found_cat = (found.get("category") or "item").strip()
        found_loc = (found.get("location") or "").strip()

        if text_score >= 45 and shared_keywords:
            terms = ", ".join(shared_keywords[:3])
            reasons.append(f"Both reports mention matching details ({terms}).")
        elif text_score >= 45:
            reasons.append("Both reports describe a similar item.")

        if visual_score >= 65 and color_score >= 65:
            reasons.append(
                f"The item photographs show a similar {color_name.lower()} colour and appearance."
                if color_name != "Unknown"
                else "The item photographs show a similar colour and appearance."
            )
        elif visual_score >= 65:
            reasons.append("The item photographs show a similar visual appearance.")
        elif color_score >= 68 and color_name != "Unknown":
            reasons.append(f"Both items appear to have a similar {color_name.lower()} colour.")

        if location_score >= 65 and found_loc:
            reasons.append(f"Both reports mention locations near {found_loc}.")

        if len(reasons) < 2 and category_score >= 100:
            reasons.append(f"Both reports are listed under the {found_cat} category.")

        if len(reasons) < 2 and time_score >= 70:
            reasons.append("The found report was logged around the same time.")

        if not reasons:
            reasons.append("Listed as a recent campus found item that may match your report.")

        # Short summary line for student candidate cards
        summary_parts: list[str] = []
        if color_name != "Unknown":
            summary_parts.append(f"{color_name} {found_cat.lower()}")
        else:
            summary_parts.append(found_cat)

        if visual_score >= 65:
            summary_parts.append("with a similar appearance")
        elif text_score >= 45 and shared_keywords:
            summary_parts.append(f"matching '{shared_keywords[0]}'")
        elif location_score >= 65 and found_loc:
            summary_parts.append(f"reported near {found_loc}")

        card_summary = " ".join(summary_parts).strip()
        return reasons[:3], card_summary

    def score_candidate(self, lost: dict[str, Any], found: dict[str, Any]) -> dict[str, Any]:
        visual_score, visual_detail = self.similarity_engine.compare_visual(lost, found)
        color_score, color_detail = self.similarity_engine.compare_color(lost, found)
        desc_res = self.text_analyzer.compare(lost, found)
        ctx_res = self.similarity_engine.compare_context(lost, found)

        text_score = desc_res["score"]
        category_score = ctx_res["category_score"]
        location_score = ctx_res["location_score"]
        time_score = ctx_res["time_score"]

        total = (
            self.WEIGHTS["visual"] * visual_score
            + self.WEIGHTS["color"] * color_score
            + self.WEIGHTS["text"] * text_score
            + self.WEIGHTS["category"] * category_score
            + self.WEIGHTS["location"] * location_score
            + self.WEIGHTS["time"] * time_score
        )
        total_rounded = round(total, 1)

        if total_rounded >= 70:
            band = "Strong Candidate"
        elif total_rounded >= 45:
            band = "Moderate Candidate"
        else:
            band = "Weak Candidate"

        reasons = [
            {
                "key": "visual",
                "label": "Visual similarity",
                "score": round(visual_score),
                "weight": int(self.WEIGHTS["visual"] * 100),
                "detail": visual_detail,
            },
            {
                "key": "text",
                "label": "Text similarity",
                "score": round(text_score),
                "weight": int(self.WEIGHTS["text"] * 100),
                "detail": desc_res["detail"],
            },
            {
                "key": "color",
                "label": "Color similarity",
                "score": round(color_score),
                "weight": int(self.WEIGHTS["color"] * 100),
                "detail": color_detail,
            },
            {
                "key": "category",
                "label": "Category match",
                "score": round(category_score),
                "weight": int(self.WEIGHTS["category"] * 100),
                "detail": ctx_res["category_detail"],
            },
            {
                "key": "location",
                "label": "Location match",
                "score": round(location_score),
                "weight": int(self.WEIGHTS["location"] * 100),
                "detail": ctx_res["location_detail"],
            },
            {
                "key": "time",
                "label": "Time match",
                "score": round(time_score),
                "weight": int(self.WEIGHTS["time"] * 100),
                "detail": ctx_res["time_detail"],
            },
        ]

        top_signals = [
            r["label"].lower()
            for r in sorted(reasons, key=lambda x: x["score"], reverse=True)[:2]
            if r["score"] >= 50
        ]
        if top_signals:
            explanation = (
                f"Ranked as a {band.lower()} ({total_rounded}/100), driven primarily by "
                f"{' and '.join(top_signals)}. {desc_res['detail']} {ctx_res['location_detail']}"
            )
        else:
            explanation = (
                f"Low overall alignment ({total_rounded}/100). Limited overlap across visual, "
                "description, and campus context signals."
            )

        why_it_matches, card_summary = self._build_student_explanations(
            lost,
            found,
            visual_score=visual_score,
            color_score=color_score,
            text_score=text_score,
            category_score=category_score,
            location_score=location_score,
            time_score=time_score,
            shared_keywords=desc_res["shared_keywords"],
        )

        # Build concise human-readable match summary with zero weights/percentages/Hamming jargon
        lost_cat = (lost.get("category") or found.get("category") or "item").strip()
        color_name = nearest_color_name(found.get("dominant_color") or lost.get("dominant_color"))
        summary_sentences: list[str] = []
        if desc_res["shared_keywords"]:
            terms = " ".join(desc_res["shared_keywords"][:3])
            color_prefix = f"{color_name.lower()} " if color_name != "Unknown" else ""
            summary_sentences.append(
                f"Both reports describe a {color_prefix}{terms} belonging to the {lost_cat} category."
            )
        elif text_score >= 45 or category_score >= 100:
            summary_sentences.append(
                f"Both reports describe a similar item in the {lost_cat} category."
            )
        else:
            summary_sentences.append(
                f"This found item in the {lost_cat} category shares characteristics with the lost report."
            )

        if location_score >= 65 and time_score >= 70:
            summary_sentences.append(
                "The items were reported in nearby campus locations within a similar time period."
            )
        elif location_score >= 65:
            summary_sentences.append(
                f"Both reports mention nearby campus locations around {found.get('location') or lost.get('location')}."
            )
        elif time_score >= 70:
            summary_sentences.append("Both items were reported within a similar time period.")

        human_explanation = " ".join(summary_sentences).strip()

        return {
            "score": total_rounded,
            "confidence_band": band,
            "reasons": reasons,
            "explanation": explanation,
            "human_explanation": human_explanation,
            "why_it_matches": why_it_matches,
            "card_summary": card_summary,
            "text_method": desc_res["method"],
            "shared_keywords": desc_res["shared_keywords"],
            "disclaimer": (
                "This is an AI-generated potential match. It does not confirm ownership. "
                "Please complete ownership verification before collecting the item."
            ),
        }
