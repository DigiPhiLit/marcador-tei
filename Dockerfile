# Marcador TEI-DraCor · imagen con todo lo necesario (Tesseract, Java, Python)
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
      tesseract-ocr tesseract-ocr-spa tesseract-ocr-eng tesseract-ocr-tgl tesseract-ocr-lat \
      default-jre-headless \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY scripts ./scripts
ENV MARCADOR_DATOS=/datos OLLAMA_HOST=http://ollama:11434
VOLUME ["/datos"]
EXPOSE 8000
CMD ["python", "-m", "app", "--host", "0.0.0.0", "--port", "8000", "--sin-navegador"]
