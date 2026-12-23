.PHONY: demonstracao subir parar testar formatar simular
subir:
	docker compose up -d --build --wait
parar:
	docker compose down
testar:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest
formatar:
	cd backend && uv run ruff check --fix . && uv run ruff format .
simular:
	cd backend && uv run portal-importar --pasta "$(PASTA)"
demonstracao:
	docker compose exec api portal-demonstracao
