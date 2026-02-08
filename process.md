# Articles Search Application - Process Documentation

## Overview

This is a Python application that combines semantic search with ChromaDB and LLM-powered question answering using Ollama. The system stores articles in a vector database and enables intelligent search and retrieval.

## Architecture

### Components

1. **main.py** - Core data management and ChromaDB integration
2. **api.py** - FastAPI REST API endpoints
3. **config.py** - Environment configuration loader
4. **ChromaDB** - Vector database (runs in Docker)
5. **Ollama** - Local LLM for answering questions (runs in Docker)

## Data Injection Process

### Step 1: Define Mock Articles

Mock articles are defined in `main.py` as a `MOCK_ARTICLES` list:

```python
MOCK_ARTICLES = [
    {
        "id": "1",
        "title": "Getting Started with Python",
        "description": "A beginner's guide to Python...",
        "category": "programming",
        "author": "Jane Doe"
    },
    # ... more articles
]
```

Each article contains:
- **id**: Unique identifier
- **title**: Article title (for reference only)
- **description**: Full text content for embedding and search
- **category**: Classification metadata
- **author**: Author name metadata

### Step 2: Store in ChromaDB

The `local_upsert()` function stores articles in ChromaDB:

```python
def local_upsert(article_obj):
    collection.add(
        documents=[article_obj["description"]],           # Text content (will be embedded)
        metadatas=[{                                      # Metadata (not embedded)
            "category": article_obj["category"],
            "author": article_obj.get("author", "")
        }],
        ids=[article_obj["id"]]                           # Unique ID
    )
```

**What happens:**
1. ChromaDB automatically embeds the description using its default embedding function
2. Metadata (category, author) is stored separately without embedding
3. The article is indexed by ID for quick retrieval

### Step 3: Populate Command

Run the populate command to inject all mock articles:

```bash
python main.py populate
```

**Process:**
1. Clears existing articles from ChromaDB
2. Iterates through `MOCK_ARTICLES`
3. Calls `local_upsert()` for each article
4. Shows success/failure status for each article

## Search & Retrieval Process

### Semantic Search Flow

When a user searches or asks a question:

```
User Query
    ↓
API Endpoint (/articles, /ask-local, or search)
    ↓
ChromaDB Query (Semantic Embedding)
    ↓
Retrieve Matching Articles
    ↓
(Optional) Send to Ollama LLM for Answer Generation
    ↓
Return Results + Metadata
```

### Search Command (CLI)

```bash
python main.py search "python programming"
```

**Process:**
1. `search_articles()` function queries ChromaDB
2. ChromaDB embeds the query using the same embedding function
3. Finds semantically similar articles using vector similarity
4. Returns distance scores (lower = more similar)
5. Displays results with distance and metadata

### Search Results Include:
- Article ID
- Document content
- Category
- Author
- Distance score (semantic similarity)

## API Endpoints

### 1. GET `/articles`
Returns all articles stored in ChromaDB.

**Response:**
```json
{
  "articles": [
    {
      "id": "1",
      "document": "A beginner's guide to Python...",
      "category": "programming",
      "author": "Jane Doe"
    },
    ...
  ],
  "count": 5
}
```

### 2. POST `/ask-local`
Asks a question and returns LLM-generated answer + matching articles.

**Request:**
```json
{
  "prompt": "How do I get started with Python?"
}
```

**Process:**
1. Searches ChromaDB for articles matching the prompt
2. Takes top N results (default: 3)
3. Combines article content as context
4. Sends context + question to Ollama LLM
5. Returns answer + matching articles

**Response:**
```json
{
  "answer": "To get started with Python, you should...",
  "matching_articles": [
    {
      "id": "1",
      "document": "A beginner's guide to Python...",
      "category": "programming",
      "author": "Jane Doe",
      "distance": 0.15
    },
    ...
  ],
  "context_used": true
}
```

### 3. CLI Search
```bash
python main.py search "<query>"
```

Returns formatted search results with distance scores.

## Custom Data Injection

### Add Articles from JSON File

```bash
python main.py inject articles.json
```

**JSON File Format:**
```json
[
  {
    "id": "custom-1",
    "title": "My Article",
    "description": "Article content for semantic search",
    "category": "custom-category",
    "author": "Author Name"
  }
]
```

**Process:**
1. Reads JSON file
2. Iterates through articles
3. Calls `inject_articles()` to add to ChromaDB
4. Does NOT clear existing articles (unlike populate)

## ChromaDB Vector Storage

### How Embedding Works

```
Article Description → ChromaDB Embedding Function → Vector (384 dimensions)
                                                      ↓
                                                    Stored in Vector DB
```

ChromaDB uses a default embedding function that converts text to vectors. Similar texts have similar vectors, enabling semantic search.

### Metadata vs Documents

- **Documents** (full text): Embedded and indexed for similarity search
- **Metadata** (category, author): Stored but NOT embedded, used for filtering and display

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────┐
│         Mock Articles in main.py                     │
│  (id, title, description, category, author)         │
└────────────────┬────────────────────────────────────┘
                 │
                 ├─→ populate command ─→ Clear ChromaDB
                 │                         ↓
                 │                    local_upsert()
                 │                         ↓
                 └─→ ChromaDB (Vector DB)
                      ├─ Embedding Index
                      ├─ Document Store
                      └─ Metadata Store
                      
Queries:
                 ┌─→ /articles endpoint ──→ Returns all articles
                 │
    User Query ──┼─→ search command ──────→ Returns matching articles
                 │
                 └─→ /ask-local endpoint ─→ ChromaDB query
                                            ↓
                                        Ollama LLM
                                            ↓
                                       Answer + Articles
```

## Key Concepts

### Vector Similarity
- Articles are converted to vectors (embeddings)
- Queries are also converted to vectors
- Similar vectors = semantically related content
- Distance score indicates similarity (lower = more similar)

### Metadata vs Content
- **Content** (description): Full text, embedded, searchable
- **Metadata** (category, author): Additional info, not embedded, returned in results

### ChromaDB Advantages
- Automatic embedding with client-side DefaultEmbeddingFunction
- Supports both HTTP (Docker) and local persistent storage
- Efficient vector similarity search
- Metadata storage for filtering and display

## Typical Usage Flow

1. **Setup**
   ```bash
   uv venv
   source .venv/bin/activate
   uv pip install -e .
   cd infra && docker compose up -d
   ```

2. **Populate Data**
   ```bash
   python main.py populate
   ```

3. **Start API**
   ```bash
   uvicorn api:app --port 8001
   ```

4. **Search via API**
   ```bash
   curl http://localhost:8001/articles
   curl -X POST http://localhost:8001/ask-local \
     -H "Content-Type: application/json" \
     -d '{"prompt": "python programming"}'
   ```

5. **Or Search via CLI**
   ```bash
   python main.py search "python programming"
   ```

## Summary

The Articles Search system:
1. **Stores** article content and metadata in ChromaDB vector database
2. **Embeds** text automatically using semantic embeddings
3. **Searches** using vector similarity for semantic relevance
4. **Retrieves** matching articles with metadata (author, category)
5. **Answers** questions using Ollama LLM with retrieved context
6. **Provides** multiple interfaces: CLI commands and REST API endpoints
