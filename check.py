import json
import os
import unicodedata
from pathlib import Path

os.environ["CHROMA_DIR"] = "eval_data"

import chunker
import loader
import ranker
import settings
import store


def clean(text):
    text = unicodedata.normalize("NFKC", text).lower()
    return " ".join(text.split())


def read_pages():
    book = {}
    for path in sorted(Path("papers").glob("*.pdf")):
        book[path.name] = loader.load_pdf(path.read_bytes())
    return book


def load_all(book):
    have = store.list_papers()
    for name, pages in book.items():
        if name not in have:
            store.add_chunks(name, chunker.make_chunks(pages, name))


def find_pages(book, item):
    found = set()
    key = clean(item["key"])
    for page in book.get(item["paper"], []):
        if key in clean(page["text"]):
            found.add(page["page"])
    return found


def by_hybrid(question):
    return store.search(question)


def by_vector(question):
    docs = store.get_db().similarity_search(question, k=settings.TOP_K)
    return store.to_dicts(docs)


def by_words(question):
    chunks = store.all_chunks(store.get_db())
    return ranker.keyword_rank(question, chunks, settings.TOP_K)


def hit(chunks, paper, pages):
    for chunk in chunks:
        if chunk["paper"] == paper and chunk["page"] in pages:
            return True
    return False


def main():
    book = read_pages()
    load_all(book)
    items = json.load(open("questions.json"))
    ready = []
    for item in items:
        pages = find_pages(book, item)
        if pages:
            ready.append((item, pages))
        else:
            print("key not found:", item["q"])
    modes = {"hybrid": by_hybrid, "vector": by_vector, "keyword": by_words}
    for name, func in modes.items():
        misses = []
        for item, pages in ready:
            if not hit(func(item["q"]), item["paper"], pages):
                misses.append(item["q"])
        print(name, len(ready) - len(misses), "of", len(ready))
        if name == "hybrid":
            for q in misses:
                print("  missed:", q)


main()
