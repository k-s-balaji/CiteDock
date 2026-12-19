import pymupdf


def load_pdf(data):
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise ValueError("This file is not a readable PDF")
    pages = []
    for number, page in enumerate(pdf, start=1):
        text = page.get_text()
        if text.strip():
            pages.append({"page": number, "text": text})
    pdf.close()
    return pages
