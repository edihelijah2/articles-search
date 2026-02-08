# Articles Search

A Python application for searching articles.

## Prerequisites

- Python 3.11 or higher
- [uv](https://github.com/astral-sh/uv) - Fast Python package installer and resolver

## Installation

1. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
   Or using Homebrew on macOS:
   ```bash
   brew install uv
   ```

2. **Create a virtual environment using uv**:
   ```bash
   uv venv
   ```

3. **Activate the virtual environment**:
   
   On macOS/Linux:
   ```bash
   source .venv/bin/activate
   ```
   
   On Windows:
   ```bash
   .venv\Scripts\activate
   ```

4. **Install dependencies**:
   ```bash
   uv sync
   ```
   Or: `uv pip install -e .`

5. **Configure environment** (optional): copy `.env.example` to `.env` and adjust values.
   ```bash
   cp .env.example .env
   ```

## How to Run the App

### 1. Dependencies and config (first time only)

Complete **Installation** above (`uv sync`, optionally `cp .env.example .env`).

### 2. Start ChromaDB and Ollama (Docker)

The API expects ChromaDB and Ollama to be running. Start them with:

```bash
cd infra && docker compose up -d
```

- **ChromaDB** → `http://localhost:8000`
- **Ollama** → `http://localhost:11435` (tinyllama model)

### 3. Run the API server

From the project root:

```bash
uv run uvicorn api:app --port 8001
```

For development with auto-reload on file changes:

```bash
uv run uvicorn api:app --reload --port 8001
```

### 4. Use the app

- **API docs (Swagger):** http://localhost:8001/docs
- **List articles:** http://localhost:8001/articles
- **Search (with LLM answer):** `GET http://localhost:8001/articles?prompt=your+question`
- **Add articles:** `POST http://localhost:8001/articles` with JSON body (see API Endpoints below)

## API Endpoints

### GET /articles
Returns all articles from ChromaDB, or searches if `?prompt=` is provided.

**Without search:**
```bash
curl http://localhost:8001/articles
```

**With semantic search and Ollama answer:**
```bash
curl "http://localhost:8001/articles?prompt=What+are+planets?"
```

**Response:**
```json
{
  "data": [
    {
      "id": "art1",
      "document": "An overview of planets orbiting the sun",
      "category": "astronomy",
      "author": "Dr. Sarah",
      "distance": 0.54
    }
  ],
  "meta": {
    "count": 1,
    "answer": "Planets are celestial bodies...",
    "context_used": true
  }
}
```

### POST /articles
Creates or updates articles in ChromaDB (follows JSON API spec).

**Request:**
```bash
curl -X POST http://localhost:8001/articles \
  -H "Content-Type: application/json" \
  -d '{
    "data": [
      {
        "type": "articles",
        "attributes": {
          "id": "article-1",
          "title": "The Solar System",
          "description": "An overview of planets orbiting the sun",
          "author": "Dr. Sarah",
          "category": "astronomy"
        }
      }
    ]
  }'
```

**Response:**
```json
{
  "data": [
    {
      "id": "article-1",
      "document": "An overview of planets orbiting the sun",
      "category": "astronomy",
      "author": "Dr. Sarah"
    }
  ],
  "meta": {
    "count": 1,
    "message": "Successfully created 1 article(s)"
  }
}
```

## Architecture

- **FastAPI**: REST API server for article management and search
- **ChromaDB**: Vector database for semantic search with embeddings
- **Ollama + TinyLLaMA**: Local LLM for generating answers from context
- **Docker Compose**: Orchestrates ChromaDB and Ollama services
- **Pydantic**: Request/response validation

## Development

### Adding Dependencies

To add a new dependency:
```bash
uv add <package-name>
```

To add a development dependency:
```bash
uv add --dev <package-name>
```

### Running with uv (without activating venv)

You can also run the application directly with uv without activating the virtual environment:
```bash
uv run main.py
```

This will automatically use the virtual environment managed by uv.

## Project Structure

```
articles-search/
├── main.py              # Main application entry point (ChromaDB)
├── api.py               # FastAPI app (mock articles API)
├── config.py            # Loads settings from environment / .env
├── .env.example         # Example env vars (copy to .env)
├── pyproject.toml       # Project configuration and dependencies
├── README.md            # This file
└── .venv/               # Virtual environment (created by uv venv)
```

## License

MIT
