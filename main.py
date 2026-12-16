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
print("Loading Presidio...")
analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()




# --- 2. Define State ---
class AgentState(TypedDict):
    query: str
    redacted_query: str
    context: str
    answer: str

"""
def redact_pii(text: str) -> str:
    results = analyzer.analyze(text=text, language="en")
    anonymized = anonymizer.anonymize(text=text, analyzer_results= results)
    return anonymized.text
"""


def redact_pii(state: AgentState) -> dict:
    """Redacts PII using Microsoft Presidio."""
    text = state["query"]
    # Analyze and anonymize
    results = analyzer.analyze(text=text, entities=["PERSON", "PHONE_NUMBER", "EMAIL_ADDRESS"], language='en')
    anonymized = anonymizer.anonymize(text=text, analyzer_results=results)
    return {"redacted_query": anonymized.text}

"""
def process_query(query:str) -> dict:
    safe_query = redact_pii(query)
    return {"orginal":query, "safe_query": safe_query}

print(process_query("Ali is a chess player, you can contact him on 0634923812"))
"""


print("Loading Local Embeddings & Vector Store...")

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# Mock Company Policy Document
mock_docs = [
    "Company policy strictly forbids sharing employee PII, including names and emails, with external contractors like John Doe.",
    "All financial records must be encrypted at rest using AES-256. Contact the IT security team at security@company.com for access.",
    "Employees are allowed to use company laptops for personal use up to 2 hours a week, provided no PII is accessed."
]
text_splitter = CharacterTextSplitter(chunk_size=100, chunk_overlap=0)
texts = text_splitter.create_documents(mock_docs)


# Initialize FAISS
vectorstore = FAISS.from_documents(texts, embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 1})


