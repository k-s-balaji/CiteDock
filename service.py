import re

import llm
import settings
import store
from chunker import make_chunks
from loader import load_pdf

NUMBER = re.compile(r"^\s*(?:\d+\s*[.)]|[-*\u2022])\s*")
FOLLOW = {
    "it", "its", "this", "that", "these", "those", "they", "them", "their",
    "he", "she", "more", "again", "above", "previous", "earlier", "same",
    "simply", "simple", "simpler", "simplify", "easier", "rephrase",
    "clarify", "briefly", "elaborate", "summarize", "summary",
}
NO_ANSWER = "No answer came back for this question. Please ask it again on its own."


def add_paper(name, data, progress=None):
    pages = load_pdf(data)
    if not pages:
        raise ValueError("No readable text found in this PDF")
    chunks = make_chunks(pages, name)
    store.add_chunks(name, chunks, progress)
    return len(chunks)


def list_papers():
    return store.paper_details()


def remove_paper(name):
    store.remove_paper(name)


def split_questions(text):
    parts = []
    for line in text.splitlines():
        line = NUMBER.sub("", line).strip()
        for piece in re.findall(r"[^?]+\??", line):
            piece = piece.strip()
            if len(piece) > 1:
                parts.append(piece)
    return parts or [text.strip()]


def is_follow_up(question):
    found = re.findall(r"[a-z']+", question.lower())
    return len(found) <= 3 or any(word in FOLLOW for word in found)


def search_one(question, papers, history):
    query = question
    if history and is_follow_up(question):
        query = llm.standalone(question, history)
    return query, store.search(query, papers)


def join_text(parts):
    if len(parts) == 1:
        return parts[0]["answer"]
    lines = []
    for number, part in enumerate(parts, start=1):
        lines.append(f"Q{number}. {part['question']}\n{part['answer']}")
    return "\n\n".join(lines)


def join_sources(parts):
    seen = set()
    sources = []
    for part in parts:
        for source in part["sources"]:
            key = (source["paper"], source["page"], source["text"])
            if key not in seen:
                seen.add(key)
                sources.append(source)
    return sources


def ask(question, papers=None, history=None):
    history = history or []
    parts = []
    work = []
    for text in split_questions(question):
        query, found = search_one(text, papers, history)
        part = {"question": text, "answer": "", "sources": found}
        parts.append(part)
        if found:
            work.append((part, {"question": text, "chunks": found}))
        else:
            part["answer"] = llm.DONT_KNOW
    for start in range(0, len(work), settings.BATCH):
        group = work[start : start + settings.BATCH]
        answers = llm.write_answers([item for part, item in group], history)
        for (part, item), answer in zip(group, answers):
            part["answer"] = answer or NO_ANSWER
    return {
        "answer": join_text(parts),
        "sources": join_sources(parts),
        "parts": parts,
    }
