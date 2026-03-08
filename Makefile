
profile:
	py-spy record -r 500 --subprocesses -o profile.json -f speedscope python app.py

run:
	export NICEGUI_ENV=DEV && ./app.py

run-prod:
	docker compose --profile prod up -d

run-dev:
	NICEGUI_ENV=DEV docker compose up

clear-cache:
	sudo rm -rf nginx/cache/*

clear-logs:
	sudo rm -rf nginx/logs/*

stop-docker:
	docker compose down

build-docker:
	docker compose build

pull:
	git pull
	git submodule update --recursive

restart-app:
	docker compose restart app

restart-nginx:
	docker compose restart nginx