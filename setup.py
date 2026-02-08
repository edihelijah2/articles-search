"""
Uses ChromaDB (Docker via HTTP by default) with client-side DefaultEmbeddingFunction.
"""

import logging
import os

# Suppress transformers "BertModel LOAD REPORT" (e.g. "embeddings.position_ids | UNEXPECTED")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
logging.getLogger("transformers.utils.loading_report").setLevel(logging.ERROR)

import chromadb
from chromadb.utils import embedding_functions
from langchain_text_splitters import RecursiveCharacterTextSplitter
import uuid

import transformers
transformers.logging.set_verbosity_error()

from sentence_transformers import SentenceTransformer

# 1. Setup Local DB and Embedding Model
embed_model = SentenceTransformer("all-MiniLM-L6-v2")

# 2. Define the Chunking logic
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50,
    separators=["\n\n", "\n", " ", ""]
)

from config import (
    CHROMA_COLLECTION_NAME,
    CHROMA_DATA_PATH,
    CHROMA_HOST,
    CHROMA_PORT,
    CHROMA_USE_HTTP,
)

# 1. ChromaDB client: HTTP (Docker) or local persistent
if CHROMA_USE_HTTP:
    client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
else:
    client = chromadb.PersistentClient(path=CHROMA_DATA_PATH)

embedding_fn = embedding_functions.DefaultEmbeddingFunction()
collection = client.get_or_create_collection(
    name=CHROMA_COLLECTION_NAME,
    embedding_function=embedding_fn,
)



def ingest_articles_with_chunks(articles):
    for article in articles:
        # Split the description into chunks
        chunks = text_splitter.split_text(article['description'])
        parent_id = article.get("id", str(uuid.uuid4()))

        embeddings = []
        documents = []
        metadatas = []
        ids = []

        for i, chunk_text in enumerate(chunks):
           
            chunk_id = f"{parent_id}#chunk_{i}"
            
            ids.append(chunk_id)
            documents.append(chunk_text)
            embeddings.append(embed_model.encode(chunk_text).tolist())
            metadatas.append({
                "parent_id": parent_id,
                "title": article['title'],
                "category": article['category'],
                "author": article['author']
            })
                
        # Add to ChromaDB
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
    print(f"Ingestion complete. Total chunks stored: {collection.count()}")

def local_upsert(article):
    """Add or update an article in ChromaDB. Uses upsert to handle duplicates by updating existing records."""
   # Use a consistent ID (e.g., a slug or original DB ID)
    article_id = article.get("id", article['title'].lower().replace(" ", "-"))
    
    chunks = text_splitter.split_text(article['description'])
    parent_id = article.get("id", str(uuid.uuid4()))

    ids = []
    embeddings = []
    documents = []
    metadatas = []

    for i, chunk_text in enumerate(chunks):
        chunk_id = f"{parent_id}#chunk_{i}"
        
        ids.append(chunk_id)
        documents.append(chunk_text)
        embeddings.append(embed_model.encode(chunk_text).tolist())
        metadatas.append({
            "parent_id": parent_id,
            "title": article['title'],
            "category": article['category'],
            "author": article['author']
        })

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas
    )


# Export for use in other modules
__all__ = ["collection", "client", "ingest_articles_with_chunks", "local_upsert"]



