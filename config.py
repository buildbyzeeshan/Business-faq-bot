"""Settings for the Business FAQ Bot.

All settings live in this one file, so nothing is hard-coded
in app.py or rag.py. Change a value here and the whole app uses it.
"""

from pathlib import Path

# --- File locations (relative to this folder, so GitHub upload works) ---
BASE_DIR = Path(__file__).resolve().parent
INFO_FILE = BASE_DIR / "business_info.md"
INFO_FILE_NAME = "business_info.md"  # shown in error messages

# --- Gemini models (free models) ---
# Primary model. If Gemini returns a 404 / model-not-found error for
# this model, rag.py automatically tries the fallback model.
PRIMARY_MODEL = "gemini-2.0-flash"
FALLBACK_MODEL = "gemini-1.5-flash"

# Embedding model used for RAG vector search (free).
EMBEDDING_MODEL = "models/text-embedding-004"

# --- RAG settings ---
# How many chunks to use in the final answer.
TOP_K = 3
# How many candidates to fetch first, before re-ranking.
# Example: TOP_K=3 fetches 6 candidates, re-ranks them, keeps the best 3.
CANDIDATE_MULTIPLIER = 2
# Lowest similarity score that still counts as "relevant".
# Below this, the bot says the answer is not in the business info.
MIN_SCORE = 0.08

# --- Example questions (shown in the sidebar) ---
EXAMPLE_QUESTIONS = [
    "What is the price of Chicken Biryani?",
    "What is on the menu?",
    "Do you offer home delivery?",
    "What are your opening hours?",
    "Do you have a Zinger Burger?",
    "How can I place an order?",
]

# --- Theme: Teal & Slate (Option 1, chosen by Zeeshan) ---
THEME = {
    "primary_teal": "#0D9488",
    "accent_teal": "#14B8A6",
    "light": {
        "background": "#F8FAFC",
        "card": "#FFFFFF",
        "text": "#0F172A",
        "muted_text": "#64748B",
        "sidebar": "#FFFFFF",
        "border": "#E2E8F0",
    },
    "dark": {
        "background": "#0F172A",
        "card": "#1E293B",
        "text": "#F1F5F9",
        "muted_text": "#94A3B8",
        "sidebar": "#1E293B",
        "border": "#334155",
    },
}
