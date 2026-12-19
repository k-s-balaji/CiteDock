from langchain_text_splitters import RecursiveCharacterTextSplitter

import settings


def make_chunks(pages, name):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )
    chunks = []
    for page in pages:
        pieces = splitter.split_text(page["text"])
        for piece in pieces:
            chunks.append({"text": piece, "page": page["page"], "paper": name})
    return chunks
