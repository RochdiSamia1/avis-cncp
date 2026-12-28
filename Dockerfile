# 1. Compilation de l'interface React
FROM node:26-alpine AS interface
WORKDIR /interface
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. Base Python commune, avec Tesseract (arabe et français) pour l'ETL et l'analyse de documents
FROM python:3.14-slim AS base
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-ara tesseract-ocr-fra \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY pipeline/ pipeline/

# 3. ETL
FROM base AS etl
ENTRYPOINT ["python", "-m", "pipeline"]

# 4. Application : API + interface compilée
FROM base AS app
COPY backend/ backend/
COPY --from=interface /interface/dist frontend/dist
ENV HOTE=0.0.0.0
EXPOSE 5000
USER nobody
CMD ["python", "-m", "backend.app"]
