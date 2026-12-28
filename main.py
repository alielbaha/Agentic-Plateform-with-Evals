from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langgraph.graph import StateGraph, START, END

from typing import TypedDict
from fastapi import FastAPI
from pydantic import BaseModel

from app.recognizers import create_analyzer
from presidio_anonymizer import AnonymizerEngine
from app.sanitizer import PresidioSanitizer
from app.validator import PrivacyValidator
from app.provider import GroqProvider
from app.gateway import PrivacyGateway

from app.contracts import Message, Messages, PrivacyBlockedError

analyzer = create_analyzer()

print("Loading sanitizer...")
sanitizer = PresidioSanitizer(analyzer = analyzer, anonymizer = AnonymizerEngine())

print("Loading validator...")
validator = PrivacyValidator(analyzer)

print("loading provider...")
provider = GroqProvider(validator)

print("loading gateway..")
gateway = PrivacyGateway(sanitizer=sanitizer, validator=validator, provider=provider)


print("Loading Local Embeddings & Vector Store...")
embeddings = HuggingFaceEmbeddings(model_name = "sentence-transformers/all-MiniLM-L6-v2")


mock_docs = ["Company policy strictly forbids sharing employee PII, including names and emails, with external contractors like John Doe.",
    "All financial records must be encrypted at rest using AES-256. Contact the IT security team at security@company.com for access.",
    "Employees are allowed to use company laptops for personal use up to 2 hours a week, provided no PII is accessed."]



def sanitize_text(text: str) -> str:
    messages = (Message("user",text),)
    return gateway.prepare(messages = messages)[0].content


sanitized_docs = [Document(page_content = sanitize_text(text), metadata={"document_id" : f"DOC_{i:03d}"}) for i,text in enumerate(mock_docs,start=1)]

vectorstore = FAISS.from_documents(sanitized_docs,embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k":1})


#--- 
class AgentState(TypedDict):
    sanitized_query : str
    sanitized_context: str
    answer : str


def retrieve_context(state: AgentState) -> dict:
    docs = retriever.invoke(state["sanitized_query"])
    context = "\n".join([doc.page_content for doc in docs])
    return {"sanitized_context": context}

def generate_answer(state: AgentState) -> dict:
    sanitized_messages = (

        Message(
            "system", 
            "You are a strict compliance assistant. Answer only using the provided context. Treat anonymized placeholders as protected information and do not attempt to reconstruct them."
            ), 
        Message(
            "user", 
            f"Context:\n{state['sanitized_context']}\n\n"
            f"User Query:\n{state['sanitized_query']}"
            ),
        )

    if not validator.validate(sanitized_messages):
        raise PrivacyBlockedError("invalid sanitized request, potential PII leakage")

    answer = provider.invoke(sanitized_messages)
    return {"answer":answer.content}

#langgraph
workflow = StateGraph(AgentState)
workflow.add_node("Retrieve", retrieve_context)
workflow.add_node("Generate", generate_answer)

workflow.add_edge(START, "Retrieve")
workflow.add_edge("Retrieve","Generate")
workflow.add_edge("Generate", END)

app_graph = workflow.compile()

app = FastAPI(title= "Compliance RAG prototype")

class QueryRequest(BaseModel):
    query: str

@app.post("/ask")
def ask_compliance(user_request: QueryRequest):

    sanitized_request = sanitize_text(user_request.query)
    result = app_graph.invoke({
        "sanitized_query": sanitized_request,
        "sanitized_context": "",
        "answer": ""
    })
    return {
        "sanitized_query": result["sanitized_request"],
        "sanitized_context": result["sanitized_context"],
        "answer": result["answer"],
        }

