import time

import streamlit as st

import connector
import look
import settings

st.set_page_config(page_title="CiteDock", page_icon="📑", layout="wide")
look.apply()

EXAMPLES = [
    "What is this paper about?",
    "What are the main findings?",
    "What method does it use?",
    "What are the limitations?",
]
COMPARE = "Compare the main findings of the selected papers."
PLACEHOLDER = "Ask your papers anything. Shift+Enter adds a line for more questions."

for key, value in {"messages": [], "chosen": [], "pending": None, "notice": ""}.items():
    if key not in st.session_state:
        st.session_state[key] = value


def typing(text):
    words = text.split(" ")
    delay = min(settings.TYPING_DELAY, 4 / max(len(words), 1))
    for word in words:
        yield word + " "
        if delay:
            time.sleep(delay)


def show_sources(sources):
    with st.expander(f"Sources ({len(sources)})"):
        groups = {}
        for source in sources:
            groups.setdefault(source["paper"], []).append(source)
        for paper, items in groups.items():
            pages = sorted({item["page"] for item in items})
            badges = " ".join(f":orange-badge[p. {page}]" for page in pages)
            st.markdown(f"**{look.safe(paper)}** {badges}")
            for item in sorted(items, key=lambda found: found["page"]):
                st.caption(f"Page {item['page']}: {look.safe(item['text'])}")


def show_parts(parts, fresh):
    many = len(parts) > 1
    for number, part in enumerate(parts, start=1):
        if many:
            st.markdown(f"##### Q{number}. {look.safe(part['question'])}")
        if fresh:
            st.write_stream(typing(part["answer"]))
        else:
            st.markdown(part["answer"])
        if part["sources"]:
            show_sources(part["sources"])


def show_message(message):
    if message["role"] == "user":
        st.markdown(look.lines(message["text"]))
    elif message.get("parts"):
        show_parts(message["parts"], False)
    else:
        st.markdown(message["text"])


def pick(names):
    st.session_state.chosen = list(names)


def delete(name):
    try:
        connector.remove_paper(name)
    except Exception as error:
        st.session_state.notice = f"Could not delete {name}: {error}"
        return
    st.session_state.chosen = [item for item in st.session_state.chosen if item != name]


def clear_chat():
    st.session_state.messages = []


def ask_this(text):
    st.session_state.pending = text


def load_papers():
    try:
        return connector.list_papers()
    except Exception as error:
        st.error(f"Could not load papers: {error}")
        return []


def add_files(files, papers):
    known = {item["name"] for item in papers}
    for file in files:
        if file.name in known:
            st.info(f"{file.name} is already added. Delete it first to add it again.")
            continue
        bar = st.progress(0, text=f"Reading {file.name}")

        def show(done, total, bar=bar, name=file.name):
            bar.progress(done / total, text=f"{name}: {done} of {total} parts ready")

        try:
            count = connector.add_paper(file.name, file.getvalue(), show)
            bar.empty()
            st.success(f"{file.name}: {count} parts added")
        except Exception as error:
            bar.empty()
            st.error(f"{file.name}: {error}")


def side_panel():
    with st.sidebar:
        look.brand()
        st.markdown("##### Your library")
        files = st.file_uploader(
            "Upload PDFs",
            type="pdf",
            accept_multiple_files=True,
            label_visibility="collapsed",
        )
        papers = load_papers()
        if st.button(
            "Add to library", type="primary", use_container_width=True, disabled=not files
        ):
            add_files(files, papers)
            papers = load_papers()
        if st.session_state.notice:
            st.error(st.session_state.notice)
            st.session_state.notice = ""
        names = [item["name"] for item in papers]
        st.session_state.chosen = [n for n in st.session_state.chosen if n in names]
        for item in papers:
            with st.container(border=True):
                left, right = st.columns([5, 1])
                left.markdown(f"**{look.safe(item['name'])}**")
                left.caption(f"{item['pages']} pages · {item['chunks']} parts")
                right.button(
                    "🗑️",
                    key=f"delete_{item['name']}",
                    on_click=delete,
                    args=(item["name"],),
                    help="Delete this paper",
                )
        if papers:
            first, second = st.columns(2)
            first.button("Select all", on_click=pick, args=(names,), use_container_width=True)
            second.button("Select none", on_click=pick, args=([],), use_container_width=True)
            st.multiselect("Search only these papers (empty means all)", names, key="chosen")
        tools = st.empty()
    return papers, tools


def show_tools(tools):
    with tools.container():
        if st.session_state.messages:
            st.divider()
            st.button("Clear chat", on_click=clear_chat, use_container_width=True)
            st.download_button(
                "Download chat",
                look.chat_markdown(st.session_state.messages),
                file_name="citedock_chat.md",
                mime="text/markdown",
                use_container_width=True,
            )


def show_examples(papers):
    st.markdown("##### Try a question")
    items = list(EXAMPLES)
    if len(papers) > 1:
        items.append(COMPARE)
    columns = st.columns(2)
    for number, text in enumerate(items):
        columns[number % 2].button(
            text,
            key=f"example_{number}",
            on_click=ask_this,
            args=(text,),
            use_container_width=True,
        )


def reply_to(question, box):
    box.empty()
    history = [
        {"role": item["role"], "text": item["text"]}
        for item in st.session_state.messages[-settings.HISTORY_TURNS :]
    ]
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(look.lines(question))
    with st.chat_message("assistant"):
        with st.spinner("Finding the pages that answer this"):
            try:
                reply = connector.ask(question, st.session_state.chosen, history)
                text = reply["answer"]
                parts = reply.get("parts") or [
                    {"question": question, "answer": text, "sources": reply["sources"]}
                ]
            except Exception as error:
                text = f"Something went wrong: {error}"
                parts = []
        if parts:
            show_parts(parts, True)
        else:
            st.markdown(text)
    st.session_state.messages.append({"role": "assistant", "text": text, "parts": parts})


papers, tools = side_panel()
look.hero()
box = st.empty()
if not papers:
    with box.container():
        look.steps()
elif not st.session_state.messages:
    with box.container():
        show_examples(papers)

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        show_message(message)

typed = st.chat_input(
    PLACEHOLDER if papers else "Add a paper in the sidebar first",
    disabled=not papers,
)
question = typed or st.session_state.pending
st.session_state.pending = None
if question:
    reply_to(question, box)
show_tools(tools)
