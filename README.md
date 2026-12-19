# Research Paper Q&A

Upload research papers (PDF), ask as many questions as you like, and get answers with the paper name and page number for every source. If the answer is not in the papers, it says so.

Stack: Gemini API (backup: OpenRouter free models), sentence-transformers, Chroma, LangChain, PyMuPDF, FastAPI, Streamlit, Docker, Pytest.

## What it can do

- Ask many questions in one message. Put each on its own line, or end each with `?`. There is no limit. Each question is searched on its own, so each one finds its own pages.
- Search by meaning and by exact words together, so words like `rebase` or `git stash` are found reliably.
- Every answer shows the paper name and page, with the source text in a Sources box grouped by paper.
- Follow-up questions work (for example "explain that more simply").
- Limit a question to chosen papers. This also works for comparing two papers.
- Progress bar while a paper is being read, and a paper that is already added is skipped.
- Clickable example questions, answers that type out, Clear chat and Download chat buttons.
- Clear error messages, for example when the free Gemini limit is reached.

## Files

| File | Its one job |
|---|---|
| settings.py | keys and numbers in one place |
| ranker.py | ranks chunks by exact words and joins two result lists |
| loader.py | PDF bytes to a list of pages |
| chunker.py | pages to small chunks (each chunk keeps its page number) |
| store.py | save chunks in Chroma and search them (meaning + words) |
| llm.py | prompts, Gemini (OpenRouter as backup), friendly errors |
| service.py | add paper, split questions, search and answer, using the files above |
| api.py | FastAPI routes that call service.py |
| connector.py | lets the screen use service.py directly or through the API |
| look.py | colours, header, and small text helpers for the screen |
| app.py | the Streamlit screen |
| .streamlit/config.toml | theme colour and upload size |
| tests/ | Pytest tests |

## Run on your laptop

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and paste your key after `GEMINI_API_KEY=` (get it free from https://aistudio.google.com). The OpenRouter key is optional and is used only if Gemini fails.

```
streamlit run app.py
```

The first run downloads the small embedding model, so wait a minute. A paper with hundreds of pages can take a few minutes to read the first time. It is saved in the `chroma_data` folder, so you only wait once.

## Run the tests

```
pytest
```

## Run the FastAPI backend alone

```
uvicorn api:app --reload
```

Open http://127.0.0.1:8000/docs to try the routes.

## Docker

Make a `.env` file first (write the keys without quotes), then:

```
docker compose up --build
```

- Screen: http://localhost:8501
- API: http://localhost:8000/docs

In Docker the screen talks to the API container. On your laptop and on Streamlit Cloud the screen uses the same code directly, because `API_URL` is empty.

## Free deployment (Streamlit Community Cloud)

1. Push this folder to a public GitHub repo (`.env` is already in `.gitignore`).
2. Go to https://share.streamlit.io and press New app.
3. Pick the repo, branch `main`, and main file `app.py`.
4. Open Advanced settings, choose Python 3.12, and in Secrets paste:

```
GEMINI_API_KEY = "your key here"
OPENROUTER_API_KEY = "your key here"
```

5. Deploy. You get a public link.

Notes:
- Uploaded papers are lost when the app restarts, because the free disk is temporary.
- Free Gemini usage may be used by Google to improve its products, so do not upload private documents.
- Free model names change often. If Gemini says the model is not found, change `GEMINI_MODEL` to one listed in AI Studio.
