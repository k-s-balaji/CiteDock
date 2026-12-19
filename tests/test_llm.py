import pytest

import llm
import settings


def test_context_has_paper_and_page():
    chunks = [{"text": "some text", "paper": "a.pdf", "page": 4}]
    context = llm.make_context(chunks)
    assert "[a.pdf, page 4]" in context
    assert "some text" in context


def test_write_answer_returns_text(fake_world):
    chunks = [{"text": "some text", "paper": "a.pdf", "page": 1}]
    answers = llm.write_answers([{"question": "what?", "chunks": chunks}])
    assert "42" in answers[0]


def test_no_keys_gives_error(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_KEY", "")
    with pytest.raises(RuntimeError):
        llm.get_model()


def test_one_key_works(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_KEY", "")
    monkeypatch.setattr(settings, "OPENROUTER_KEY", "fake-key")
    assert llm.get_model() is not None


def test_two_keys_give_backup(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_KEY", "fake-key")
    monkeypatch.setattr(settings, "OPENROUTER_KEY", "fake-key")
    model = llm.get_model()
    assert type(model).__name__ == "RunnableWithFallbacks"


def test_split_answers_by_marker():
    raw = "### Q1\nfirst answer\n### Q2\nsecond answer"
    assert llm.split_answers(raw, 2) == ["first answer", "second answer"]


def test_split_answers_without_marker_keeps_all_text():
    assert llm.split_answers("just text", 1) == ["just text"]
    assert llm.split_answers("just text", 3) == ["just text", "", ""]


def test_split_answers_ignores_wrong_numbers():
    raw = "### Q1\none\n### Q9\nlost"
    assert llm.split_answers(raw, 2) == ["one", ""]


def test_write_answers_for_many_questions(monkeypatch):
    from langchain_core.language_models.fake_chat_models import FakeListChatModel

    fake = FakeListChatModel(responses=["### Q1\nfirst\n### Q2\nsecond"])
    monkeypatch.setattr(llm, "get_model", lambda: fake)
    chunk = {"text": "t", "paper": "a.pdf", "page": 1}
    items = [{"question": "one?", "chunks": [chunk]}, {"question": "two?", "chunks": [chunk]}]
    assert llm.write_answers(items) == ["first", "second"]


def test_history_is_trimmed():
    history = [{"role": "user", "text": str(number)} for number in range(20)]
    text = llm.history_text(history)
    assert len(text.splitlines()) == settings.HISTORY_TURNS


def test_friendly_messages():
    assert "free limit" in llm.friendly(Exception("429 RESOURCE_EXHAUSTED"))
    assert "key" in llm.friendly(Exception("API key not valid"))
    assert "GEMINI_MODEL" in llm.friendly(Exception("404 model not found"))
    assert "could not answer" in llm.friendly(Exception("weird"))


def test_model_error_becomes_friendly_runtime_error(monkeypatch):
    class Broken:
        def invoke(self, *args, **kwargs):
            raise Exception("429 quota")

    from langchain_core.runnables import RunnableLambda

    def boom(value):
        raise Exception("429 quota")

    monkeypatch.setattr(llm, "get_model", lambda: RunnableLambda(boom))
    chunk = {"text": "t", "paper": "a.pdf", "page": 1}
    with pytest.raises(RuntimeError) as error:
        llm.write_answers([{"question": "q?", "chunks": [chunk]}])
    assert "free limit" in str(error.value)
