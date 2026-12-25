"""RAG system for the Business FAQ Bot.

How it works:
    Question
      -> Embeddings (Gemini) or TF-IDF (no key, offline)
      -> Vector search (cosine similarity)
      -> Re-rank: if 2+ chunks match, keep only the most relevant
      -> Gemini (LLM) writes a short answer from those chunks only

Chunking is NOT page-by-page. business_info.md is split by topic:
one chunk per menu item / service / FAQ. Each chunk carries metadata
(id, section, title, source file, keywords) so the answer can be
traced back to the exact chunk it came from.

No paid service is used here. No Pinecone, no ChromaDB, no SQL.
Embeddings are stored in memory only, for this one run.
"""

import math
import os
import re

import config
import prompts

# Optional imports: the app must work even if these are missing.
try:
    import google.generativeai as genai
except Exception:  # pragma: no cover - missing library
    genai = None

try:
    import numpy as np
except Exception:  # pragma: no cover - missing library
    np = None

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except Exception:  # pragma: no cover - missing library
    TfidfVectorizer = None
    cosine_similarity = None


# ---------------------------------------------------------------------------
# Chunking: split business_info.md by topic, not by page
# ---------------------------------------------------------------------------

_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "is",
    "are", "we", "you", "your", "our", "with", "from", "at", "by",
    "do", "does", "can", "what", "how", "is", "it", "this", "that",
}


def _keywords(text: str) -> list:
    """Simple keywords for a chunk: unique useful words from its text."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    seen = []
    for word in words:
        if word not in _STOPWORDS and word not in seen:
            seen.append(word)
    return seen


def parse_business_info(path) -> list:
    """Read business_info.md and split it into topic chunks.

    Rules:
    - `## Heading` starts a new section.
    - `### Heading` starts a new chunk (one menu item / service / FAQ).
    - A `##` section with no `###` under it becomes one chunk itself.
    - Each chunk gets metadata: id, section, title, source, keywords.

    Raises:
        FileNotFoundError: if the info file is missing (handled in app.py
            as a friendly "file not found" message, never a traceback).
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Business info file not found: {config.INFO_FILE_NAME}. "
            "Please make sure business_info.md is in the same folder as app.py."
        )

    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    chunks = []
    section = "General"
    current = None  # the chunk we are currently building

    def flush():
        """Save the current chunk, if it has any real text."""
        nonlocal current
        if current is None:
            return
        text = " ".join(current["lines"]).strip()
        text = re.sub(r"\s+", " ", text)
        if len(text) > 10:
            current["text"] = text
            current["keywords"] = _keywords(
                f"{current['section']} {current['title']} {text}"
            )
            chunks.append(current)
        current = None

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            continue  # file title, not a chunk
        if line.startswith(">"):
            continue  # SAMPLE / DEMO warning block, not business info
        if line.startswith("## "):
            flush()
            section = line[3:].strip()
            # Start a section chunk; a ### under it will replace it.
            current = {
                "section": section,
                "title": section,
                "lines": [],
                "source": config.INFO_FILE_NAME,
            }
        elif line.startswith("### "):
            flush()
            title = line[4:].strip()
            current = {
                "section": section,
                "title": title,
                "lines": [],
                "source": config.INFO_FILE_NAME,
            }
        else:
            if current is None:
                current = {
                    "section": section,
                    "title": section,
                    "lines": [],
                    "source": config.INFO_FILE_NAME,
                }
            # Keep the line, without markdown bullets, for clean text.
            current["lines"].append(line.lstrip("-* ").strip())

    flush()

    # Give every chunk a stable id.
    for i, chunk in enumerate(chunks, start=1):
        chunk["id"] = f"chunk-{i:03d}"
    return chunks


# ---------------------------------------------------------------------------
# Vector search: embeddings, TF-IDF, or keyword fallback
# ---------------------------------------------------------------------------

def _cosine(a, b) -> float:
    """Cosine similarity between two plain lists of numbers."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStore:
    """Holds the chunks and their vectors, and searches them.

    Tries, in order:
    1. Gemini embeddings (text-embedding-004) — if an API key is set.
    2. TF-IDF vectors (scikit-learn) — works offline, no key needed.
    3. Keyword overlap — last resort if scikit-learn is missing.
    """

    def __init__(self, chunks: list, api_key: str = ""):
        self.chunks = chunks
        self.method = "keyword"
        self._vectors = None
        self._vectorizer = None
        self._tfidf_matrix = None

        if not chunks:
            return

        texts = [f"{c['title']}. {c['text']}" for c in chunks]

        # 1. Gemini embeddings
        if api_key and genai is not None:
            try:
                genai.configure(api_key=api_key)
                vectors = []
                for text in texts:
                    result = genai.embed_content(
                        model=config.EMBEDDING_MODEL, content=text
                    )
                    vectors.append(result["embedding"])
                self._vectors = vectors
                self.method = "gemini-embeddings"
                return
            except Exception:
                # Embedding failed (no network, bad key, ...).
                # Fall through to TF-IDF so the app still works.
                self._vectors = None

        # 2. TF-IDF
        if TfidfVectorizer is not None and cosine_similarity is not None:
            try:
                self._vectorizer = TfidfVectorizer(stop_words="english")
                self._tfidf_matrix = self._vectorizer.fit_transform(texts)
                self.method = "tfidf"
                return
            except Exception:
                self._vectorizer = None
                self._tfidf_matrix = None

        # 3. Keyword overlap (always available).
        self.method = "keyword"

    def _score_keyword(self, question: str, chunk: dict) -> float:
        """Score by shared keywords, 0.0 to 1.0."""
        question_words = set(_keywords(question))
        if not question_words:
            return 0.0
        chunk_words = set(chunk["keywords"])
        shared = question_words & chunk_words
        return len(shared) / len(question_words)

    def retrieve(self, question: str, top_k: int = None) -> list:
        """Find the most relevant chunks for a question.

        Steps:
        1. Score every chunk (cosine similarity on vectors).
        2. Take top_k * 2 candidates.
        3. Re-rank them by score (best first) and keep only top_k.
           This is the step that stops a mixed answer: if 2 chunks
           match, the higher-scoring one wins and is used first.
        4. Drop chunks below MIN_SCORE, so an unrelated question
           returns "not in the business info" instead of a wrong answer.

        Returns a list of {"chunk": chunk, "score": float, "method": str},
        best first. The list may be empty.
        """
        if top_k is None:
            top_k = config.TOP_K
        if not self.chunks or not question.strip():
            return []

        candidate_n = min(len(self.chunks), top_k * config.CANDIDATE_MULTIPLIER)
        scored = []

        if self.method == "gemini-embeddings" and genai is not None:
            try:
                genai.configure(api_key=os.getenv("GEMINI_API_KEY", ""))
                q_vector = genai.embed_content(
                    model=config.EMBEDDING_MODEL, content=question
                )["embedding"]
                for i, chunk in enumerate(self.chunks):
                    score = _cosine(q_vector, self._vectors[i])
                    scored.append((score, chunk))
            except Exception:
                # Embedding failed mid-search: fall back to keywords.
                scored = [
                    (self._score_keyword(question, c), c) for c in self.chunks
                ]
        elif self.method == "tfidf":
            try:
                q_vector = self._vectorizer.transform([question])
                scores = cosine_similarity(q_vector, self._tfidf_matrix)[0]
                scored = list(zip(scores, self.chunks))
            except Exception:
                scored = [
                    (self._score_keyword(question, c), c) for c in self.chunks
                ]
        else:
            scored = [
                (self._score_keyword(question, c), c) for c in self.chunks
            ]

        # Re-rank: best score first.
        scored.sort(key=lambda item: item[0], reverse=True)

        # Keep only the top candidates, then the final top_k,
        # and drop anything below the relevance threshold.
        results = []
        for score, chunk in scored[:candidate_n]:
            if float(score) < config.MIN_SCORE:
                continue
            results.append(
                {"chunk": chunk, "score": round(float(score), 3),
                 "method": self.method}
            )
            if len(results) >= top_k:
                break
        return results


# ---------------------------------------------------------------------------
# Answer generation: Gemini LLM, with model fallback on 404
# ---------------------------------------------------------------------------

def generate_answer(question: str, retrieved: list, api_key: str = ""):
    """Ask Gemini for a short answer from the retrieved chunks.

    Returns (answer, model_used, error):
    - answer: the answer text, or None if no AI answer could be made.
    - model_used: the model name that answered, or None.
    - error: one of "missing_key", "not_in_info", "model_not_found",
      "api_error", or None when everything worked.
    """
    if not retrieved:
        return None, None, "not_in_info"
    if not api_key or genai is None:
        return None, None, "missing_key"

    context = prompts.format_chunks_for_prompt(retrieved)
    prompt = prompts.build_user_prompt(question, context)

    # Try the primary model first. On a 404 / not-found error, try the
    # fallback model. On any other error, report "api_error".
    for model_name in (config.PRIMARY_MODEL, config.FALLBACK_MODEL):
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            if text:
                return text, model_name, None
        except Exception as error:
            message = str(error).lower()
            is_not_found = "404" in message or "not found" in message
            if is_not_found:
                # Try the next (fallback) model.
                continue
            return None, None, "api_error"

    # Both models returned a 404 / not-found error.
    return None, None, "model_not_found"


def answer_without_key(retrieved: list, header: str = None) -> str:
    """Friendly answer shown when no AI answer could be made.

    Shows the retrieved chunks as they are, so the user still gets
    the correct information instead of an empty screen.
    `header` is the single message shown on top — pass the right one
    for the error (missing key / busy / model not found). If none is
    given, the missing-key message is used. Never show two messages.
    """
    lines = [header or prompts.NO_API_KEY_MESSAGE, ""]
    for item in retrieved:
        chunk = item["chunk"]
        lines.append(f"**{chunk['title']}** ({chunk['section']})")
        lines.append(chunk["text"])
        lines.append("")
    return "\n".join(lines).strip()
