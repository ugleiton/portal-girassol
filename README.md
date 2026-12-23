<div align="center">

<img src="frontend/public/girassol.svg" width="150" alt="Girassol">

# Portal Girassol

**Inscrição, turmas, presença e planos de aula para aulas infantis,<br>do celular dos pais à mesa de quem ensina.**

[![Testes e imagens](https://github.com/ugleiton/portal-girassol/actions/workflows/imagens.yml/badge.svg)](https://github.com/ugleiton/portal-girassol/actions/workflows/imagens.yml)
![Python](https://img.shields.io/badge/Python-3.12-5a3414)
![FastAPI](https://img.shields.io/badge/FastAPI-API-e08a00)
![MongoDB](https://img.shields.io/badge/MongoDB-8.0-4b7a26)
![React](https://img.shields.io/badge/React-19-c98a2b)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-ffc928)](LICENSE)

[Para que serve](#para-que-serve) · [Telas](#telas) · [Como funciona](#como-funciona) · [Experimente](#experimente) · [Imagens prontas](#imagens-prontas) · [Produção](#produção) · [Desenvolvimento](#desenvolvimento)

</div>

## Para que serve

O Portal Girassol organiza aulas infantis do começo ao fim: a inscrição das crianças, a formação das
turmas por idade, o cronograma, os planos de aula e a chamada. Serve a qualquer grupo que reúna
crianças por idade, como escolinhas, oficinas e projetos sociais.

Com ele dá para:

- **receber inscrições pelo celular**, por QR code, e renovar as de quem já participou;
- **formar as turmas por idade**, com encaixe automático e ajuste manual;
- **montar o cronograma** de aulas e oficinas de cada turma;
- **preparar os planos de aula** e reaproveitar os de outros instrutores;
- **fazer a chamada** com contatos, alergias e restrições de cada criança à mão;
- **imprimir em PDF** o plano de aula, o cronograma e a lista da turma.

Cada perfil tem as suas telas:

| Quem | O que faz |
|---|---|
| **Pais e responsáveis** | Abrem o QR code, entram com celular e CPF, conferem os dados dos filhos e renovam a inscrição sem redigitar |
| **Gestão** | Abre o período, encaixa as crianças nas turmas por idade, ajusta o que precisar e monta o cronograma |
| **Instrutores** | Veem só as suas turmas, com idade, contato e restrições, fazem a chamada e preparam as aulas |

## Telas

### Para as famílias

Pensadas para o celular. Quem já participou encontra os filhos cadastrados e só confere. No fim, o
portal pode convidar para o grupo de WhatsApp das famílias.

![Entrada, lista de filhos, renovação da inscrição e convite no celular](docs/imagens/familias.png)

### Para a gestão

O encaixe automático propõe a turma pela idade. Depois, basta arrastar. Fora da faixa ou acima das
vagas, o portal pede o motivo e guarda no histórico.

![Quadro de inscrições com uma coluna por turma](docs/imagens/encaixe.png)

A agenda reúne as aulas de todas as turmas do período.

![Agenda do período, com as aulas de cada turma por dia](docs/imagens/agenda.png)

Cada turma tem o seu cronograma de aulas e oficinas, que pode ser copiado de outra turma ou de outro
ano.

![Editor do cronograma de uma turma](docs/imagens/cronograma.png)

### Para quem ensina

Lista da turma com restrições em destaque, chamada com um toque e plano de aula por momentos.

![Lista da turma, chamada e plano de aula no celular](docs/imagens/instrutores.png)

### Impressos em PDF

Plano de aula, cronograma e lista da turma, com uma versão econômica para gastar menos tinta.

![Os três impressos em PDF](docs/imagens/impressos.png)

<sub>Todas as pessoas que aparecem nas imagens são fictícias.</sub>

## Como funciona

```mermaid
flowchart LR
  A[Gestão abre<br>o período] --> B[Família se inscreve<br>pelo QR code]
  B --> C[Encaixe<br>por idade]
  C --> D[Ajuste<br>manual]
  D --> E[Turmas<br>publicadas]
  E --> F[Cronograma<br>e planos]
  F --> G[Aula<br>e chamada]
```

- **Períodos** de um ano ou um semestre, com prazo de inscrição, data de corte da idade e comunicado
  com aceite.
- **Convite** por período, como o link do grupo de WhatsApp, com uma mensagem. Aparece ao concluir a
  inscrição e só para quem se inscreveu.
- **Turmas** com faixa de idade, instrutores e vagas opcionais.
- **Cronograma** em um só lugar: a agenda do período inteiro ou de uma turma.
- **Temas** em uma lista única, usada em todos os cronogramas.
- **Planos de aula** ligados a uma data do cronograma. Os prontos formam um acervo, que qualquer
  instrutor pode copiar.
- **Irmãos e dois responsáveis**: se o pai e a mãe cadastram a mesma criança, a gestão confirma o
  vínculo, e ela não fica duplicada.
- **Camisetas** somadas por turma e tamanho.

### Cuidado com os dados

São dados de crianças, alguns de saúde. Por isso:

- cada caso de uso confere a permissão: a família só alcança os próprios filhos, e o instrutor, as
  próprias turmas;
- o CPF nunca é guardado em texto, só cifrado com uma chave que fica fora do banco;
- cinco erros bloqueiam o acesso por 15 minutos;
- a equipe usa senha própria, trocada no primeiro acesso;
- alterações de ficha e turma, chamadas e impressões da lista completa ficam no histórico.

> [!IMPORTANT]
> Celular e CPF são fáceis de lembrar, mas outra pessoa pode conhecê-los. No primeiro acesso de quem
> foi importado de planilha, vale o primeiro CPF informado. A gestão pode desfazer um acesso indevido
> em **Crianças → Contato**.

## Experimente

Você precisa do Docker. O banco de demonstração vem com famílias, turmas e aulas fictícias.

```bash
cp .env.example .env
sed -i "s/^CHAVE_SECRETA=.*/CHAVE_SECRETA=$(openssl rand -hex 32)/; s/^MONGO_BANCO=.*/MONGO_BANCO=portal_demonstracao/" .env
make subir
make demonstracao
```

Abra <http://localhost:8080> e entre com um destes acessos:

| Perfil | Onde | Celular | Senha |
|---|---|---|---|
| Família | Página inicial | `64900000001` | CPF `10000000108` |
| Gestão | *Sou da equipe* | `64900000100` | `girassol123` |
| Instrutora | *Sou da equipe* | `64900000200` | `girassol123` |

## Imagens prontas

A cada mudança na `main`, o GitHub testa o projeto e publica duas imagens para `linux/amd64`:

| Imagem | Conteúdo |
|---|---|
| `ghcr.io/ugleiton/portal-girassol-api` | API, gerador de PDF e comandos |
| `ghcr.io/ugleiton/portal-girassol-web` | Telas e nginx, que encaminha `/api` para a API |

Para subir o portal sem baixar o código, só com o Docker:

```bash
mkdir portal-girassol && cd portal-girassol
base=https://raw.githubusercontent.com/ugleiton/portal-girassol/main/deploy
curl -fsSLO $base/docker-compose.yml
curl -fsSL $base/.env.example -o .env
sed -i "s/^CHAVE_SECRETA=.*/CHAVE_SECRETA=$(openssl rand -hex 32)/" .env
docker compose up -d --wait
docker compose exec api portal-criar-gestor "Nome da pessoa" 64900000000
```

O comando final pede uma senha inicial. Depois, abra <http://localhost:8080> e entre em *Sou da equipe*.

O [docker-compose.yml](deploy/docker-compose.yml) de exemplo sobe o MongoDB e as duas imagens. O
resumo dele é este:

```yaml
services:
  mongo:
    image: mongo:8.0
    command: ["--replSet", "rs0", "--bind_ip_all"]
    volumes: ["mongo_dados:/data/db"]
    # O arquivo completo tem o healthcheck que inicia o replica set.
  api: # o nome precisa ser "api": é onde o nginx procura
    image: ghcr.io/ugleiton/portal-girassol-api:latest
    environment:
      MONGO_URL: mongodb://mongo:27017/?replicaSet=rs0
      CHAVE_SECRETA: ${CHAVE_SECRETA}
      URL_PUBLICA: https://seu-endereco
  web:
    image: ghcr.io/ugleiton/portal-girassol-web:latest
    ports: ["127.0.0.1:8080:80"]
```

Para conhecer com dados fictícios, use `MONGO_BANCO=portal_demonstracao` no `.env` e, no lugar de criar
o gestor, rode `docker compose exec api portal-demonstracao`. Os acessos são os de
[Experimente](#experimente).

| Variável | Para que serve | Padrão |
|---|---|---|
| `CHAVE_SECRETA` | Cifra CPFs e senhas. Obrigatória, com 32 caracteres ou mais | |
| `URL_PUBLICA` | Endereço do site, que vai no QR code | `http://localhost:8080` |
| `COOKIE_SEGURO` | `true` com HTTPS, `false` sem | `true` |
| `PORTA_WEB` | Onde o site atende | `127.0.0.1:8080` |
| `PROXY_CONFIAVEL` | Endereço ou rede do proxy com HTTPS | `127.0.0.1` |
| `MONGO_BANCO` | Nome do banco | `portal_girassol` |
| `VERSAO` | Versão das imagens | `latest` |

Para atualizar, rode `docker compose pull && docker compose up -d --wait`. Em produção, prefira fixar a
`VERSAO`. Para publicar uma versão, crie uma tag: `git tag v1.0.0 && git push github v1.0.0`.

## Produção

1. No `.env`, use `MONGO_BANCO=portal_girassol`, uma `CHAVE_SECRETA` própria, `COOKIE_SEGURO=true` e o
   endereço do site em `URL_PUBLICA`, que vai no QR code.
2. Guarde uma cópia da `CHAVE_SECRETA`. Sem ela, os CPFs e as senhas gravados deixam de valer.
3. Suba com as [imagens prontas](#imagens-prontas) ou com `make subir`, e coloque um proxy com HTTPS na
   frente da porta 8080. Informe o endereço dele em `PROXY_CONFIAVEL`, para o limite de tentativas
   contar por pessoa.
4. Crie o primeiro acesso da gestão:

```bash
docker compose exec api portal-criar-gestor "Nome da pessoa" 64900000000
```

Faça cópia de segurança do banco com `mongodump`.

### Trazer cadastros de planilhas

Comece pelo **[arquivo de exemplo](docs/modelos/inscricoes-2026-exemplo.xlsx)**: ele tem as abas e as
colunas que o importador aceita, algumas pessoas fictícias e uma aba *Leia-me* com as regras.

| Aba | O que tem |
|---|---|
| `Respostas ao formulário 1` | Uma linha por inscrição: responsável, celular, filhos, restrições e aceite |
| `Formatado` | As crianças que já têm turma. Pode ficar só com o cabeçalho |
| `Config` | As turmas do ano: idade mínima e nome, como `B - 3-4` |

1. Copie o exemplo para `dados/`, que o Git ignora, e troque as pessoas fictícias pelas suas.
2. Use um arquivo por ano, com o ano no nome, como `inscricoes-2026.xlsx`.
3. Simule, confira o relatório e só então grave.

```bash
make simular PASTA=../dados                                  # só mostra o resultado
cd backend && uv run portal-importar --pasta ../dados --gravar
```

O importador une a mesma criança de anos diferentes, corrige datas trocadas pelo Excel e marca o que
alguém precisa conferir. O relatório fica em `dados/relatorio-importacao.md`. Na tela **Crianças**, o filtro *Só o que falta
conferir* mostra as pendências. Importar de novo inclui só o que falta.

## Desenvolvimento

```text
backend/src/portal
├── dominio      regras: idade, encaixe, cronograma, plano
├── aplicacao    casos de uso, permissões e portas
├── infra        MongoDB, senhas, planilhas e PDF
└── api          rotas FastAPI
frontend/src     telas em React e TypeScript
docs/plano.md    decisões, regras e etapas
```

As dependências apontam para dentro, e um teste impede o contrário. Com
[uv](https://docs.astral.sh/uv/) e o MongoDB no ar:

```bash
docker compose up -d --wait mongo
make testar                                                        # lint e testes
cd backend && uv run uvicorn portal.main:app --reload --port 8010  # API
cd frontend && npm install && npm run dev                          # telas
```

A documentação da API fica em <http://localhost:8010/api/docs>.

## Licença

Distribuído sob a [licença MIT](LICENSE). As fontes Baloo 2 e Nunito seguem a SIL Open Font License.
