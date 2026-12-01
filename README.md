# Noble Wellness — NDIS Info Bot (Streamlit + Gemini)

A free replacement for the Base44 NDIS chatbot. It answers NDIS questions
in plain English — eligibility, applying, plan management, and what the
NDIS funds — using only short summaries of official ndis.gov.au pages.
It is branded **Noble Wellness AUS** (gold on black) and it costs **$0**
to run within the free tiers.

This is an **unofficial** bot. It is not run by the NDIA and its answers
are not NDIA advice. The app says so on screen, and it tells visitors
never to share personal details in the chat.

## How it works

- `knowledge_base.json` — 15 plain-English chunks summarising 4 official
  NDIS pages (eligibility, how to apply, plan management options, using
  your funding, supports funded by the NDIS). Last updated 2026-12-02.
- `retrieval.py` — simple keyword-overlap retrieval. No embeddings, no
  extra paid services. It picks the 3 chunks that best match the question.
- `app.py` — the Streamlit chat app. It sends the question plus the
  matching chunks to Gemini with strict instructions: answer only from
  those sources, cite them, say when unsure, never invent rules, never
  ask for personal information.
- After 3 questions it shows a **soft** prompt to join the free Noble
  Wellness email list (free Wind-Down Routine Card). It is not a hard
  block, nothing is stored, and the chat keeps working either way.
- Privacy: nothing is stored anywhere. Chat history lives only in the
  visitor's browser session and disappears when they leave.

## Run it locally

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
GEMINI_API_KEY=your_key_here ./venv/bin/streamlit run app.py
```

Without a key the app still loads and shows the branding, disclaimer and
safety box — it just tells visitors the answer service is not connected
yet instead of answering.

## Deploy it free (Streamlit Community Cloud)

You need two free things: a **GitHub account** and a **Gemini API key**.

### 1. Get a free Gemini API key

1. Go to Google AI Studio: https://aistudio.google.com/apikey
2. Sign in with a Google account and click **Create API key**.
3. Copy the key. Keep it private — never paste it into a file, a chat
   message, or the repo.

### 2. Push this folder to a public GitHub repo

```bash
cd ndis-info-bot-streamlit
git init
git add app.py retrieval.py knowledge_base.json requirements.txt README.md .gitignore .streamlit/config.toml
git commit -m "Noble Wellness NDIS Info Bot"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ndis-info-bot.git
git push -u origin main
```

Do **not** add the `venv/` folder or any secrets file — `.gitignore`
already excludes them.

### 3. Deploy on Streamlit Community Cloud

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** and pick the repo, branch `main`, main file
   `app.py`. Click **Deploy**.
3. While it deploys, open the app's **Settings → Secrets** and add:

```toml
GEMINI_API_KEY = "paste-your-key-here"
```

4. Save and reboot the app. The bot is live at your Streamlit URL
   (something like `https://ndis-info-bot.streamlit.app`).

That URL is what you share on LinkedIn, your links page, TikTok and
YouTube descriptions.

## Costs — $0

- Streamlit Community Cloud: free for public apps.
- Gemini API: free tier (rate limits apply — enough for a small bot).
  If the free tier ever runs out, the app shows a friendly error and
  keeps its branding and disclaimer on screen.

## Keeping the answers current

NDIS rules change. Every few months:

1. Re-open the 4 source pages listed in `knowledge_base.json`
   (`sources`), check for changes.
2. Edit the matching chunks in `knowledge_base.json`.
3. Update `last_updated` to today's date.
4. Push to GitHub — Streamlit redeploys automatically.

## If the model name stops working

The app uses `gemini-2.5-flash`. If Google retires or renames it, change
`MODEL_NAME` in `app.py` to another free-tier Flash model (for example
`gemini-2.0-flash`), push, and redeploy.

## Files

| File | What it is |
| --- | --- |
| `app.py` | Streamlit chat app, branding, disclaimer, safety box |
| `retrieval.py` | Keyword-overlap retrieval (no paid services) |
| `knowledge_base.json` | NDIS source chunks + source URLs + last-updated date |
| `requirements.txt` | `streamlit`, `google-genai` |
| `.streamlit/config.toml` | Gold-on-black theme |
| `README.md` | This file |
| `.gitignore` | Keeps `venv/` and secrets out of the repo |
