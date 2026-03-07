
profile:
	py-spy record -r 500 --subprocesses -o profile.json -f speedscope python app.py

run:
	export NICEGUI_ENV=DEV && ./app.py

run-prod:
	docker compose --profile prod up -d

run-docker-dev:
	docker compose up

clear-nginx-cache:
	sudo rm -r nginx/cache/*