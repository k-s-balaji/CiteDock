import re

import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap');

:root {
    --ink: #14213d;
    --muted: #5b6577;
    --line: rgba(20, 33, 61, 0.14);
    --harbor: #0b7a75;
    --harbor-soft: rgba(11, 122, 117, 0.10);
    --mark: #f2b84b;
}

html, body, .stApp {
    font-family: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
span[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded {
    font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    letter-spacing: normal;
}
h1, h2, h3, h4, h5, .wordmark {
    font-family: 'Newsreader', Georgia, 'Times New Roman', serif;
    letter-spacing: -0.01em;
}
div[data-testid="stMainBlockContainer"] { max-width: 60rem; padding-top: 4.5rem; }

/* Header */
.masthead {
    display: flex;
    align-items: baseline;
    gap: 0.9rem;
    flex-wrap: wrap;
    padding-bottom: 0.9rem;
    margin-bottom: 1.3rem;
    border-bottom: 3px solid var(--mark);
}
.masthead .wordmark { font-size: 2.5rem; font-weight: 600; line-height: 1.2; color: var(--ink); }
.masthead .wordmark i { font-style: normal; color: var(--harbor); }
.masthead .tagline { color: var(--muted); font-size: 1rem; margin: 0; }

/* Sidebar brand */
.brand { font-family: 'Newsreader', Georgia, serif; font-size: 1.5rem; font-weight: 600; margin: 0 0 0.6rem 0; }
.brand i { font-style: normal; color: var(--harbor); }

/* Empty-state steps */
.step {
    padding: 1rem 1.1rem;
    border-radius: 10px;
    border: 1px solid var(--line);
    border-top: 3px solid var(--harbor);
    min-height: 9.5rem;
    line-height: 1.45;
}
.step b { display: block; margin-bottom: 0.3rem; font-family: 'Newsreader', Georgia, serif; font-size: 1.15rem; }

/* Buttons and inputs */
.stButton button, .stDownloadButton button { border-radius: 8px; font-weight: 500; }
button[kind="primary"] { background: var(--harbor); border-color: var(--harbor); }
button[kind="primary"]:hover { background: #09645f; border-color: #09645f; }
button:focus-visible, textarea:focus-visible, input:focus-visible { outline: 2px solid var(--mark) !important; outline-offset: 2px; }
section[data-testid="stSidebar"] div[data-testid="stFileUploaderDropzone"] { border: 1.5px dashed var(--harbor); border-radius: 10px; background: var(--harbor-soft); }
section[data-testid="stSidebar"] div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 10px; }

/* Example question buttons */
div[data-testid="stMainBlockContainer"] div[data-testid="stColumn"] .stButton button { text-align: left; justify-content: flex-start; padding: 0.6rem 0.9rem; }

/* Chat */
div[data-testid="stChatMessage"] { border-radius: 12px; padding: 0.9rem 1rem; }
div[data-testid="stChatMessage"] h5 { margin: 0.8rem 0 0.2rem 0; color: var(--ink); }

/* Sources: look like a citation list, with the page number as the marker */
div[data-testid="stExpander"] { border: 1px solid var(--line); border-left: 4px solid var(--mark); border-radius: 8px; }
div[data-testid="stExpander"] summary { font-weight: 500; }
div[data-testid="stExpander"] [data-testid="stCaptionContainer"] { line-height: 1.5; }

@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
@media (max-width: 640px) { .masthead .wordmark { font-size: 2rem; } }
"""

STEPS = [
    ("1. Upload", "Choose one or more PDF papers in the sidebar."),
    ("2. Add", "Press Add to library and wait while they are read."),
    ("3. Ask", "Ask as many questions as you like. Every answer shows the paper and page."),
]


def apply():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def brand():
    st.markdown('<p class="brand">Cite<i>Dock</i></p>', unsafe_allow_html=True)


def hero():
    html = (
        '<div class="masthead"><span class="wordmark">Cite<i>Dock</i></span>'
        '<p class="tagline">Ask your papers. Get answers with the page number.</p></div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def steps():
    columns = st.columns(len(STEPS))
    for column, (title, text) in zip(columns, STEPS):
        html = f'<div class="step"><b>{title}</b>{text}</div>'
        column.markdown(html, unsafe_allow_html=True)


def safe(text):
    return re.sub(r"([\\`*_{}\[\]()#+!$~<>|-])", r"\\\1", text)


def lines(text):
    return text.replace("\n", "  \n")


def sources_line(sources):
    pages = {}
    for source in sources:
        pages.setdefault(source["paper"], set()).add(source["page"])
    items = []
    for paper, numbers in pages.items():
        shown = ", ".join(str(number) for number in sorted(numbers))
        items.append(f"{paper} (pages {shown})")
    return "; ".join(items)


def chat_markdown(messages):
    out = ["# CiteDock chat"]
    for message in messages:
        if message["role"] == "user":
            out.append(f"**You:** {message['text']}")
            continue
        parts = message.get("parts") or []
        if not parts:
            out.append(message["text"])
        for part in parts:
            if len(parts) > 1:
                out.append(f"**Q: {part['question']}**")
            out.append(part["answer"])
            places = sources_line(part["sources"])
            if places:
                out.append(f"*Sources: {places}*")
    return "\n\n".join(out) + "\n"
