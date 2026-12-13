FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY weather_etl weather_etl
COPY sql sql
ENTRYPOINT ["python", "-m", "weather_etl"]
