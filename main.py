import os
import re
from pydantic import BaseModel
from typing import TypedDict, List
from fastapi import FastAPI

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import CharacterTextSplitter


from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine


print("Loading Presidio...")
analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()



print("Loading Local Embeddings & Vector Store...")
embeddings = HuggingFaceEmbeddings(model_name = "sentence-transformers/all-MiniLM-L6-v2")


mock_docs = ["Company policy strictly forbids sharing employee PII, including names and emails, with external contractors like John Doe.",
    "All financial records must be encrypted at rest using AES-256. Contact the IT security team at security@company.com for access.",
    "Employees are allowed to use company laptops for personal use up to 2 hours a week, provided no PII is accessed."]


text_splitter = CharacterTextSplitter(chunk_size=100, chunk_overlap= 0)
texts = text_splitter.create_documents(mock_docs)

vectorstore = FAISS.from_documents(texts,embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k":1})

class AgentState(TypedDict):
    query : str
    context : str
    redacted_query : str
    redacted_context: str
    answer : str

def redact_pii(state: AgentState) -> dict:
    user_prompt = state["query"]
    context= state["context"]

    def mask(text):
        analyzed = analyzer.analyze(text=text, language="en")
        anonymized = anonymizer.anonymize(text=text, analyzer_results= analyzed)
        return anonymized.text
        
    return {"redacted_query": mask(user_prompt), "redacted_context": mask(context)}


def retrieve_context(state: AgentState) -> dict:
    docs = retriever.invoke(state["query"])
    context = "\n".join([doc.page_content for doc in docs])
    return {"context": context}

def generate_answer(state: AgentState) -> dict:
    llm = ChatGroq(model= "qwen/qwen3.8-27b", temperature=0)
    prompt = ChatPromptTemplate.from_template("You are a strict compliance assistant. Answer ONLY using the provided context. all potential PII elements in the requests you get are anonymized. "
                                              "'\n\n"
                                              "Context: {redacted_context}\n"
                                              "User Query: {redacted_query}\n"
                                              "Answer:"
                                              )
    chain = prompt | llm

    answer = chain.invoke({"redacted_context":state["redacted_context"], "redacted_query":state["redacted_query"]})
    return {"answer":answer.content}

#langgraph
workflow = StateGraph(AgentState)
workflow.add_node("Redact", redact_pii)
workflow.add_node("Retrieve", retrieve_context)
workflow.add_node("Generate", generate_answer)

workflow.add_edge(START, "Retrieve")
workflow.add_edge("Retrieve", "Redact")
workflow.add_edge("Redact", "Generate")
workflow.add_edge("Generate", END)

app_graph = workflow.compile()

app = FastAPI(title= "Compliance RAG FDE prototype")

class QueryRequest(BaseModel):
    query: str

@app.post("/ask")
async def ask_compliance(req: QueryRequest):
    result = app_graph.invoke({
        "query": req.query,
        "context": "",
        "redacted_query": "",
        "redacted_context": "",
        "answer": ""
    })
    return {
        "orginal_query" : req.query,
        "safe_query" : result["redacted_query"],
        "retrieved_context": result["context"],
        "redacted_context": result["redacted_context"],
        "final_answer": result["answer"]}

