from dotenv import load_dotenv
import os
import sys
import time

load_dotenv(".env")

print("\n=== BAJAJ AI ASSISTANT SYSTEM TEST ===\n")

# 1. Environment
print("[1/6] Environment")
print("API Key:", "OK" if os.getenv("GOOGLE_API_KEY") else "MISSING")

# 2. Dependencies
print("\n[2/6] Dependencies")

packages = [
    ("pandas", "pandas"),
    ("streamlit", "streamlit"),
    ("pymupdf", "pymupdf"),
    ("faiss", "faiss"),
    ("sklearn", "sklearn"),
    ("google-genai", "google.genai"),
]

for name, module in packages:
    try:
        __import__(module)
        print(f"  {name:<15} OK")
    except Exception as e:
        print(f"  {name:<15} FAIL -> {e}")
        sys.exit(1)

# 3. Customer dataset
print("\n[3/6] Customer Data")

from src.config import CUSTOMER_DATA_PATH
from src.data.customer_repository import CustomerRepository

repo = CustomerRepository(CUSTOMER_DATA_PATH)

print("  Customers:", repo.size)
print("  Dataset:  ", "OK" if repo.size == 10000 else "CHECK")

# 4. RAG
print("\n[4/6] Factsheet RAG")

from src.rag.retriever import FactsheetRetriever

retriever = FactsheetRetriever()

start = time.perf_counter()
chunks = retriever.search(
    "What is the risk of Bajaj Finserv Small Cap Fund?",
    k=3
)
latency = (time.perf_counter() - start) * 1000

print("  Retrieved:", len(chunks))
print("  Latency:  ", f"{latency:.2f} ms")

for chunk in chunks:
    print(
        f"  Page {chunk.page} | "
        f"Score {chunk.score:.3f}"
    )

if not chunks:
    print("  RAG FAIL")
    sys.exit(1)

# 5. Gemini
print("\n[5/6] Gemini Grounded Answer")

from src.services.fund_service import FundService

start = time.perf_counter()

result = FundService().answer(
    "What is the risk of Bajaj Finserv Small Cap Fund?"
)

latency = (time.perf_counter() - start) * 1000

print("  Model:", result["model"])
print("  Latency:", f"{latency:.2f} ms")
print("  Answer:")
print("   ", result["answer"])

print("  Sources:")

for source in result["sources"]:
    print(
        f"    Page {source['page']} | "
        f"Score {source['score']}"
    )

print("  Input tokens:", result["input_tokens"])
print("  Output tokens:", result["output_tokens"])

# 6. Final
print("\n[6/6] RESULT")

if "very high" in result["answer"].lower():
    print("  ✅ ALL SYSTEMS GO")
    print("  ✅ Factsheet grounding working")
    print("  ✅ Gemini working")
    print("  ✅ RAG working")
else:
    print("  ⚠️ Gemini responded, but verify grounding.")

print("\n=== TEST COMPLETE ===\n")