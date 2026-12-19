import pytest

from helpers import make_pdf
from loader import load_pdf


def test_pages_have_numbers():
    data = make_pdf(["first page", "second page"])
    pages = load_pdf(data)
    assert len(pages) == 2
    assert pages[0]["page"] == 1
    assert "second" in pages[1]["text"]


def test_empty_page_is_skipped():
    data = make_pdf(["hello", ""])
    pages = load_pdf(data)
    assert len(pages) == 1


def test_page_number_stays_after_empty_page():
    data = make_pdf(["", "hello"])
    pages = load_pdf(data)
    assert pages[0]["page"] == 2


def test_bad_file_gives_error():
    with pytest.raises(ValueError):
        load_pdf(b"this is not a pdf")
