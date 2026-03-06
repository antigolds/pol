FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install uv
RUN uv pip install --no-cache-dir --system -r requirements.txt
RUN apt-get update && apt-get install -y git

COPY start_app.sh /start_app.sh
RUN chmod +x /start_app.sh

COPY . .

RUN uv pip install --system ./nicegui

# Exposer le port NiceGUI
EXPOSE 8080

ENV PYTHONPATH="/app/src:${PYTHONPATH:-}"

CMD ["/start_app.sh"]