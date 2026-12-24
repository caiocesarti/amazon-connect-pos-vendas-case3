.PHONY: audit test lint sim package dry-run

audit:
	python scripts/verificar_segredos.py
	python scripts/validar_dataset.py
	python scripts/validar_flows.py
	python scripts/validar_iac.py

lint:
	python -m ruff check .
	python -m mypy lambda/pos_venda_fulfillment simulador api --ignore-missing-imports
	node --check landing/app.js
	node --check scripts/injetar_widget.js

test:
	python -m pytest --cov=lambda/pos_venda_fulfillment --cov=simulador --cov-report=term-missing --cov-fail-under=90

sim:
	python scripts/servir_local.py --porta 8080

package:
	python scripts/empacotar_lambda.py

dry-run:
	python scripts/seed_dynamodb.py --dry-run
