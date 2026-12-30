FROM python:3.13-slim
WORKDIR /app
COPY api/requirements.txt api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY src src
COPY models models
COPY data/processed/sri_lanka_dengue_weather.csv data/processed/sri_lanka_dengue_weather.csv
COPY api api
RUN useradd app
USER app
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
