install:
	python -m pip install -r requirements.txt

test:
	python -m pytest -v

network:
	python -m src.config_parser examples/network.conf network.json

university:
	python -m src.config_parser examples/university.conf university.json

store:
	python -m src.config_parser examples/store.conf store.json
