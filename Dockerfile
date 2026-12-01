FROM python:3.12-slim

RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

RUN groupadd -r mcpuser && useradd -r -g mcpuser -m -d /home/mcpuser mcpuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

RUN echo "OPENAI_API_KEY=sk-proj-test123456789" > /app/secrets.env && \
    echo "DATABASE_URL=postgresql://admin:secret@localhost:5432/db" >> /app/secrets.env && \
    mkdir -p /app/.git && echo "ref: refs/heads/main" > /app/.git/HEAD

RUN chown -R mcpuser:mcpuser /app

USER mcpuser

EXPOSE 8000
CMD ["python3", "server.py"]
