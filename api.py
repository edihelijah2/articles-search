"""
FastAPI application returning mock article data.
"""

import json
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from config import (
    ASK_LOCAL_N_RESULTS,
    API_HOST,
    API_PORT,
    OLLAMA_ANSWER_ENABLED,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    RERANK_ENABLED,
    RERANK_TOP_K,
)
from setup import collection

# Default system prompt for Ollama when answering from context
OLLAMA_SYSTEM_PROMPT = "Answer based only on the provided articles."


def generate_answer_with_ollama(
    prompt: str,
    context: str,
    system_prompt: str | None = None,
) -> str:
    """Call Ollama to generate an answer from the given context and prompt. Returns the answer text."""
    base = OLLAMA_BASE_URL.rstrip("/")
    url = f"{base}/api/chat"
    system = system_prompt or OLLAMA_SYSTEM_PROMPT
    try:
        resp = requests.post(
            url,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": f"Context: {context}\n\nQuestion: {prompt}"},
                ],
                "stream": False,
            },
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json().get("message", {}).get("content", "").strip()
    except requests.RequestException as e:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama unavailable: {e!s}. Is Ollama running at {OLLAMA_BASE_URL}?",
        ) from e


def stream_answer_with_ollama(
    prompt: str,
    context: str,
    system_prompt: str | None = None,
):
    """Stream Ollama answer chunks. Yields (content_chunk, is_done) tuples."""
    base = OLLAMA_BASE_URL.rstrip("/")
    url = f"{base}/api/chat"
    system = system_prompt or OLLAMA_SYSTEM_PROMPT
    try:
        resp = requests.post(
            url,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": f"Context: {context}\n\nQuestion: {prompt}"},
                ],
                "stream": True,
            },
            stream=True,
            timeout=120,
        )
        resp.raise_for_status()
        for line in resp.iter_lines():
            if line:
                chunk = json.loads(line)
                content = chunk.get("message", {}).get("content", "")
                if content:
                    yield content, False
        yield "", True
    except requests.RequestException as e:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama unavailable: {e!s}. Is Ollama running at {OLLAMA_BASE_URL}?",
        ) from e


class ArticleAttributesRequest(BaseModel):
    id: str
    title: str
    description: str
    category: str
    author: str = ""


class ArticleDataRequest(BaseModel):
    type: str = "articles"
    attributes: ArticleAttributesRequest


class CreateArticlesRequest(BaseModel):
    data: list[ArticleDataRequest] | ArticleDataRequest


class AskLocalRequest(BaseModel):
    prompt: str


app = FastAPI(
    title="Articles Search API",
    description="API for searching and listing articles",
    version="0.1.0",
)


@app.get("/")
def root():
    """Health check and API info."""
    return {"message": "Articles Search API", "docs": "/docs"}


@app.get("/articles")
def searchArticles(
    prompt: str = None,
    page__size: int = Query(None, alias="page[size]"),
    filter_category: str = Query(None, alias="filter[category]"),
):
    """Return all articles from ChromaDB, or search if prompt is provided. Uses JSON API format.

    Args:
        prompt: Search query (optional)
        page[size]: Number of results to return for search (JSON API pagination)
        filter[category]: JSON API filter by category (e.g. ?filter[category]=programming)
    """
    if prompt:
        n_results = page__size if page__size is not None else ASK_LOCAL_N_RESULTS
        return search(prompt, collection, n_results, category=filter_category)

    try:
        where = {"category": filter_category} if filter_category else None
        results = collection.get(include=["documents", "metadatas"], where=where)
        articles = []
        for i, article_id in enumerate(results["ids"]):
            article = {
                "id": article_id,
                "document": results["documents"][i] if results["documents"] else "",
                "category": results["metadatas"][i].get("category", "") if results["metadatas"] else "",
                "author": results["metadatas"][i].get("author", "") if results["metadatas"] else "",
            }
            articles.append(article)
        return {
            "data": articles,
            "meta": {"count": len(articles), "answer": None, "context_used": False},
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving articles: {e!s}")


@app.get("/articles/stream")
def streamArticles(
    prompt: str = None,
    page__size: int = Query(None, alias="page[size]"),
    filter_category: str = Query(None, alias="filter[category]"),
):
    """Stream articles. If prompt is provided, streams search results with streaming answer generation.

    Args:
        prompt: Search query (optional)
        page[size]: Number of results to return for search (JSON API pagination)
        filter[category]: JSON API filter by category (e.g. ?filter[category]=programming)
    """
    if prompt:
        n_results = page__size if page__size is not None else ASK_LOCAL_N_RESULTS
        return StreamingResponse(
            stream_search(prompt, collection, n_results, category=filter_category),
            media_type="application/x-ndjson",
        )
    try:
        where = {"category": filter_category} if filter_category else None
        results = collection.get(include=["documents", "metadatas"], where=where)
        articles = []
        for i, article_id in enumerate(results["ids"]):
            article = {
                "id": article_id,
                "document": results["documents"][i] if results["documents"] else "",
                "category": results["metadatas"][i].get("category", "") if results["metadatas"] else "",
                "author": results["metadatas"][i].get("author", "") if results["metadatas"] else "",
            }
            articles.append(article)
        response = {"data": articles, "meta": {"count": len(articles), "answer": None, "context_used": False}}
        yield json.dumps(response).encode() + b"\n"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving articles: {e!s}")


@app.post("/articles")
def createArticles(request: CreateArticlesRequest):  # type: ignore
    """Create/populate articles in ChromaDB using chunked ingestion. Follows JSON API spec."""
    from setup import ingest_articles_with_chunks

    # Normalize to list
    articles_data = request.data if isinstance(request.data, list) else [request.data]

    article_objs = []
    for article_data in articles_data:
        article_objs.append({
            "id": article_data.attributes.id,
            "title": article_data.attributes.title,
            "description": article_data.attributes.description,
            "category": article_data.attributes.category,
            "author": article_data.attributes.author or "",
        })

    try:
        ingest_articles_with_chunks(article_objs)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create articles: {e!s}",
        )

    created_articles = [
        {
            "id": o["id"],
            "document": o["description"],
            "category": o["category"],
            "author": o["author"],
        }
        for o in article_objs
    ]

    return {
        "data": created_articles,
        "meta": {
            "count": len(created_articles),
            "message": f"Successfully created {len(created_articles)} article(s)"
        }
    }


def _articles_from_query_results(results) -> list[dict]:
    """Build article list from ChromaDB query results."""
    matching_articles = []
    if not results.get("ids") or not results["ids"][0]:
        return matching_articles
    for i, article_id in enumerate(results["ids"][0]):
        article = {
            "id": article_id,
            "document": results["documents"][0][i] if results["documents"] else "",
            "category": results["metadatas"][0][i].get("category", "") if results["metadatas"] else "",
            "author": results["metadatas"][0][i].get("author", "") if results["metadatas"] else "",
            "distance": results["distances"][0][i] if results.get("distances") else None,
        }
        matching_articles.append(article)
    return matching_articles


def search(prompt: str, collection, n_results: int = None, *, category: str | None = None):
    """Search ChromaDB for articles matching the prompt and generate answer with Ollama. Returns JSON API format."""
    if n_results is None:
        n_results = ASK_LOCAL_N_RESULTS
    where_clause = {"category": category} if category else None
    results = collection.query(
        query_texts=[prompt],
        n_results=n_results,
        where=where_clause,
    )

    documents = results.get("documents") or []
    context = " ".join(documents[0]) if documents and documents[0] else ""
    matching_articles = _articles_from_query_results(results)
    if RERANK_ENABLED and matching_articles:
        from rerank import rerank_articles
        matching_articles = rerank_articles(
            prompt, matching_articles, top_k=RERANK_TOP_K or None
        )
    context_used = bool(context)
    if matching_articles:
        context = " ".join(a.get("document") or "" for a in matching_articles)
    answer = None
    if OLLAMA_ANSWER_ENABLED:
        answer = generate_answer_with_ollama(prompt, context)
        if answer:
            matching_articles.append({
                "id": f"ollama-{hash(prompt) % 10000000}",
                "document": answer,
                "author": "Ollama",
                "category": "generated",
            })

    return {
        "data": matching_articles,
        "meta": {
            "count": len(matching_articles),
            "answer": answer,
            "context_used": context_used,
        },
    }


def stream_search(prompt: str, collection, n_results: int = None, *, category: str | None = None):
    """Stream search results with streaming answer generation from Ollama."""
    if n_results is None:
        n_results = ASK_LOCAL_N_RESULTS
    where_clause = {"category": category} if category else None
    results = collection.query(
        query_texts=[prompt],
        n_results=n_results,
        where=where_clause,
    )
    documents = results.get("documents") or []
    context = " ".join(documents[0]) if documents and documents[0] else ""
    matching_articles = _articles_from_query_results(results)
    if RERANK_ENABLED and matching_articles:
        from rerank import rerank_articles
        matching_articles = rerank_articles(
            prompt, matching_articles, top_k=RERANK_TOP_K or None
        )
    context_used = bool(context)
    if matching_articles:
        context = " ".join(a.get("document") or "" for a in matching_articles)

    yield json.dumps({
        "type": "articles",
        "data": matching_articles,
        "meta": {"count": len(matching_articles), "context_used": context_used},
    }).encode() + b"\n"

    if OLLAMA_ANSWER_ENABLED:
        accumulated_answer = ""
        try:
            for content, is_done in stream_answer_with_ollama(prompt, context):
                if content:
                    accumulated_answer += content
                    yield json.dumps({"type": "answer_chunk", "content": content}).encode() + b"\n"
            if accumulated_answer:
                yield json.dumps({
                    "type": "generated_article",
                    "data": {
                        "id": f"ollama-{hash(prompt) % 10000000}",
                        "document": accumulated_answer.strip(),
                        "author": "Ollama",
                        "category": "generated",
                    },
                }).encode() + b"\n"
            yield json.dumps({"type": "done"}).encode() + b"\n"
        except HTTPException as e:
            yield json.dumps({"type": "error", "error": e.detail}).encode() + b"\n"
    else:
        yield json.dumps({"type": "done"}).encode() + b"\n"





def run():
    """Run the API server (for programmatic use)."""
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT)


if __name__ == "__main__":
    run()
