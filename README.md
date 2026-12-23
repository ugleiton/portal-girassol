# Portal Girassol

Inscrição pelo celular, turmas, presença, cronograma e plano de aula para aulas infantis.
FastAPI, MongoDB e React, em clean architecture.

O guia de desenvolvimento é o [docs/plano.md](docs/plano.md). As telas e os fluxos desenhados
estão em [docs/plano-de-desenvolvimento.html](docs/plano-de-desenvolvimento.html).

## Como rodar

    cp .env.example .env
    make subir      # MongoDB em 27018, API em 8010
    make testar     # precisa do MongoDB no ar

## Importar as planilhas

Os arquivos têm dados de saúde de crianças. Deixe-os em `dados/`, que o Git ignora.

    make simular PASTA=../dados                              # só mostra, não grava
    cd backend && uv run portal-importar --pasta ../dados --gravar

O relatório com os casos a conferir fica em `dados/relatorio-importacao.md`. Importar de novo
inclui só o que falta e não altera o que já foi editado no portal.
