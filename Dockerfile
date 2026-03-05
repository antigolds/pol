# Utiliser Python 3.12 slim
FROM python:3.12-slim

# Répertoire de travail dans le conteneur
WORKDIR /app


COPY requirements.txt .

RUN pip install uv
RUN uv pip install --no-cache-dir --system -r requirements.txt
RUN apt-get update && apt-get install -y git

COPY . .

RUN uv pip install --system ./nicegui

RUN chmod +x /app/start_app.sh


# Exposer le port NiceGUI
EXPOSE 8080

ENV PYTHONPATH="/app/src:${PYTHONPATH:-}"

CMD ["/app/start_app.sh"]