import pytest

import llm
import service
from helpers import make_pdf


def test_add_paper_then_ask(fake_world):
    data = make_pdf(["cats sleep a lot", "dogs bark loudly"])
    count = service.add_paper("a.pdf", data)
    assert count >= 2
    reply = service.ask("do dogs bark?")
    assert "42" in reply["answer"]
    assert reply["sources"][0]["paper"] == "a.pdf"
    assert "page" in reply["sources"][0]
    assert len(reply["parts"]) == 1


def test_ask_with_no_papers_says_dont_know(fake_world, monkeypatch):
    def broken():
        raise AssertionError("model should not be called")

    monkeypatch.setattr(llm, "get_model", broken)
    reply = service.ask("anything")
    assert reply["answer"] == llm.DONT_KNOW
    assert reply["sources"] == []


def test_pdf_without_text_is_refused(fake_world):
    with pytest.raises(ValueError):
        service.add_paper("empty.pdf", make_pdf(["", ""]))


def test_list_and_remove(fake_world):
    service.add_paper("a.pdf", make_pdf(["hello world"]))
    assert service.list_papers() == [{"name": "a.pdf", "pages": 1, "chunks": 1}]
    service.remove_paper("a.pdf")
    assert service.list_papers() == []


def test_split_on_question_marks():
    assert service.split_questions("What is A? What is B?") == ["What is A?", "What is B?"]


def test_split_on_new_lines_and_numbers():
    text = "1. What is A\n2) What is B\n- What is C?"
    assert service.split_questions(text) == ["What is A", "What is B", "What is C?"]


def test_no_limit_on_number_of_questions():
    text = "\n".join(f"Question number {number}?" for number in range(40))
    assert len(service.split_questions(text)) == 40


def test_single_question_stays_one():
    assert service.split_questions("How does git stash work?") == ["How does git stash work?"]


def test_each_question_is_searched_and_answered_by_batch(fake_world, monkeypatch):
    service.add_paper("a.pdf", make_pdf(["cats sleep", "dogs bark"]))
    batches = []

    def fake_write(items, history=None):
        batches.append(len(items))
        return [f"answer {item['question']}" for item in items]

    monkeypatch.setattr(llm, "write_answers", fake_write)
    text = "\n".join(f"Do cats sleep {number}?" for number in range(12))
    reply = service.ask(text)
    assert len(reply["parts"]) == 12
    assert batches == [5, 5, 2]
    assert all(part["answer"] for part in reply["parts"])


def test_missing_answer_gets_a_message(fake_world, monkeypatch):
    service.add_paper("a.pdf", make_pdf(["cats sleep"]))
    monkeypatch.setattr(llm, "write_answers", lambda items, history=None: ["", "ok"])
    reply = service.ask("Do cats sleep? Do cats purr?")
    assert reply["parts"][0]["answer"] == service.NO_ANSWER
    assert reply["parts"][1]["answer"] == "ok"


def test_follow_up_question_is_rewritten(fake_world, monkeypatch):
    service.add_paper("a.pdf", make_pdf(["cats sleep"]))
    seen = []

    def fake_standalone(question, history):
        seen.append(question)
        return "Why do cats sleep a lot?"

    monkeypatch.setattr(llm, "standalone", fake_standalone)
    history = [{"role": "user", "text": "Why do cats sleep?"}]
    service.ask("explain that more simply", [], history)
    assert seen == ["explain that more simply"]


def test_clear_question_is_not_rewritten(fake_world, monkeypatch):
    service.add_paper("a.pdf", make_pdf(["cats sleep"]))

    def broken(question, history):
        raise AssertionError("should not rewrite")

    monkeypatch.setattr(llm, "standalone", broken)
    history = [{"role": "user", "text": "hi"}]
    service.ask("Why do cats sleep so many hours every day?", [], history)


def test_sources_have_no_duplicates(fake_world):
    service.add_paper("a.pdf", make_pdf(["cats sleep a lot"]))
    reply = service.ask("Do cats sleep? Do cats sleep?")
    texts = [source["text"] for source in reply["sources"]]
    assert len(texts) == len(set(texts))
