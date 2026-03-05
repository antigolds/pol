#!/bin/bash

# Lecture des variables d'environnement avec valeurs par défaut
N_WORKERS=${N_WORKERS:-8}               # si N non défini, défaut = 4
BASE_PORT=${BASE_PORT:-8080}

echo "Lancement de $N_WORKERS serveurs NiceGUI à partir du port $BASE_PORT"

start_server() {
    local port=$1
    while true; do
        echo "NiceGUI sur le port $port démarré"
        cd /app && python /app/app.py --port $port
        echo "NiceGUI sur le port $port planté, redémarrage dans 2s..."
        sleep 2
    done
}

# Lancer N serveurs en arrière-plan
for i in $(seq 0 $((N_WORKERS-1))); do
    port=$((BASE_PORT + i))
    start_server $port &
done

# Attendre tous les serveurs
wait