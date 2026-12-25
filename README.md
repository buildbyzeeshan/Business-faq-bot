# Business FAQ Bot 🤖

An AI chatbot that answers customer questions using **only** your business
information. Built with Python, RAG, Gemini API and Streamlit.

> **SAMPLE DATA ONLY:** the included business is a fictional sample
> restaurant, **Food Corner Restaurant**. All menu items, prices, timings,
> phone numbers and addresses in `business_info.md` are made-up sample
> data. Replace that one file with your own business info to use the bot
> for a real business.

## How it works (RAG)

```
Question
  -> Embeddings (Gemini text-embedding-004, or TF-IDF offline)
  -> Vector Search (cosine similarity, top candidates)
  -> Re-rank (keep only the most relevant chunks)
  -> Gemini LLM (gemini-2.0-flash, fallback gemini-1.5-flash)
  -> Short, to-the-point answer
```

Chunking is **not page-by-page**. `business_info.md` is split by topic —
one chunk per menu item / service / FAQ. Every chunk has metadata
(id, section, title, source file, keywords) and a similarity score,
shown in the sidebar as the source of the answer.

## Features

- Teal & Slate theme with a **Light / Dark toggle**
- RAG with embeddings + re-ranking, so the answer is correct and to
  the point, not a mix of everything
- Works without an API key (TF-IDF search + retrieved info shown)
- Friendly error handling — no crashes for a missing file (404),
  missing API key, model not found (404), or a busy AI service
- Chat history, example questions, and sources with scores

## How to run

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac / Linux:
source .venv/bin/activate

# 2. Install the libraries
pip install -r requirements.txt

# 3. Add your free Gemini API key
#    Copy .env.example to .env, then put your key in it.
#    Get a free key from: https://aistudio.google.com/app/apikey

# 4. Run the app
streamlit run app.py
```

Without a key the app still runs — it searches with TF-IDF and shows
the matching business info, with a note that an AI answer needs a key.

## Use it for your own business

Replace only `business_info.md` with your own info, keeping the same
style: `## Section` headings and `### Item` headings, one item per
heading. The bot will answer from your file — no code change needed.

## Project files

| File | What it does |
|---|---|
| `app.py` | Streamlit frontend only: theme, chat, sidebar |
| `config.py` | All settings: models, RAG settings, theme colours |
| `rag.py` | RAG system: topic chunking, metadata, embeddings, vector search, re-ranking, Gemini answer |
| `prompts.py` | The professional system prompt (answer only from the info) |
| `business_info.md` | Sample restaurant info (SAMPLE / DEMO) |
| `requirements.txt` | Libraries to install |
| `.env.example` | Example for your Gemini API key |
| `.gitignore` | Keeps `.env` and cache files out of GitHub |

## Skills shown

Python, RAG, Embeddings, Vector Search, Gemini API, LLM, Prompt
Engineering, Streamlit
