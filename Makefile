
profile:
	py-spy record -r 500 --subprocesses -o profile.json -f speedscope python app.py

run:
	export NICEGUI_ENV=DEV && ./app.py

run-prod:
	docker compose --profile prod up -d

run-dev:
	docker compose up

clear-nginx-cache:
	sudo rm -rf nginx/cache/*

stop-docker:
	docker compose down

build-docker: clear-nginx-cache stop-docker
	docker compose build

pull:
	git pull
	git submodule update --recursive