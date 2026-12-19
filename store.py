from langchain_chroma import Chroma
from langchain_core.documents import Document

import ranker
import settings

embedder = None


def get_embedder():
    global embedder
    if embedder is None:
        from langchain_huggingface import HuggingFaceEmbeddings

        embedder = HuggingFaceEmbeddings(model_name=settings.EMBED_MODEL)
    return embedder


def get_db():
    return Chroma(
        collection_name="papers",
        embedding_function=get_embedder(),
        persist_directory=settings.CHROMA_DIR,
        collection_metadata={"hnsw:space": "cosine"},
    )


def to_dicts(docs):
    results = []
    for doc in docs:
        results.append(
            {
                "text": doc.page_content,
                "paper": doc.metadata["paper"],
                "page": doc.metadata["page"],
            }
        )
    return results


def all_chunks(db, paper=None):
    if paper:
        data = db.get(where={"paper": paper})
    else:
        data = db.get()
    chunks = []
    for text, meta in zip(data["documents"], data["metadatas"]):
        chunks.append({"text": text, "paper": meta["paper"], "page": meta["page"]})
    return chunks


def remove_paper(name):
    db = get_db()
    found = db.get(where={"paper": name})
    if found["ids"]:
        db.delete(ids=found["ids"])


def add_chunks(name, chunks, progress=None):
    remove_paper(name)
    db = get_db()
    docs = []
    for chunk in chunks:
        meta = {"paper": chunk["paper"], "page": chunk["page"]}
        docs.append(Document(page_content=chunk["text"], metadata=meta))
    total = len(docs)
    for start in range(0, total, settings.EMBED_BATCH):
        db.add_documents(docs[start : start + settings.EMBED_BATCH])
        if progress:
            progress(min(start + settings.EMBED_BATCH, total), total)


def paper_details():
    data = get_db().get(include=["metadatas"])
    info = {}
    for meta in data["metadatas"]:
        item = info.setdefault(meta["paper"], {"pages": set(), "chunks": 0})
        item["pages"].add(meta["page"])
        item["chunks"] += 1
    details = []
    for name in sorted(info):
        details.append(
            {
                "name": name,
                "pages": len(info[name]["pages"]),
                "chunks": info[name]["chunks"],
            }
        )
    return details


def list_papers():
    return [item["name"] for item in paper_details()]


def hybrid(question, paper, k):
    db = get_db()
    rule = {"paper": paper} if paper else None
    chunks = all_chunks(db, paper)
    pool = max(k * 4, 20)
    vec_k = min(pool, len(chunks)) if chunks else k
    by_meaning = to_dicts(db.similarity_search(question, k=vec_k, filter=rule))
    by_words = ranker.keyword_rank(question, chunks, pool)
    return ranker.merge([by_meaning, by_words], k)


def search(question, papers=None):
    if not papers:
        return hybrid(question, None, settings.TOP_K)
    found = []
    for name in papers:
        found += hybrid(question, name, settings.PER_PAPER)
    return found
