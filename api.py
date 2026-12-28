"""FastAPI version of the same agent: uvicorn api:app --reload"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent import run_research
from llm import get_llm

app = FastAPI(title="Agentic AI Research Assistant")


class ResearchRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research")
def research(request: ResearchRequest):
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="question must not be empty")
    result = run_research(request.question, llm=get_llm())
    return {"plan": result["plan"], "sources": result["sources"],
            "report": result["report"]}
