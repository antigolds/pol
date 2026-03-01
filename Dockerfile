# Utiliser Python 3.12 slim
FROM python:3.12-slim

# Répertoire de travail dans le conteneur
WORKDIR /app

# Copier uniquement requirements.txt pour installer les dépendances
COPY requirements.txt .

# Installer les dépendances
RUN pip install --no-cache-dir -r requirements.txt

# Exposer le port NiceGUI
EXPOSE 8080

ENV PYTHONPATH="/app/src:${PYTHONPATH:-}"

# Lancer l'app avec Gunicorn + Uvicorn workers
# 4 workers async par défaut (ajustable via env)
#CMD ["gunicorn", "app:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8080"]
CMD ["python", "app.py"]