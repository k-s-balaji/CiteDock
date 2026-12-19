from pathlib import Path

from streamlit.testing.v1 import AppTest

import connector
import settings

APP_FILE = str(Path(__file__).parent.parent / "app.py")
PAPER = {"name": "a.pdf", "pages": 3, "chunks": 5}


def fake_ask(question, papers, history=None):
    source = {"paper": "a.pdf", "page": 2, "text": "some text"}
    part = {"question": question, "answer": "hello there", "sources": [source]}
    return {"answer": "hello there", "sources": [source], "parts": [part]}


def open_app(monkeypatch, papers=None, ask=fake_ask):
    monkeypatch.setattr(settings, "TYPING_DELAY", 0)
    monkeypatch.setattr(connector, "list_papers", lambda: papers or [])
    monkeypatch.setattr(connector, "ask", ask)
    return AppTest.from_file(APP_FILE).run()


def test_asking_a_question_shows_answer(monkeypatch):
    app = open_app(monkeypatch, [PAPER])
    app.chat_input[0].set_value("what is this?").run()
    assert not app.exception
    assert len(app.chat_message) == 2
    assert app.chat_message[1].markdown[0].value.strip() == "hello there"


def test_no_papers_shows_steps_and_disables_input(monkeypatch):
    app = open_app(monkeypatch)
    assert not app.exception
    assert any("Upload" in item.value for item in app.markdown)
    assert app.chat_input[0].disabled


def test_example_questions_are_shown_with_a_paper(monkeypatch):
    app = open_app(monkeypatch, [PAPER])
    labels = [button.label for button in app.button]
    assert "What are the main findings?" in labels
    assert "Compare the main findings of the selected papers." not in labels


def test_compare_example_needs_two_papers(monkeypatch):
    second = {"name": "b.pdf", "pages": 2, "chunks": 4}
    app = open_app(monkeypatch, [PAPER, second])
    labels = [button.label for button in app.button]
    assert "Compare the main findings of the selected papers." in labels


def test_clicking_example_asks_it(monkeypatch):
    app = open_app(monkeypatch, [PAPER])
    button = [item for item in app.button if item.label == "What is this paper about?"][0]
    button.click().run()
    assert not app.exception
    assert app.chat_message[0].markdown[0].value == "What is this paper about?"
    assert len(app.chat_message) == 2


def test_many_questions_show_numbered_answers(monkeypatch):
    def many(question, papers, history=None):
        parts = [
            {"question": "One?", "answer": "first", "sources": []},
            {"question": "Two?", "answer": "second", "sources": []},
        ]
        return {"answer": "x", "sources": [], "parts": parts}

    app = open_app(monkeypatch, [PAPER], many)
    app.chat_input[0].set_value("One? Two?").run()
    values = [item.value for item in app.chat_message[1].markdown]
    assert any("Q1." in value for value in values)
    assert any("Q2." in value for value in values)


def test_error_is_shown_not_crashed(monkeypatch):
    def broken(question, papers, history=None):
        raise RuntimeError("no keys")

    app = open_app(monkeypatch, [PAPER], broken)
    app.chat_input[0].set_value("hi").run()
    assert not app.exception
    assert "no keys" in app.chat_message[1].markdown[0].value


def test_history_is_sent_with_the_next_question(monkeypatch):
    seen = []

    def spy(question, papers, history=None):
        seen.append(history)
        return fake_ask(question, papers, history)

    app = open_app(monkeypatch, [PAPER], spy)
    app.chat_input[0].set_value("first?").run()
    app.chat_input[0].set_value("second?").run()
    assert seen[0] == []
    assert [turn["role"] for turn in seen[1]] == ["user", "assistant"]


def test_clear_chat_button(monkeypatch):
    app = open_app(monkeypatch, [PAPER])
    app.chat_input[0].set_value("hi?").run()
    clear = [item for item in app.button if item.label == "Clear chat"][0]
    clear.click().run()
    assert len(app.chat_message) == 0
