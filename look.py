import re

import streamlit as st

CSS = """
.hero {
    padding: 1.3rem 1.5rem;
    border-radius: 16px;
    background: linear-gradient(135deg, #0d9488 0%, #2563eb 100%);
    color: white;
    margin-bottom: 1.2rem;
}
.hero h1 { margin: 0; padding: 0; font-size: 1.9rem; color: white; }
.hero p { margin: 0.35rem 0 0 0; opacity: 0.92; }
.step {
    padding: 1rem 1.1rem;
    border-radius: 14px;
    border: 1px solid rgba(128, 128, 128, 0.35);
    height: 100%;
}
.step b { display: block; margin-bottom: 0.3rem; }
section[data-testid="stSidebar"] .stButton button { border-radius: 10px; }
div[data-testid="stChatMessage"] { border-radius: 14px; }
"""

STEPS = [
    ("1. Upload", "Choose one or more PDF papers in the sidebar."),
    ("2. Add", "Press Add papers and wait while they are read."),
    ("3. Ask", "Ask as many questions as you like. Every answer shows the paper and page."),
]


def apply():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def hero():
    html = (
        '<div class="hero"><h1>Research Paper Q&amp;A</h1>'
        "<p>Ask questions across your papers. Every answer shows where it came from.</p></div>"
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
    out = ["# Paper Q&A chat"]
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
