# Business FAQ Bot — Streamlit frontend (professional dashboard)
# Theme: Teal & Slate (Option 1), with a Light / Dark toggle.
# This file is the frontend only. RAG logic lives in rag.py,
# the prompt lives in prompts.py, and settings live in config.py.
#
# How to run:
#   pip install -r requirements.txt
#   copy .env.example to .env and add your free GEMINI_API_KEY
#   streamlit run app.py

import html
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
if not GEMINI_API_KEY:
    try:
        GEMINI_API_KEY = str(
            st.secrets.get("GEMINI_API_KEY", "")
        ).strip().strip('"').strip("'")
    except Exception:
        GEMINI_API_KEY = ""


# ---------------------------------------------------------------------------
# Theme: Light / Dark mode (Teal & Slate)
# ---------------------------------------------------------------------------

def apply_theme(dark_mode: bool) -> None:
    """Apply the Teal & Slate theme with custom CSS.

    Streamlit's built-in theme cannot be switched at runtime, so we
    use CSS for the background, text, buttons and cards. The toggle
    in the sidebar switches this on every run.
    """
    c = config.THEME["dark"] if dark_mode else config.THEME["light"]
    teal = config.THEME["primary_teal"]
    accent = config.THEME["accent_teal"]
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        * {{ font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif; }}
        .stApp {{ background-color: {c["background"]}; color: {c["text"]}; }}
        header[data-testid="stHeader"] {{ background: transparent; }}
        #MainMenu, footer {{ visibility: hidden; }}
        .block-container {{
            padding-top: 0.8rem; padding-bottom: 1rem;
            padding-left: 1.2rem; padding-right: 1.2rem;
            max-width: 1440px;
        }}
        section[data-testid="stSidebar"] {{
            background-color: {c["sidebar"]};
            border-right: 1px solid {c["border"]};
            min-width: 270px; max-width: 270px;
        }}
        section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
            padding: 1rem 0.9rem;
        }}
        section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {{
            font-size: 0.72rem !important; letter-spacing: 0.08em;
            text-transform: uppercase; color: {teal} !important;
            margin: 1.1rem 0 0.45rem 0 !important; padding: 0 !important;
        }}
        section[data-testid="stSidebar"] p {{
            font-size: 0.86rem; margin: 0.1rem 0; color: {c["text"]};
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            background-color: {c["card"]}; color: {c["text"]};
            border: 1px solid {c["border"]}; border-radius: 9px;
            font-weight: 500; font-size: 0.84rem; box-shadow: none;
            padding: 0.3rem 0.6rem; text-align: left; width: 100%;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background-color: {teal}; color: #fff; border-color: {teal};
        }}
        section[data-testid="stSidebar"] .stButton > button p {{
            text-align: left; margin: 0;
        }}
        .stButton > button {{
            background-color: {teal}; color: #fff; border: none;
            border-radius: 10px; font-weight: 600;
        }}
        .stButton > button:hover {{ background-color: {accent}; color: #fff; }}
        div[data-testid="stChatInput"] {{
            background-color: {c["background"]};
        }}
        /* ---- header bar, pills, cards, chat bubbles ---- */
        .faq-header {{
            background: linear-gradient(135deg, {teal} 0%, {accent} 100%);
            border-radius: 14px; padding: 18px 22px; color: #fff;
            box-shadow: 0 6px 20px rgba(13,148,136,.28); margin-bottom: 14px;
        }}
        .faq-header h1 {{ color: #fff !important; font-size: 1.7rem;
            margin: 0 0 4px 0 !important; padding: 0 !important; }}
        .faq-header p {{ color: rgba(255,255,255,.92) !important;
            margin: 0; font-size: 0.95rem; }}
        .pill {{
            display: inline-block; background: rgba(255,255,255,.18);
            color: #fff; border: 1px solid rgba(255,255,255,.35);
            border-radius: 999px; padding: 3px 11px; font-size: 0.78rem;
            font-weight: 600; margin: 8px 6px 0 0;
        }}
        .panel-card {{
            background-color: {c["card"]}; border: 1px solid {c["border"]};
            border-radius: 12px; padding: 14px 16px; margin-bottom: 12px;
            box-shadow: 0 2px 10px rgba(15,23,42,.06);
        }}
        .panel-card h3 {{
            font-size: 0.95rem; margin: 0 0 8px 0 !important;
            padding: 0 !important; color: {c["text"]} !important;
        }}
        .panel-card p, .panel-card li {{
            font-size: 0.86rem; color: {c["muted_text"]}; margin: 4px 0;
        }}
        .panel-card b {{ color: {c["text"]}; }}
        .stat-row {{ display: flex; gap: 8px; }}
        .stat-box {{
            flex: 1; background-color: {c["background"]};
            border: 1px solid {c["border"]}; border-radius: 10px;
            padding: 8px 6px; text-align: center;
        }}
        .stat-num {{ font-size: 1.15rem; font-weight: 800; color: {teal}; }}
        .stat-label {{ font-size: 0.68rem; color: {c["muted_text"]}; }}
        .bubble-user {{
            background-color: {teal}; color: #fff; border-radius: 14px 14px 4px 14px;
            padding: 10px 14px; max-width: 88%; margin: 6px 0 6px auto;
            font-size: 0.92rem; line-height: 1.5; width: fit-content;
            box-shadow: 0 2px 8px rgba(13,148,136,.25);
        }}
        .bubble-bot {{
            background-color: {c["card"]}; color: {c["text"]};
            border: 1px solid {c["border"]}; border-radius: 14px 14px 14px 4px;
            padding: 10px 14px; max-width: 94%; margin: 6px 0;
            font-size: 0.92rem; line-height: 1.55;
            box-shadow: 0 2px 8px rgba(15,23,42,.05);
        }}
        .bubble-label {{ font-size: 0.72rem; font-weight: 700;
            color: {teal}; margin: 8px 0 0 2px; }}
        .bubble-src {{ font-size: 0.72rem; color: {c["muted_text"]};
            margin: 2px 0 8px 2px; }}
        .step-num {{
            display: inline-block; width: 22px; height: 22px; line-height: 22px;
            text-align: center; border-radius: 50%; background: {teal};
            color: #fff; font-size: 0.75rem; font-weight: 700; margin-right: 6px;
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

    if error in ("missing_key", "model_not_found", "api_error"):
        # No warning message with the answer — just the clean answer
        # from the best chunk (rag.answer_without_key already returns
        # only the top chunk text, no "AI is busy" header).
        return rag.answer_without_key(retrieved), retrieved, ""
    if error == "not_in_info":
        return prompts.NOT_IN_INFO_MESSAGE, retrieved, ""
    if answer:
        note = f"Answered with: {model_used}" if model_used else ""
        return answer, retrieved, note
    # Fallback: clean answer, never a warning message.
    return rag.answer_without_key(retrieved), retrieved, ""


def render_message(role: str, content: str, note: str = "") -> None:
    """Render one chat message as a styled bubble (no st.chat_message)."""
    text = html.escape(content or "").replace("\n", "<br>")
    if role == "user":
        st.markdown(
            f'<div class="bubble-label" style="text-align:right">You</div>'
            f'<div class="bubble-user">{text}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="bubble-label">💬 Business FAQ Bot</div>'
            f'<div class="bubble-bot">{text}</div>'
            '<div class="bubble-src">Source: Business Info</div>',
            unsafe_allow_html=True,
        )
        if note:
            st.caption(note)


# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Business FAQ Bot",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "messages" not in st.session_state:
    # One welcome message so the dashboard is never an empty screen.
    st.session_state.messages = [{
        "role": "assistant",
        "content": ("Hello! 👋 Ask me anything about Food Corner Restaurant "
                    "— prices, menu, opening hours or delivery."),
        "note": "",
    }]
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

# --- Header bar (teal gradient, pills, not plain text) ---
st.markdown(
    f"""
    <div class="faq-header">
      <h1>💬 Business FAQ Bot</h1>
      <p>AI Assistant for your business — ask anything, get an instant answer.</p>
      <span class="pill">🟢 Online</span>
      <span class="pill">Search method: {store.method}</span>
      <span class="pill">{len(chunks)} topics in the business info</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Left sidebar: compact, fixed sections, NO long "Sources" list ---
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    dark = st.toggle("🌙 Dark mode", value=st.session_state.dark_mode)
    if dark != st.session_state.dark_mode:
        st.session_state.dark_mode = dark
        st.rerun()
    # Show only whether a key was found, never the key itself.
    st.write("Gemini key: **✅ Set**" if GEMINI_API_KEY
             else "Gemini key: **❌ Not set**")

    st.markdown("### 🍽️ Services")
    for service in ["General Support", "Product Information",
                    "Account Help", "Technical Support",
                    "Booking & Scheduling"]:
        st.write(f"• {service}")

    st.markdown("### 💡 Example Questions")
    short_labels = [
        ("🍗 Biryani price?", "What is the price of Chicken Biryani?"),
        ("📋 Full menu", "What is on the menu?"),
        ("🛵 Home delivery?", "Do you offer home delivery?"),
        ("🕛 Opening hours", "What are your opening hours?"),
        ("🍔 Zinger Burger?", "Do you have a Zinger Burger?"),
        ("🛒 How to order?", "How can I place an order?"),
    ]
    for i, (label, full_q) in enumerate(short_labels):
        if st.button(label, key=f"example_{i}", use_container_width=True):
            st.session_state.pending_question = full_q

    st.markdown("### ⚡ How it works")
    st.write("**1.** Ask a question")
    st.write("**2.** AI finds the answer")
    st.write("**3.** Get an instant reply")

# --- Main area: chat (left) + dashboard panel (right) ---
col_chat, col_panel = st.columns([2.2, 1])

with col_chat:
    st.markdown("### 💬 Chat")
    for message in st.session_state.messages:
        render_message(message["role"], message["content"],
                       message.get("note", ""))

with col_panel:
    st.markdown("### 📊 Dashboard")
    st.markdown(
        """
        <div class="panel-card">
          <h3>⚡ How it works</h3>
          <p><span class="step-num">1</span> <b>Ask</b> — type your question in the chat.</p>
          <p><span class="step-num">2</span> <b>AI finds the answer</b> — the bot searches the business info and re-ranks the best chunks.</p>
          <p><span class="step-num">3</span> <b>Get an instant reply</b> — a short, to-the-point answer.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="panel-card">
          <h3>🏪 Business Info <span style="font-size:0.7rem;color:#0D9488">(SAMPLE)</span></h3>
          <p><b>Food Corner Restaurant</b> — family restaurant (sample data)</p>
          <p>🕛 <b>Timings:</b> Every day, 12 PM – 12 AM (sample)</p>
          <p>📍 <b>Areas:</b> Nearby areas, Main Bazaar (sample)</p>
          <p>🍽️ <b>Service:</b> Dine-in • Takeaway • Home delivery</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="panel-card">
          <h3>📈 Stats</h3>
          <div class="stat-row">
            <div class="stat-box"><div class="stat-num">{len(chunks)}</div>
              <div class="stat-label">TOPICS</div></div>
            <div class="stat-box"><div class="stat-num">{len(st.session_state.last_sources)}</div>
              <div class="stat-label">SOURCES USED</div></div>
            <div class="stat-box"><div class="stat-num">{len(st.session_state.messages)}</div>
              <div class="stat-label">MESSAGES</div></div>
          </div>
          <p style="margin-top:8px">Search method: <b>{store.method}</b></p>
          <p>Gemini key: <b>{"✅ Set" if GEMINI_API_KEY else "❌ Not set"}</b></p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="panel-card">
          <h3>💡 Quick tips</h3>
          <p>• Be specific — ask about one dish or service at a time.</p>
          <p>• Try an example question from the left sidebar.</p>
          <p>• Answers come only from the business info — nothing is invented.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    # Sources detail: collapsed, title + score only, never full text.
    with st.expander("Sources (for developers)"):
        if not st.session_state.last_sources:
            st.write("No sources used yet. Ask a question first.")
        for item in st.session_state.last_sources[:3]:
            chunk = item["chunk"]
            st.write(f"**{chunk['title']}** — score `{item['score']}`")

# --- New question: from a sidebar button or the chat input ---
question = st.session_state.pending_question or st.chat_input(
    "Ask a question..."
)
st.session_state.pending_question = ""

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    answer, retrieved, note = answer_question(question, store)
    st.session_state.last_sources = retrieved
    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "note": note}
    )
    st.rerun()
