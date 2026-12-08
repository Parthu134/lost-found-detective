from typing import Any

from rapidfuzz.fuzz import token_set_ratio
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.utils.helpers import tokenize_alnum


_SYNONYM_GROUPS = (
    {"charger", "adapter", "cable", "cord", "power", "brick"},
    {"earbuds", "earphones", "airpods", "headphones", "headset", "pods"},
    {"phone", "mobile", "smartphone", "iphone", "android", "handset"},
    {"bottle", "flask", "tumbler", "thermos", "sipper"},
    {"bag", "backpack", "knapsack", "rucksack", "satchel", "tote"},
    {"wallet", "purse", "cardholder", "pouch"},
    {"glasses", "spectacles", "eyeglasses", "sunglasses", "specs"},
    {"laptop", "notebook", "macbook", "chromebook"},
    {"keys", "keychain", "keyring", "fob"},
    {"card", "id", "badge", "pass"},
)

_CANONICAL_SYNONYM: dict[str, str] = {}
for _grp in _SYNONYM_GROUPS:
    _canon = sorted(_grp)[0]
    for _term in _grp:
        _CANONICAL_SYNONYM[_term] = _canon


def _clean_tokens(text: str) -> list[str]:
    return [t for t in tokenize_alnum(text) if len(t) > 1 and t not in ENGLISH_STOP_WORDS]


def _expand_synonyms(tokens: list[str]) -> str:
    expanded = list(tokens)
    for tok in tokens:
        canon = _CANONICAL_SYNONYM.get(tok)
        if canon and canon != tok:
            expanded.append(canon)
    return " ".join(expanded)


class TextAnalyzer:
    """Compares item descriptions using Sentence Transformers (optional) or hybrid TF-IDF."""

    agent_name = "Description Agent"

    def __init__(self, enable_sentence_transformers: bool = False) -> None:
        self._st_model = None
        self.mode = "tfidf-hybrid"
        if enable_sentence_transformers:
            try:
                from sentence_transformers import SentenceTransformer

                self._st_model = SentenceTransformer("all-MiniLM-L6-v2")
                self.mode = "sentence-transformers"
            except Exception:
                self._st_model = None
                self.mode = "tfidf-hybrid"

    def compare(self, lost: dict[str, Any], found: dict[str, Any]) -> dict[str, Any]:
        raw_a = f'{lost.get("title", "")} {lost.get("category", "")} {lost.get("description", "")}'.strip()
        raw_b = f'{found.get("title", "")} {found.get("category", "")} {found.get("description", "")}'.strip()

        raw_tokens_a = _clean_tokens(raw_a)
        raw_tokens_b = _clean_tokens(raw_b)
        tokens_a = {_CANONICAL_SYNONYM.get(t, t) for t in raw_tokens_a}
        tokens_b = {_CANONICAL_SYNONYM.get(t, t) for t in raw_tokens_b}
        shared_keywords = sorted(set(raw_tokens_a) & set(raw_tokens_b))
        if not shared_keywords:
            shared_keywords = sorted(tokens_a & tokens_b)

        text_a = f"{raw_a} {_expand_synonyms(raw_tokens_a)}".strip()
        text_b = f"{raw_b} {_expand_synonyms(raw_tokens_b)}".strip()

        if self._st_model is not None:
            embeddings = self._st_model.encode([text_a, text_b], normalize_embeddings=True)
            semantic_sim = float(max(0.0, min(1.0, embeddings[0] @ embeddings[1]))) * 100.0
            score = round(semantic_sim, 1)
            detail = (
                f"Semantic embedding similarity ({self.mode}). "
                + (
                    f"Shared terms: {', '.join(shared_keywords[:5])}."
                    if shared_keywords
                    else "Compared full semantic context."
                )
            )
            return {
                "score": score,
                "method": self.mode,
                "shared_keywords": shared_keywords,
                "detail": detail,
            }

        word_sim = 0.0
        char_sim = 0.0
        try:
            w_vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
            w_mat = w_vec.fit_transform([text_a, text_b])
            word_sim = float(cosine_similarity(w_mat[0:1], w_mat[1:2])[0][0]) * 100.0
        except ValueError:
            word_sim = 0.0

        try:
            c_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
            c_mat = c_vec.fit_transform([text_a, text_b])
            char_sim = float(cosine_similarity(c_mat[0:1], c_mat[1:2])[0][0]) * 100.0
        except ValueError:
            char_sim = 0.0

        fuzzy_sim = float(token_set_ratio(text_a.lower(), text_b.lower())) if (text_a and text_b) else 0.0
        union_len = len(tokens_a | tokens_b)
        jaccard = (len(shared_keywords) / union_len * 100.0) if union_len else 0.0

        combined = 0.35 * word_sim + 0.25 * char_sim + 0.25 * fuzzy_sim + 0.15 * jaccard
        score = round(min(100.0, max(0.0, combined)), 1)

        if shared_keywords:
            detail = f"Matched descriptive keywords: {', '.join(shared_keywords[:6])}."
        elif score >= 45:
            detail = "Moderate phrasing and partial term overlap across title and description."
        else:
            detail = "Few shared descriptive keywords between the two reports."

        return {
            "score": score,
            "method": self.mode,
            "shared_keywords": shared_keywords,
            "detail": detail,
        }
