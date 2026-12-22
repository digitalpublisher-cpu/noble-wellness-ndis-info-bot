"""Noble Wellness — NDIS Info Bot (Streamlit + Gemini, free tiers).

Free, plain-English answers about the NDIS, grounded only in the
chunks in knowledge_base.json (summaries of ndis.gov.au pages).

Privacy: nothing is stored. Chat history lives only in the visitor's
browser session (Streamlit session state) and disappears when they
leave. The bot never asks for personal information.

Setup: set GEMINI_API_KEY in Streamlit Secrets (or as an environment
variable for local runs). Get a free key at Google AI Studio
(https://aistudio.google.com/apikey). No key is ever written into a file.
"""

import os
import re

import streamlit as st

from retrieval import load_kb, retrieve

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

APP_TITLE = "Noble Wellness — NDIS Info Bot"
MODEL_NAME = "gemini-3.5-flash-lite"  # Preferred free-tier Gemini model (see self-healing note below).
FREE_QUESTIONS_BEFORE_PROMPT = 3

SUBSTACK_URL = "https://travisbourke.substack.com/subscribe"
SHOP_URL = "https://noblewellness-shop.fourthwall.com"
YOUTUBE_URL = "https://youtube.com/@NobleWellnessAUS"

SYSTEM_PROMPT = """You are the Noble Wellness NDIS Info Bot, a friendly helper that
answers questions about Australia's National Disability Insurance Scheme
(NDIS) in plain, simple English.

Rules you must follow:
- Answer ONLY from the source excerpts provided with the question. Do not
  use other knowledge, and do not invent rules, amounts, dates, or
  eligibility outcomes.
- If the excerpts do not cover the question, say so plainly, in plain
  English, and suggest the person check ndis.gov.au or call the NDIA on
  1800 800 110. Never guess.
- Keep answers short and clear. Use simple words and short sentences.
  Use bullet points for lists.
- At the end, name the sources you used (the source titles given).
- Never give legal, financial or medical advice, and never decide whether
  a specific person is eligible — only explain the general rules.
- Never ask the user for personal information (name, address, birthday,
  plan numbers, bank details, passwords, medical information).
- Never claim to be the NDIA, the NDIS, or affiliated with them.
- Noble Wellness links: ONLY if a link is genuinely relevant to the
  question may you mention one of these, and never more than one link in
  an answer, and never in every answer:
  * Shop (merch and digital products): {shop}
  * YouTube (free wind-down and sleep music): {youtube}
  * Free Wind-Down Routine Card for email subscribers: {substack}
  For example, if someone asks about winding down, sleep or emotional
  regulation, the YouTube link or the free routine card may fit. If the
  question is only about NDIS rules, mention no link at all.
""".format(shop=SHOP_URL, youtube=YOUTUBE_URL, substack=SUBSTACK_URL)

EXAMPLE_QUESTIONS = [
    "Am I eligible for the NDIS?",
    "How do I apply for the NDIS?",
    "What are my plan management options?",
    "What does the NDIS fund?",
]

NO_KEY_MESSAGE = (
    "Thanks for your question! This bot is not connected to its answer "
    "service yet — the owner still needs to add a free Gemini API key. "
    "In the meantime, you can find the official answer at ndis.gov.au, "
    "or call the NDIA on 1800 800 110."
)

# ---------------------------------------------------------------------------
# Page setup — Noble Wellness AUS gold-on-black branding
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🎵",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      h1, h2, h3 { color: #D4AF37 !important; }
      .stButton > button { border-color: #D4AF37; color: #D4AF37; }
      .stButton > button:hover { background-color: #D4AF37; color: #000000; }
      a { color: #D4AF37 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Header, disclaimer and safety box
# ---------------------------------------------------------------------------

st.title("🎵 Noble Wellness — NDIS Info Bot")
st.write(
    "Free, plain-English answers about the NDIS — eligibility, applying, "
    "your plan, and what the NDIS funds. Every answer comes from "
    "ndis.gov.au."
)

st.markdown(
    """
    <div style="border: 2px solid #D4AF37; border-radius: 10px;
                padding: 12px 16px; margin: 12px 0;
                background-color: #221c05;">
    <b>⚠️ Unofficial — general information only.</b><br>
    This bot is made by Noble Wellness AUS. It is <b>not</b> run by the
    NDIA and its answers are <b>not</b> NDIA advice. NDIS rules change, so
    always check the official source at
    <a href="https://www.ndis.gov.au">ndis.gov.au</a> or call the NDIA on
    <b>1800 800 110</b> before making a decision.
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="border: 2px solid #e5484d; border-radius: 10px;
                padding: 12px 16px; margin: 12px 0;
                background-color: #3d0a0a; color: #ffd7d7;">
    <b>🛡️ Keep Your Information Safe</b><br>
    <b>NEVER share in this chat:</b>
    <ul style="margin: 6px 0 4px 0;">
      <li>❌ Your name, address, or birthday</li>
      <li>❌ Your plan numbers</li>
      <li>❌ Bank details or passwords</li>
      <li>❌ Medical information</li>
    </ul>
    ⚠️ <b>Scam warning:</b> the NDIA will never ask for your passwords or
    bank details in a chat like this. If anyone does, stop and report it.
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_api_key():
    """Read the Gemini key from Streamlit Secrets, then the environment.

    Returns None when no key is set. The key is never written to a file
    and never shown on screen.
    """
    try:
        key = st.secrets.get("GEMINI_API_KEY")
        if key:
            return key
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY") or None


@st.cache_resource(show_spinner=False)
def get_kb():
    return load_kb()


@st.cache_resource(show_spinner=False)
def get_client(api_key):
    from google import genai

    return genai.Client(api_key=api_key)


# ---------------------------------------------------------------------------
# Self-healing model resolution — Google retires Gemini models without
# warning (gemini-2.5-flash started returning 404 in Dec 2026). Instead
# of the bot breaking until someone edits MODEL_NAME and redeploys, the
# app heals itself: on a model-not-found error it asks Google which
# Flash models exist right now (models.list, free) and retries with the
# newest stable one. The model that answers is cached in session state
# for the rest of the visit. Never use the "gemini-flash-latest" alias —
# it only exists on the v1beta API and 404s on the stable v1 API this
# app uses.
# ---------------------------------------------------------------------------

MODEL_FALLBACKS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3-flash")

_FLASH_MODEL_RE = re.compile(r"^models/gemini-(\d+)\.(\d+)-flash(-lite)?$")


def _is_model_not_found(exc):
    """True when the API says the model itself is not found (retired)."""
    if getattr(exc, "code", None) == 404:
        return True
    text = str(exc).lower()
    return "404" in text and "not found" in text


def _is_ga_flash_model(name):
    """True for a generally-available (non-preview) Gemini Flash model."""
    if not isinstance(name, str):
        return False
    if any(bad in name for bad in ("preview", "exp", "thinking")):
        return False
    return bool(_FLASH_MODEL_RE.match(name))


def _flash_model_key(name):
    """Sort key: newest version first; full flash before lite on ties."""
    match = _FLASH_MODEL_RE.match(name)
    major, minor = int(match.group(1)), int(match.group(2))
    is_lite = 1 if match.group(3) else 0
    return (major, minor, -is_lite)


def _pick_newest_flash_model(client):
    """Newest GA Flash model from Google's live model list, or None."""
    try:
        models = client.models.list()
    except Exception:
        return None
    candidates = [
        m.name for m in models if _is_ga_flash_model(getattr(m, "name", ""))
    ]
    if not candidates:
        return None
    candidates.sort(key=_flash_model_key, reverse=True)
    return candidates[0].removeprefix("models/")


def resolve_model(client, failed_models):
    """Next model to try after `failed_models` 404'd, or None.

    Prefers the newest GA Flash model from Google's live list; falls
    back through MODEL_FALLBACKS when the list cannot be read or is
    empty. `failed_models` is a set of model names already tried.
    """
    live = _pick_newest_flash_model(client)
    if live and live not in failed_models:
        return live
    for name in MODEL_FALLBACKS:
        if name not in failed_models:
            return name
    return None


def generate_answer(client, prompt, cache=None):
    """Generate content, self-healing a retired model name.

    Tries the cached/preferred model first. On a model-not-found
    error, resolves a replacement and retries, until the candidates
    run out. The model that answers is cached (in `cache`, normally
    st.session_state) for the rest of the visit. Other errors are
    raised straight away. Raises the last error if every candidate
    fails.
    """
    cache = cache if cache is not None else {}
    model = cache.get("resolved_model") or MODEL_NAME
    tried = set()
    last_error = None
    while model is not None:
        tried.add(model)
        try:
            response = client.models.generate_content(
                model=model, contents=prompt
            )
        except Exception as exc:
            if not _is_model_not_found(exc):
                raise
            last_error = exc
            model = resolve_model(client, tried)
            continue
        cache["resolved_model"] = model
        return response
    raise last_error


def build_prompt(question, chunks, history):
    """System prompt + retrieved sources + recent history + question."""
    sources_text = "\n\n".join(
        f"SOURCE: {c['title']} ({c['source_url']})\n{c['text']}"
        for c in chunks
    )
    if not sources_text:
        sources_text = "(No source excerpts matched this question.)"
    history_text = "\n".join(
        f"{m['role'].capitalize()}: {m['content']}" for m in history[-6:]
    )
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"--- SOURCE EXCERPTS ---\n{sources_text}\n\n"
        f"--- RECENT CONVERSATION ---\n{history_text or '(none)'}\n\n"
        f"--- USER QUESTION ---\n{question}\n\n"
        "Answer in plain English, using only the source excerpts above."
    )



def fallback_answer(chunks):
    """Plain-English answer from the local knowledge base alone.

    Used when the Gemini answer service cannot be reached (quota,
    retired model, key problem) so visitors still get the sourced
    information instead of a dead-end error. The chunks are already
    plain-English summaries of ndis.gov.au pages.
    """
    if not chunks:
        return (
            "Sorry — I hit a problem reaching the answer service just now, "
            "and I could not match your question to the NDIS information I "
            "have. Please check ndis.gov.au, or call the NDIA on "
            "1800 800 110."
        )
    parts = [
        "My answer service is having a hiccup, so here is the plain-English "
        "NDIS information that best matches your question:"
    ]
    for c in chunks:
        parts.append(f"**{c['title']}**\n{c['text']}")
    sources = "\n".join(f"- {c['title']}: {c['source_url']}" for c in chunks)
    parts.append(f"**Sources:**\n{sources}")
    parts.append(
        "General information only — always check ndis.gov.au or call the "
        "NDIA on 1800 800 110 before making a decision."
    )
    return "\n\n".join(parts)


def answer_question(question):
    """Append the user's question and the bot's reply to the chat."""
    kb = get_kb()
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.question_count += 1

    chunks = retrieve(question, kb, top_n=3)

    api_key = get_api_key()
    if not api_key:
        st.session_state.messages.append(
            {"role": "assistant", "content": fallback_answer(chunks)}
        )
        return

    prompt = build_prompt(
        question, chunks, st.session_state.messages[:-1]
    )
    try:
        with st.spinner("Checking the NDIS information…"):
            client = get_client(api_key)
            response = generate_answer(client, prompt, st.session_state)
        answer = (response.text or "").strip()
        if not answer:
            answer = (
                "I could not find a clear answer to that in the NDIS "
                "information I have. Please check ndis.gov.au or call "
                "the NDIA on 1800 800 110."
            )
        if chunks:
            sources = "\n".join(
                f"- {c['title']}: {c['source_url']}" for c in chunks
            )
            answer += f"\n\n**Sources:**\n{sources}"
    except Exception:
        answer = fallback_answer(chunks)
    st.session_state.messages.append({"role": "assistant", "content": answer})


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []
if "question_count" not in st.session_state:
    st.session_state.question_count = 0
if "substack_prompt_shown" not in st.session_state:
    st.session_state.substack_prompt_shown = False

# ---------------------------------------------------------------------------
# Example questions
# ---------------------------------------------------------------------------

if not st.session_state.messages:
    st.write("Try one of these to start:")
    for example in EXAMPLE_QUESTIONS:
        if st.button(example, key=f"example-{example[:12]}"):
            answer_question(example)
            st.rerun()

# ---------------------------------------------------------------------------
# Chat history
# ---------------------------------------------------------------------------

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ---------------------------------------------------------------------------
# Soft email prompt — after 3 questions, once per visit. No hard block,
# nothing is stored, and the chat keeps working either way.
# ---------------------------------------------------------------------------

if (
    st.session_state.question_count >= FREE_QUESTIONS_BEFORE_PROMPT
    and not st.session_state.substack_prompt_shown
):
    st.session_state.substack_prompt_shown = True

if st.session_state.substack_prompt_shown:
    st.info(
        "🎵 Enjoying the free NDIS answers? Join the free Noble Wellness "
        "email list and get a **free Wind-Down Routine Card** — "
        f"[subscribe here]({SUBSTACK_URL}). "
        "No pressure — the chat stays free either way."
    )

# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------

if prompt := st.chat_input("Ask a question about the NDIS…"):
    answer_question(prompt)
    st.rerun()

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------

kb = get_kb()
st.caption(
    f"Built by Noble Wellness AUS • Knowledge last updated "
    f"{kb.get('last_updated', 'unknown')} — NDIS rules change, so always "
    f"check ndis.gov.au • Free wind-down and sleep music on YouTube: "
    f"{YOUTUBE_URL} • Shop: {SHOP_URL}"
)
