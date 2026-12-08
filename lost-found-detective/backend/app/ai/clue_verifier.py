from typing import Any

from rapidfuzz.fuzz import partial_ratio, ratio, token_set_ratio

from app.utils.helpers import tokenize_alnum

VALUABLE_CATEGORIES = {"electronics", "wallet", "id card", "keys"}
VALUABLE_KEYWORDS = {
    "laptop",
    "macbook",
    "iphone",
    "phone",
    "tablet",
    "ipad",
    "airpods",
    "earbuds",
    "watch",
    "camera",
    "wallet",
    "passport",
    "license",
    "key",
    "keys",
    "card",
}
FILLER_WORDS = {
    "the",
    "a",
    "an",
    "is",
    "are",
    "on",
    "in",
    "at",
    "it",
    "my",
    "has",
    "with",
    "of",
    "and",
    "to",
    "inside",
    "under",
}


def _meaningful_words(text: str) -> set[str]:
    return {w for w in tokenize_alnum(text) if len(w) > 1 and w not in FILLER_WORDS}


def requires_supervised_handover(item: dict[str, Any]) -> bool:
    category = (item.get("category") or "").strip().lower()
    if category in VALUABLE_CATEGORIES:
        return True
    tokens = set(tokenize_alnum(f"{item.get('title', '')} {item.get('description', '')}"))
    return bool(tokens & VALUABLE_KEYWORDS)


class ClueVerifier:
    """Evaluates claimant responses against private finder clues without leaking the clue."""

    agent_name = "Verification Agent"

    def build_challenge(self, found_item: dict[str, Any]) -> str:
        category = (found_item.get("category") or "item").lower()
        return (
            f"Describe the private identifying detail recorded by the finder for this {category} "
            "(for example: a hidden sticker, engraving, lock-screen detail, or inside item)."
        )

    def evaluate(self, found_item: dict[str, Any], answer: str) -> dict[str, Any]:
        clue = (found_item.get("private_clue") or "").strip()
        cleaned_answer = (answer or "").strip()
        supervised = requires_supervised_handover(found_item)

        if not clue:
            return {
                "verified": False,
                "state": "inconclusive",
                "confidence": 0.0,
                "requires_supervised_handover": True,
                "handover_protocol": (
                    "No private clue is on file. Route this claim to the Campus Lost & Found desk "
                    "for manual ID verification."
                ),
                "challenge_prompt": self.build_challenge(found_item),
                "message": "Verification is inconclusive because no private clue was recorded. Escalate to campus staff.",
            }

        a_low = cleaned_answer.lower()
        c_low = clue.lower()

        r_full = ratio(a_low, c_low)
        r_token = token_set_ratio(a_low, c_low)
        r_partial = partial_ratio(a_low, c_low)

        clue_words = _meaningful_words(c_low)
        ans_words = _meaningful_words(a_low)
        keyword_overlap = (
            len(clue_words & ans_words) / len(clue_words) * 100.0 if clue_words else 0.0
        )

        confidence = round(
            0.25 * r_full + 0.35 * r_token + 0.20 * r_partial + 0.20 * keyword_overlap, 1
        )

        if confidence >= 72.0:
            state = "verified"
            verified = True
            message = (
                "Private clue verified strongly. Proceed to a supervised campus handover."
                if supervised
                else "Private clue verified strongly. You may confirm item recovery."
            )
        elif confidence >= 48.0:
            state = "inconclusive"
            verified = False
            message = (
                "Claimant's response partially overlaps with the private clue, but evidence is inconclusive. "
                "Request one more specific detail or escalate to campus security/admin."
            )
        else:
            state = "failed"
            verified = False
            message = "Claimant's response did not match the private clue recorded by the finder."

        handover_protocol = (
            "Supervised handover required: complete return at the Campus Security / Student Services desk "
            "with student ID verification."
            if supervised
            else "Standard campus pickup recommended at a staffed campus desk."
        )

        return {
            "verified": verified,
            "state": state,
            "confidence": confidence,
            "requires_supervised_handover": supervised,
            "handover_protocol": handover_protocol,
            "challenge_prompt": self.build_challenge(found_item),
            "message": message,
        }
