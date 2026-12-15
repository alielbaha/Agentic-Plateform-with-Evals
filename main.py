from fastapi import FastAPI
from pydantic import BaseModel, Field
import re
from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

"""
app = FastAPI(title = "Agentic Plateform API", version = "O.1.O")

class TaskRequest(BaseModel):
    question : str = Field(min_length = 1, max_length = 2000) 

class TaskResponse(BaseModel):
    question : str
    answer : str
    agents_used : list[str]

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/ask", response_model = TaskResponse)
async def ask(request: TaskRequest):
    return TaskResponse(
        question = request.question,
        answer = "agent not avalable yet",
        agents_used = []
    )
"""

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()

def redact_pii(text: str) -> str:
    results = analyzer.analyze()

    results = analyzer.analyze(text=text, entities=["PERSON", "PHONE_NUMBER", "EMAIL_ADDRESS"], language='en')
    anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
    return anonymized.text


def process_query(query: str) -> dict:
    safe_query = redact_pii(query)
    return {"original": query, "safe_query": safe_query}