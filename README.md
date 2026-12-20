# CiteDock

An AI assistant for querying one or more PDFs, providing clear answers with exact page citations—and clearly noting when the answer isn't in your files.

**Live demo:** [https://citedock.streamlit.app/](https://citedock.streamlit.app/)

**Stack:** Python, Gemini API (backup: OpenRouter free models), sentence-transformers, Chroma, LangChain, PyMuPDF, FastAPI, Streamlit, Pytest.

## What it can do

- **Ask multiple questions at once:** Put each question on its own line or end each with `?`—there is no hard question limit. Each question is searched independently so every answer pulls its own pages.
- **Hybrid search (meaning + exact words):** Combines semantic vector search (Chroma) with keyword ranking via Reciprocal Rank Fusion (RRF), so exact terms like `rebase` or `git stash` are found reliably. Measured on a labelled question set (see [Check Retrieval Quality](#check-retrieval-quality)).
- **Page-level citations:** Every answer cites the source file name and page number, with the matching excerpts shown inside an expandable **Sources** section grouped by paper.
- **Follow-up questions:** Understands context from earlier turns (for example, `"explain that more simply"`).
- **Filter & compare papers:** Limit a question to selected PDFs or compare two papers side by side.
- **Smooth upload experience:** Shows a progress bar while indexing a paper and skips duplicates already loaded.
- **Helpful UI touches:** Clickable example questions, animated answers, **Clear chat** and **Download chat** buttons, and readable error messages (for example, when free Gemini rate limits are hit).

## Project Structure

| File | Purpose |
| --- | --- |
| `settings.py` | API keys, model names, and configuration constants |
| `ranker.py` | Keyword ranking and RRF merging of two result lists |
| `loader.py` | Converts PDF bytes into numbered pages |
| `chunker.py` | Splits pages into smaller chunks while preserving page numbers |
| `store.py` | Stores chunks in Chroma and runs hybrid search (meaning + words) |
| `llm.py` | Prompts, Gemini + OpenRouter fallback chain, and user-friendly errors |
| `service.py` | Orchestrates paper ingestion, question splitting, retrieval, and answering |
| `api.py` | FastAPI backend routes wrapping `service.py` |
| `connector.py` | Lets the UI call `service.py` directly or connect through FastAPI |
| `look.py` | Styling, header, and markdown/UI text helpers |
| `app.py` | Streamlit frontend |
| `check.py` | Retrieval check: compares hybrid, vector-only and keyword-only search on labelled questions |
| `questions.json` | 20 test questions, each with a key phrase that marks the page holding the answer |
| `.streamlit/config.toml` | Theme color and upload size settings |
| `tests/` | Pytest suite (14 tests across 2 files: core logic, and end to end with fake embeddings and a fake LLM) |

## Run Locally

### Windows (PowerShell / CMD)

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and add your Gemini API key after `GEMINI_API_KEY=` (free from [Google AI Studio](https://aistudio.google.com)). `OPENROUTER_API_KEY` is optional and is only used as a fallback if Gemini fails.

Start the app:

```bash
streamlit run app.py
```

The first run downloads the small embedding model, so give it a minute. Large PDFs with hundreds of pages can take a few minutes to index the first time; chunks are saved locally in `chroma_data/` so you only wait once.

## Run the Tests

```bash
pytest -v
```

## Check Retrieval Quality

`check.py` measures whether the correct page appears in the top 8 chunks returned by search. It runs offline with the local embedding model, so it uses no Gemini quota and does not touch `chroma_data/` (it stores its own index in `eval_data/`).

**Test set:** 20 hand-written questions over 2 papers, [Attention Is All You Need](https://arxiv.org/abs/1706.03762) (`attention.pdf`, v7) and [BERT](https://arxiv.org/abs/1810.04805) (`bert.pdf`, v1). About half are paraphrased questions and half use exact terms or numbers from the page. Each question in `questions.json` has a key phrase, and the script finds the answer page by looking for that phrase in the PDF text.

**Run it:** put the two PDFs in a `papers/` folder, then:

```bash
python check.py
```

**Results (top 8 chunks, correct page found):**

| Search method | Questions answered |
| --- | --- |
| Hybrid (vector + keyword, RRF) | 19 / 20 |
| Vector only | 18 / 20 |
| Keyword only | 19 / 20 |

The one question hybrid missed was a paraphrase about word order without recurrence, where the paper's answer uses the words "positional encodings" and "sine and cosine".

**Limits:** 20 questions over 2 papers is a small test, so a one-question difference between methods is not strong evidence. Hybrid matched the best single method here and beat vector-only by one question.

## Run the FastAPI Backend (Optional)

By default, the Streamlit UI calls `service.py` directly when `API_URL` is empty. To run the REST API separately:

```bash
uvicorn api:app --reload
```

Open `http://127.0.0.1:8000/docs` to test the endpoints interactively.

## Deploy on Streamlit Community Cloud

1. Push this repository to a public GitHub repo (`.env` stays excluded via `.gitignore`).
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**.
3. Select `k-s-balaji/CiteDock` (or your fork), branch `main`, and main file `app.py`.
4. Open **Advanced settings**, select **Python 3.12**, and add your keys under **Secrets** (TOML format):

```toml
GEMINI_API_KEY = "your-key-here"
OPENROUTER_API_KEY = "your-key-here"
```

5. Click **Deploy** to get your live `.streamlit.app` URL.

## Notes

- **Temporary cloud storage:** On Streamlit Community Cloud, uploaded papers are cleared when the app restarts or redeploys because free disk storage is ephemeral. Idle apps also sleep until a visitor wakes them.
- **Privacy on free API tiers:** Free Gemini API usage may be used by Google to improve its products, so avoid uploading private or sensitive documents.
- **Model availability:** Free model IDs change periodically. If Gemini returns a model-not-found error, update `GEMINI_MODEL` to a current model listed in Google AI Studio.