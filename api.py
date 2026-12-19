from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

import service

app = FastAPI(title="Paper Q&A")


class Turn(BaseModel):
    role: str
    text: str


class Question(BaseModel):
    question: str
    papers: list[str] = []
    history: list[Turn] = []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/papers")
def get_papers():
    return {"papers": service.list_papers()}


@app.post("/papers")
async def upload_paper(file: UploadFile = File(...)):
    data = await file.read()
    try:
        count = service.add_paper(file.filename, data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    return {"paper": file.filename, "chunks": count}


@app.delete("/papers/{name}")
def delete_paper(name: str):
    service.remove_paper(name)
    return {"deleted": name}


@app.post("/ask")
def ask_question(body: Question):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question is empty")
    history = [turn.model_dump() for turn in body.history]
    try:
        return service.ask(body.question, body.papers, history)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))
