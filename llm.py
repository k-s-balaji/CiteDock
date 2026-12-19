import re

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

import settings

DONT_KNOW = "I don't know based on the uploaded papers."

ANSWER_PROMPT = ChatPromptTemplate.from_template(
    "You answer questions using only the context given for each question.\n"
    "Each piece of context starts with the paper name and page in square brackets.\n"
    "A question may have more than one part. Answer every part that its context covers.\n"
    "If only some parts are covered, answer those and say which part is missing.\n"
    "If the user asks to simplify, rephrase, or explain a fact covered in the context, "
    "explain it clearly in plain words using only facts from the context.\n"
    "If no part is covered by its context, reply exactly: " + DONT_KNOW + "\n"
    "When you use a piece of context, mention it like [paper name, page 3].\n"
    "Keep each answer short and clear.\n\n"
    "{chat}{layout}{blocks}"
)

REWRITE_PROMPT = ChatPromptTemplate.from_template(
    "Rewrite the last question into a standalone search query so it can be "
    "understood without the chat. Include the exact topic and key phrases "
    "from the relevant earlier question and answer (such as rules, commands, "
    "or specific terms) so document search finds the exact same passage. "
    "Drop style requests like 'more simply', 'in plain English', 'briefly', "
    "or 'in detail'. Reply with only the search query.\n\n"
    "Chat:\n{chat}\n\nLast question: {question}"
)

LAYOUT = (
    "Write the answers in order. Start each answer with a line that says only "
    "### Q1, then ### Q2, and so on, using the same numbers as the questions "
    "below. Write nothing before ### Q1.\n\n"
)


def get_model():
    models = []
    if settings.GEMINI_KEY:
        models.append(
            ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_KEY,
                max_retries=1,
            )
        )
    if settings.OPENROUTER_KEY:
        models.append(
            ChatOpenAI(
                model=settings.OPENROUTER_MODEL,
                api_key=settings.OPENROUTER_KEY,
                base_url="https://openrouter.ai/api/v1",
                max_retries=1,
            )
        )
    if not models:
        raise RuntimeError("Add GEMINI_API_KEY or OPENROUTER_API_KEY to the .env file")
    if len(models) == 1:
        return models[0]
    return models[0].with_fallbacks(models[1:])


def make_context(chunks):
    parts = []
    for chunk in chunks:
        parts.append(f"[{chunk['paper']}, page {chunk['page']}]\n{chunk['text']}")
    return "\n\n".join(parts)


def history_text(history):
    lines = []
    for turn in history[-settings.HISTORY_TURNS :]:
        who = "User" if turn["role"] == "user" else "Assistant"
        lines.append(f"{who}: {turn['text'][:3000]}")
    return "\n".join(lines)


def friendly(error):
    text = str(error)
    low = text.lower()
    if re.search(r"\b429\b", low) or "quota" in low or "resource_exhausted" in low:
        return (
            "The AI model is busy or its free limit is reached. Wait a minute and "
            "try again, or add an OPENROUTER_API_KEY in the .env file as a backup."
        )
    if "api key" in low or "api_key" in low or re.search(r"\b(401|403)\b", low):
        return "The API key was not accepted. Check the key in your .env file."
    if re.search(r"\b404\b", low) or "not found" in low:
        return (
            "The model name was not found. Change GEMINI_MODEL in your .env file "
            "to a model that is listed in AI Studio."
        )
    return "The AI model could not answer: " + text[:200]


def run(values):
    try:
        chain = ANSWER_PROMPT | get_model() | StrOutputParser()
        return chain.invoke(values)
    except RuntimeError:
        raise
    except Exception as error:
        raise RuntimeError(friendly(error))


def split_answers(raw, count):
    pieces = re.split(r"^\s*#{1,4}\s*Q(\d+)\s*:?\s*$", raw, flags=re.MULTILINE)
    answers = [""] * count
    found = 0
    for index in range(1, len(pieces) - 1, 2):
        number = int(pieces[index])
        if 1 <= number <= count:
            answers[number - 1] = pieces[index + 1].strip()
            found += 1
    if found == 0:
        answers[0] = raw.strip()
    return answers


def write_answers(items, history=None):
    chat = ""
    if history:
        chat = (
            "Earlier chat. Use it only to understand follow-up questions. "
            "Facts must come from the context, not from the chat.\n"
            + history_text(history)
            + "\n\n"
        )
    if len(items) == 1:
        layout = ""
        blocks = (
            f"Context:\n{make_context(items[0]['chunks'])}\n\n"
            f"Question: {items[0]['question']}"
        )
    else:
        layout = LAYOUT
        parts = []
        for number, item in enumerate(items, start=1):
            parts.append(
                f"Question Q{number}: {item['question']}\n"
                f"Context for Q{number}:\n{make_context(item['chunks'])}"
            )
        blocks = "\n\n".join(parts)
    raw = run({"chat": chat, "layout": layout, "blocks": blocks})
    return split_answers(raw, len(items))


def standalone(question, history):
    try:
        chain = REWRITE_PROMPT | get_model() | StrOutputParser()
        text = chain.invoke({"chat": history_text(history), "question": question})
    except Exception:
        return question
    return text.strip() or question
