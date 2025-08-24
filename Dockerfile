FROM python:3.13-slim

RUN groupadd -g 1000 appuser && useradd -u 1000 -g 1000 -m appuser

WORKDIR /src

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

USER appuser

COPY ./app ./app

CMD ["fastapi", "run", "app/main.py", "--port", "8000"]