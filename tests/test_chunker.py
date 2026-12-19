import settings
from chunker import make_chunks


def test_chunk_keeps_page_and_paper():
    pages = [{"page": 3, "text": "short text"}]
    chunks = make_chunks(pages, "a.pdf")
    assert len(chunks) == 1
    assert chunks[0]["page"] == 3
    assert chunks[0]["paper"] == "a.pdf"
    assert chunks[0]["text"] == "short text"


def test_long_text_is_split():
    long_text = "word " * 1000
    chunks = make_chunks([{"page": 1, "text": long_text}], "a.pdf")
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk["text"]) <= settings.CHUNK_SIZE


def test_chunks_never_mix_pages():
    pages = [{"page": 1, "text": "one " * 400}, {"page": 2, "text": "two " * 400}]
    chunks = make_chunks(pages, "a.pdf")
    for chunk in chunks:
        if chunk["page"] == 1:
            assert "two" not in chunk["text"]
        else:
            assert "one" not in chunk["text"]


def test_no_pages_gives_no_chunks():
    assert make_chunks([], "a.pdf") == []
