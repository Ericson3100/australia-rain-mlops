FROM python:3.11.18-slim
WORKDIR /srv
COPY requirements-serving.lock .
RUN pip install --no-cache-dir -r requirements-serving.lock && useradd --create-home appuser
# src/ hace falta porque el pipeline usa el transformador WeatherFeatures
COPY src src
COPY app app
COPY release release
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
