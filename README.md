# MilAssist — Persistent AI Assistant for Military Administration

**SCSP Hackathon 2026 | Track: GenAI.mil**

## What We Built

MilAssist is a personalized, context-aware AI assistant for military service members that solves the key limitation of GenAI.mil: **lack of persistent context**.

GenAI.mil gave 3 million DoD personnel a chatbot. We gave them a **personalized assistant that knows their unit.**

### The Problem
GenAI.mil launched in December 2025 as a stateless chatbot. Users must re-upload documents every session, get generic responses that lack doctrinal terminology, and receive no personalization based on their branch, rank, or role. As DefenseScoop reported, the platform "lacks persistent file management, forcing an analyst to re-upload intelligence reports for every new query."

### Our Solution
MilAssist introduces two persistence layers:

1. **Unit Profile (Layer 1):** Users configure their branch, rank, role, installation, and MOS once. Every subsequent query is automatically contextualized — an S1 NCO at Fort Liberty gets different regulatory references than an Air Force logistics officer at Travis AFB.

2. **Persistent Knowledge Base (Layer 2):** Users upload unit SOPs, regulations, and reference documents once. Documents are chunked, embedded, and stored persistently in a vector database. The assistant retrieves relevant sections across sessions without re-uploading.

The result: responses grounded in the user's specific context, with proper doctrinal terminology and citations back to source documents.

## Tech Stack

- **Frontend:** React (Vite)
- **Backend:** FastAPI (Python)
- **Vector Store:** ChromaDB (persistent)
- **Embeddings:** OpenAI text-embedding-3-small
- **LLM:** Groq API: openai/gpt-oss-120b
- **Storage:** Local filesystem + ChromaDB persistence

## How to Run

### Prerequisites
- Python 3.10+
- Node.js 18+
- OpenAI API key

### Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173

## Datasets/APIs Used

- **OpenAI API** — GPT-4o for generation, text-embedding-3-small for embeddings
- **Army Publishing Directorate** — AR/FM PDFs for pre-loaded regulations
- **Joint Travel Regulations** — DoD travel policy documents
- **GSA Open APIs** — Federal per diem rates (planned integration)

## Team Bravocado

## Track

GenAI.mil
