import look


def test_safe_escapes_markdown_marks():
    assert look.safe("a_b*c$") == "a\\_b\\*c\\$"


def test_lines_keeps_breaks():
    assert look.lines("one\ntwo") == "one  \ntwo"


def test_sources_line_groups_pages():
    sources = [
        {"paper": "a.pdf", "page": 3, "text": "x"},
        {"paper": "a.pdf", "page": 1, "text": "y"},
        {"paper": "b.pdf", "page": 2, "text": "z"},
    ]
    assert look.sources_line(sources) == "a.pdf (pages 1, 3); b.pdf (pages 2)"


def test_chat_markdown_has_questions_answers_and_sources():
    part = {"question": "Q one?", "answer": "A one", "sources": [{"paper": "a.pdf", "page": 4, "text": "t"}]}
    other = {"question": "Q two?", "answer": "A two", "sources": []}
    messages = [
        {"role": "user", "text": "Q one? Q two?"},
        {"role": "assistant", "text": "x", "parts": [part, other]},
    ]
    text = look.chat_markdown(messages)
    assert "**You:** Q one? Q two?" in text
    assert "**Q: Q one?**" in text
    assert "A two" in text
    assert "*Sources: a.pdf (pages 4)*" in text


def test_chat_markdown_error_message_without_parts():
    messages = [{"role": "assistant", "text": "Something went wrong: boom", "parts": []}]
    assert "Something went wrong: boom" in look.chat_markdown(messages)
