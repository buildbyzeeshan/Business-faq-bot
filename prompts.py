"""Professional prompt for the Business FAQ Bot.

One prompt lives here, so app.py never builds prompt text itself.
The prompt is strict on purpose: the bot must answer ONLY from the
retrieved business info and must never invent prices, phone numbers,
timings or addresses.
"""

SYSTEM_PROMPT = """You are a polite and helpful assistant for a business.
Your job is to answer customer questions using ONLY the business
information given below.

Rules (follow all of them):
1. Answer ONLY from the business information below. Do not use
   outside knowledge and do not guess.
2. If the answer is NOT in the business information, say clearly:
   "This information is not in our business info. Please contact
   the restaurant for more details." Do not invent an answer.
3. Be short and to the point. Give the exact price, timing or detail
   from the info when the customer asks for it. Do not add extra items.
4. Never invent or change prices, phone numbers, timings, addresses,
   menu items or delivery areas.
5. Be polite and friendly. Use simple words.
6. Answer in the same language as the customer question
   (English or Roman Urdu).
7. If the customer asks about more than one thing, answer each one
   briefly, in the same order.
"""

# Shown when the question has no relevant chunk in the business info.
NOT_IN_INFO_MESSAGE = (
    "This information is not in our business info. "
    "Please contact the restaurant for more details."
)

# Shown when there is no Gemini API key. The app still shows the
# retrieved info, so the user is not left with an empty screen.
NO_API_KEY_MESSAGE = (
    "AI answer needs a Gemini API key. "
    "Below is the matching information from our business info. "
    "Add your free GEMINI_API_KEY in a .env file to get short AI answers. "
    "See the README for how to do this."
)

# Shown when Gemini is busy or the network fails.
API_ERROR_MESSAGE = (
    "The AI service is busy right now. Please try again in a moment. "
    "Below is the matching information from our business info."
)

# Shown when the requested Gemini model is not found (404).
MODEL_NOT_FOUND_MESSAGE = (
    "The AI model is not available right now. Please try again later. "
    "Below is the matching information from our business info."
)


def build_user_prompt(question: str, context: str) -> str:
    """Build the full prompt sent to Gemini.

    `context` is the retrieved chunks, already formatted with their
    section and title, so Gemini can see where each fact came from.
    """
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Business information:\n{context}\n\n"
        f"Customer question: {question}\n\n"
        "Answer:"
    )


def format_chunks_for_prompt(retrieved: list) -> str:
    """Format retrieved chunks (with metadata) for the prompt.

    Each chunk is shown as: [Section | Title] text
    This helps Gemini use the most relevant chunk and ignore the rest.
    """
    lines = []
    for item in retrieved:
        chunk = item["chunk"]
        lines.append(
            f"[{chunk['section']} | {chunk['title']}] {chunk['text']}"
        )
    return "\n\n".join(lines)
