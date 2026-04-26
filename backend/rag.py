"""RAG Query Pipeline.

Combines:
1. User profile context (Layer 1)
2. Retrieved document chunks (Layer 2)
3. LLM generation with citations
"""

import os

# from openai import OpenAI
from groq import Groq
from prompts import build_full_system_prompt
from documents import query_documents

client_openai = None


def get_client():
    global client_openai
    if client_openai is None:
        client_openai = Groq(api_key=os.getenv("GROQ_API_KEY"))
    return client_openai


def run_query(
    query: str, profile: dict, profile_id: str, chat_history: list[dict] | None = None
) -> dict:
    """Run the full RAG pipeline.

    Args:
        query: The user's question.
        profile: The user's profile dict.
        profile_id: Profile ID for document scoping.
        chat_history: Optional list of prior messages [{"role": ..., "content": ...}].

    Returns:
        dict with "answer", "sources", and "model" fields.
    """
    client = get_client()

    # Step 1: Retrieve relevant chunks
    chunks = query_documents(query, profile_id, n_results=6)

    # Step 2: Build context from retrieved chunks
    context_parts = []
    sources = []
    for i, chunk in enumerate(chunks):
        meta = chunk["metadata"]
        source_label = f"[Source {i + 1}: {meta.get('filename', 'unknown')} | Type: {meta.get('doc_type', 'unknown')}]"
        context_parts.append(f"{source_label}\n{chunk['text']}")
        sources.append(
            {
                "index": i + 1,
                "filename": meta.get("filename", "unknown"),
                "doc_type": meta.get("doc_type", "unknown"),
                "chunk_index": meta.get("chunk_index", 0),
                "relevance_score": round(1 - chunk.get("distance", 0), 3),
            }
        )

    retrieved_context = (
        "\n\n---\n\n".join(context_parts)
        if context_parts
        else "No relevant documents found in the knowledge base."
    )

    # Step 3: Build the system prompt with profile
    system_prompt = build_full_system_prompt(profile)

    # Step 4: Build messages
    messages = [{"role": "system", "content": system_prompt}]

    # Add chat history if present
    if chat_history:
        messages.extend(chat_history[-10:])  # Keep last 10 messages for context window

    # Add the current query with retrieved context
    user_message = f"""Based on the following retrieved documents, answer the user's question.
If the documents don't contain enough information, say so clearly.
Always cite which source you're drawing from (e.g., "[Source 1]").

--- RETRIEVED DOCUMENTS ---
{retrieved_context}
--- END RETRIEVED DOCUMENTS ---

User's question: {query}"""

    messages.append({"role": "user", "content": user_message})

    # Step 5: Generate
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        temperature=0.2,  # Low temperature for factual accuracy
        max_tokens=1500,
    )

    answer = response.choices[0].message.content

    return {
        "answer": answer,
        "sources": sources,
        "model": "gpt-4o",
        "chunks_retrieved": len(chunks),
    }
