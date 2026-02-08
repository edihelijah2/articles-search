FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml setup.py ./
RUN pip install --no-cache-dir -e .

# Copy application code
COPY api.py config.py setup.py main.py rerank.py ./

# Expose port
EXPOSE 8001

# Run the API
CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8001"]
