"""Pure logic: loading, chunking, ranking, question handling, LLM helpers."""
import pytest

import llm
import ranker
import service
import settings
from chunker import make_chunks
from helpers import make_pdf
from loader import load_pdf


def test_pdf_to_chunks_keeps_page_numbers():
    pages = load_pdf(make_pdf(["first page", "", "third page has some more words\n" * 50]))
    assert [p["page"] for p in pages] == [1, 3]  # blank page skipped, numbering kept
    chunks = make_chunks(pages, "a.pdf")
    assert len(chunks) > 2
    assert all(len(c["text"]) <= settings.CHUNK_SIZE for c in chunks)
    assert {c["paper"] for c in chunks} == {"a.pdf"}
    assert {c["page"] for c in chunks} == {1, 3}


def test_bad_or_blank_pdf_is_refused(fake_world):
    with pytest.raises(ValueError, match="not a readable PDF"):
        load_pdf(b"not a pdf")
    with pytest.raises(ValueError, match="No readable text"):
        service.add_paper("empty.pdf", make_pdf(["", ""]))


def test_keyword_rank_prefers_rare_words():
    chunks = [{"text": f"common words here {i}", "page": i, "paper": "a"} for i in range(10)]
    chunks[6]["text"] = "never rebase shared commits"
    assert ranker.keyword_rank("what is the rebase rule?", chunks, 3)[0]["page"] == 6
    assert ranker.keyword_rank("what is the?", chunks, 3) == []  # only stop words


def test_merge_rewards_chunks_found_by_both_searches():
    a, b, c = ({"text": t, "page": 1, "paper": "p"} for t in "abc")
    # c and b are in both lists; c ranks higher overall (rank 0 in one list), a is in one list only
    assert ranker.merge([[a, b, c], [c, b]], k=3) == [c, b, a]
    assert len(ranker.merge([[a, b, c], [c, b]], k=2)) == 2


def test_split_questions():
    assert service.split_questions("What is A? What is B?") == ["What is A?", "What is B?"]
    assert service.split_questions("1. What is A\n2) What is B\n- What is C?") == [
        "What is A", "What is B", "What is C?"]
    assert service.split_questions("How does git stash work?") == ["How does git stash work?"]
    assert len(service.split_questions("\n".join(f"Question {n}?" for n in range(40)))) == 40


def test_follow_ups_are_rewritten_clear_questions_are_not(fake_world, monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "standalone", lambda q, h: seen.append(q) or "why do cats sleep")
    history = [{"role": "user", "text": "Why do cats sleep?"}]
    service.search_one("explain that more simply", None, history)
    service.search_one("Why do cats sleep so many hours every day?", None, history)
    service.search_one("explain that more simply", None, [])  # no history, nothing to rewrite
    assert seen == ["explain that more simply"]


def test_split_answers():
    assert llm.split_answers("### Q1\nfirst\n### Q2\nsecond", 2) == ["first", "second"]
    assert llm.split_answers("just text", 3) == ["just text", "", ""]  # no markers
    assert llm.split_answers("### Q1\none\n### Q9\nlost", 2) == ["one", ""]  # bad number


def test_llm_errors_and_keys(monkeypatch):
    assert "free limit" in llm.friendly(Exception("429 RESOURCE_EXHAUSTED"))
    assert "key" in llm.friendly(Exception("API key not valid"))
    assert "GEMINI_MODEL" in llm.friendly(Exception("404 model not found"))
    monkeypatch.setattr(settings, "GEMINI_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_KEY", "")
    with pytest.raises(RuntimeError):
        llm.get_model()
    monkeypatch.setattr(settings, "GEMINI_KEY", "k")
    monkeypatch.setattr(settings, "OPENROUTER_KEY", "k")
    assert type(llm.get_model()).__name__ == "RunnableWithFallbacks"
