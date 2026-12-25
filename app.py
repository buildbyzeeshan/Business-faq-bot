# Business FAQ Bot — Streamlit frontend
# Theme: Teal & Slate (Option 1), with a Light / Dark toggle.
# This file is the frontend only. RAG logic lives in rag.py,
# the prompt lives in prompts.py, and settings live in config.py.
#
# How to run:
#   pip install -r requirements.txt
#   copy .env.example to .env and add your free GEMINI_API_KEY
#   streamlit run app.py

import os

import streamlit as st

import config
import prompts
import rag

# Load the API key from a .env file, if python-dotenv is installed.
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip().strip('"').strip("'")

# On Streamlit Cloud there is no .env file. A key put in
# Advanced settings > Secrets is NOT read by os.getenv() alone —
# it is only available through st.secrets. So fall back to that.
# This is why the live app said "AI service is busy" even though
# the key was already in Advanced settings.
if not GEMINI_API_KEY:
    try:
        GEMINI_API_KEY = str(st.secrets.get("GEMINI_API_KEY", "")).strip().strip('"').strip("'")
    except Exception:
        GEMINI_API_KEY = ""


# ---------------------------------------------------------------------------
# Theme: Light / Dark mode (Teal & Slate)
# ---------------------------------------------------------------------------

def apply_theme(dark_mode: bool) -> None:
    """Apply the Teal & Slate theme with custom CSS.

    Streamlit's built-in theme cannot be switched at runtime, so we
    use CSS for the background, text and buttons. The toggle in the
    sidebar switches this on every run.
    """
    colours = config.THEME["dark"] if dark_mode else config.THEME["light"]
    teal = config.THEME["primary_teal"]
    accent = config.THEME["accent_teal"]
    st.markdown(
        f"""
        <style>
        .stApp {{ background-color: {colours["background"]}; color: {colours["text"]}; }}
        section[data-testid="stSidebar"] {{ background-color: {colours["sidebar"]}; }}
        .stButton > button {{
            background-color: {teal}; color: white;
            border: none; border-radius: 10px; font-weight: 600;
        }}
        .stButton > button:hover {{ background-color: {accent}; color: white; }}
        div[data-testid="stChatMessage"] {{
            background-color: {colours["card"]};
            border: 1px solid {colours["border"]}; border-radius: 12px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Load the RAG system once, and handle a missing file like a 404
# ---------------------------------------------------------------------------

@st.cache_resource
def load_rag_system():
    """Load chunks and build the vector store once.

    Raises FileNotFoundError if business_info.md is missing.
    That error is caught below and shown as a friendly message.
    """
    chunks = rag.parse_business_info(config.INFO_FILE)
    store = rag.VectorStore(chunks, api_key=GEMINI_API_KEY)
    return chunks, store


def show_sources(retrieved: list) -> None:
    """Show the chunks used for the last answer, with metadata + score."""
    if not retrieved:
        st.write("No sources were used for the last answer.")
        return
    for item in retrieved:
        chunk = item["chunk"]
        st.write(f"**{chunk['title']}** — {chunk['section']}")
        st.write(f"ID: `{chunk['id']}` | Score: `{item['score']}` "
                 f"| Method: `{item['method']}`")
        st.write(chunk["text"][:400])
        st.write("---")


def answer_question(question: str, store) -> tuple:
    """Run one question through RAG + Gemini.

    Returns (answer_text, retrieved_chunks, note).
    Never raises: every error becomes a friendly message.
    """
    question = (question or "").strip()
    if not question:
        return "Please type a question first.", [], ""

    try:
        retrieved = store.retrieve(question)
    except Exception as error:  # RAG search failed
        print(f"RAG search error: {error}")
        return ("Sorry, I could not search the business info right now. "
                "Please try again."), [], ""

    if not retrieved:
        return prompts.NOT_IN_INFO_MESSAGE, [], ""

    try:
        answer, model_used, error = rag.generate_answer(
            question, retrieved, api_key=GEMINI_API_KEY
        )
    except Exception as error:  # Gemini call failed unexpectedly
        print(f"Gemini error: {error}")
        answer, model_used, error = None, None, "api_error"

    if error == "missing_key":
        # No warning message with the answer — just the clean answer.
        return rag.answer_without_key(retrieved), retrieved, ""
    if error == "not_in_info":
        return prompts.NOT_IN_INFO_MESSAGE, retrieved, ""
    if error == "model_not_found":
        return rag.answer_without_key(
            retrieved, header=prompts.MODEL_NOT_FOUND_MESSAGE
        ), retrieved, ""
    if error == "api_error":
        # No "AI service is busy" message with the answer — just the
        # clean, to-the-point answer from the best chunk.
        return rag.answer_without_key(
            retrieved, header=prompts.API_ERROR_MESSAGE
        ), retrieved, ""
    if answer:
        note = f"Answered with: {model_used}" if model_used else ""
        return answer, retrieved, note
    return prompts.API_ERROR_MESSAGE, retrieved, ""


# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Business FAQ Bot",
    page_icon="💬",
    layout="wide",
)

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_sources" not in st.session_state:
    st.session_state.last_sources = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = ""

apply_theme(st.session_state.dark_mode)

# --- Load RAG, with a friendly 404-style message if the file is missing ---
try:
    chunks, store = load_rag_system()
except FileNotFoundError as error:
    st.error(
        "Business info file not found (404).\n\n"
        f"{error}\n\n"
        "Please check that `business_info.md` is in the same folder as "
        "`app.py`, then refresh this page."
    )
    st.stop()
except Exception as error:  # any other startup error
    print(f"Startup error: {error}")
    st.error(
        "Sorry, the bot could not start right now. "
        "Please refresh the page and try again."
    )
    st.stop()

# --- Header ---
st.title("💬 Business FAQ Bot")
st.write("AI Assistant for your business — ask anything, get an instant answer.")
st.write(f"🟢 Online  •  Search method: **{store.method}**  •  "
         f"{len(chunks)} topics in the business info")

# --- Sidebar: theme toggle, services, example questions, sources ---
with st.sidebar:
    st.header("Settings")
    # Show only whether a key was found, never the key itself.
    # This tells Zeeshan at a glance if Secrets / .env worked.
    st.write("Gemini key: **✅ Set**" if GEMINI_API_KEY else "Gemini key: **❌ Not set**")
    dark = st.toggle("🌙 Dark mode", value=st.session_state.dark_mode)
    if dark != st.session_state.dark_mode:
        st.session_state.dark_mode = dark
        st.rerun()

    st.header("Services")
    for service in ["General Support", "Product Information",
                    "Account Help", "Technical Support",
                    "Booking & Scheduling"]:
        st.write(f"• {service}")

    st.header("Example Questions")
    for i, example in enumerate(config.EXAMPLE_QUESTIONS):
        if st.button(example, key=f"example_{i}"):
            st.session_state.pending_question = example

    st.header("How it works")
    st.write("1. **Ask** — type your question in the chat.")
    st.write("2. **AI finds the answer** — the bot searches the "
             "business info with embeddings and re-ranks the best chunks.")
    st.write("3. **Get an instant reply** — a short, to-the-point answer.")

    st.header("Sources used")
    st.write("Chunks, metadata and scores for the last answer:")
    show_sources(st.session_state.last_sources)

# --- Chat history ---
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
        if message.get("note"):
            st.caption(message["note"])

# --- New question: from a sidebar button or the chat input ---
question = st.session_state.pending_question or st.chat_input(
    "Ask a question..."
)
st.session_state.pending_question = ""

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    answer, retrieved, note = answer_question(question, store)
    st.session_state.last_sources = retrieved

    with st.chat_message("assistant"):
        st.write(answer)
        st.caption("Source: Business Info")
        if note:
            st.caption(note)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "note": note}
    )
    st.rerun()
