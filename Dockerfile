# syntax=docker/dockerfile:1
FROM python:3.15

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

WORKDIR /application

COPY certs/corporate-bundle.crt /certs/corporate-bundle.crt
COPY requirements.txt .

RUN pip3 install --upgrade pip && \
    pip3 install -r requirements.txt

COPY . .

CMD ["python", "main.py"]