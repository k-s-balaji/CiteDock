from urllib.parse import quote

import requests

import service
import settings


def check(reply):
    if reply.status_code != 200:
        try:
            detail = reply.json()["detail"]
        except Exception:
            detail = "The request failed"
        raise RuntimeError(detail)
    return reply.json()


def add_paper(name, data, progress=None):
    if settings.API_URL:
        files = {"file": (name, data, "application/pdf")}
        reply = requests.post(f"{settings.API_URL}/papers", files=files, timeout=600)
        return check(reply)["chunks"]
    return service.add_paper(name, data, progress)


def list_papers():
    if settings.API_URL:
        reply = requests.get(f"{settings.API_URL}/papers", timeout=30)
        return check(reply)["papers"]
    return service.list_papers()


def remove_paper(name):
    if settings.API_URL:
        reply = requests.delete(
            f"{settings.API_URL}/papers/{quote(name, safe='')}", timeout=30
        )
        check(reply)
        return
    service.remove_paper(name)


def ask(question, papers, history=None):
    history = history or []
    if settings.API_URL:
        body = {"question": question, "papers": papers, "history": history}
        reply = requests.post(f"{settings.API_URL}/ask", json=body, timeout=300)
        return check(reply)
    return service.ask(question, papers, history)
