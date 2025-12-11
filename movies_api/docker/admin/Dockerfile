FROM --platform=linux/amd64 python:3.10.2-slim

WORKDIR /code

RUN groupadd -r web && useradd -r -g web web

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

ENV TZ=Europe/Moscow
RUN apt-get update && apt-get install -y netcat-traditional tzdata && rm -rf /var/lib/apt/lists/*
RUN pip install --upgrade pip
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

COPY ./requirements.txt ./

RUN pip install -r ./requirements.txt

RUN mkdir -p /web
COPY ./docker/admin/entrypoint.sh /web/entrypoint.sh
RUN chmod +x /web/entrypoint.sh

COPY movies_admin/ .

RUN python manage.py collectstatic --no-input

USER web

ENTRYPOINT ["/web/entrypoint.sh"]
