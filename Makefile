
profile:
	py-spy record -r 500 --subprocesses -o profile.json -f speedscope python app.py

run:
	export NICEGUI_ENV=DEV && ./app.py