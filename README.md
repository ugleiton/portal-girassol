<div align="center">

<img src="frontend/public/girassol.svg" width="150" alt="Girassol">

# Portal Girassol

**Inscrição, turmas, presença e planos de aula para aulas infantis,<br>do celular dos pais à mesa de quem ensina.**

![Python](https://img.shields.io/badge/Python-3.12-5a3414)
![FastAPI](https://img.shields.io/badge/FastAPI-API-e08a00)
![MongoDB](https://img.shields.io/badge/MongoDB-8.0-4b7a26)
![React](https://img.shields.io/badge/React-19-c98a2b)

[Para que serve](#para-que-serve) · [Telas](#telas) · [Como funciona](#como-funciona) · [Experimente](#experimente) · [Produção](#produção) · [Desenvolvimento](#desenvolvimento)

</div>

## Para que serve

Projetos com aulas para crianças costumam começar o ano com um formulário e uma planilha. Os pais
digitam tudo de novo, alguém separa as turmas à mão, e a lista de presença, as alergias e o
telefone dos responsáveis ficam espalhados.

O Portal Girassol junta isso em um só lugar. Ele serve a qualquer grupo que organize crianças por idade, como escolinhas, oficinas e projetos sociais.

| Quem | O que faz |
|---|---|
| **Pais e responsáveis** | Abrem o QR code, entram com celular e CPF, conferem os dados dos filhos e renovam a inscrição sem redigitar |
| **Gestão** | Abre o período, encaixa as crianças nas turmas por idade, ajusta o que precisar e monta o cronograma |
| **Instrutores** | Veem só as suas turmas, com idade, contato e restrições, fazem a chamada e preparam as aulas |

## Telas

### Para as famílias

Pensadas para o celular. Quem já participou encontra os filhos cadastrados e só confere.

![Entrada, lista de filhos e renovação da inscrição no celular](docs/imagens/familias.png)

### Para a gestão

O encaixe automático propõe a turma pela idade. Depois, basta arrastar. Fora da faixa ou acima das
vagas, o portal pede o motivo e guarda no histórico.

![Quadro de inscrições com uma coluna por turma](docs/imagens/encaixe.png)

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
- **Turmas** com faixa de idade, instrutores e vagas opcionais.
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

## Produção

1. No `.env`, use `MONGO_BANCO=portal_girassol`, uma `CHAVE_SECRETA` própria, `COOKIE_SEGURO=true` e o
   endereço do site em `URL_PUBLICA`, que vai no QR code.
2. Guarde uma cópia da `CHAVE_SECRETA`. Sem ela, os CPFs e as senhas gravados deixam de valer.
3. Suba com `make subir` e coloque um proxy com HTTPS na frente da porta 8080. Informe o endereço dele
   em `set_real_ip_from`, no `frontend/nginx.conf`, para o limite de tentativas contar por pessoa.
4. Crie o primeiro acesso da gestão:

```bash
docker compose exec api portal-criar-gestor "Nome da pessoa" 64900000000
```

Faça cópia de segurança do banco com `mongodump`.

### Trazer cadastros de planilhas

O importador lê as respostas do formulário de inscrição em Excel. Deixe os arquivos em `dados/`, que o
Git ignora. Ele une a mesma criança de anos diferentes, corrige datas trocadas pelo Excel e marca o que
alguém precisa conferir.

```bash
make simular PASTA=../dados                                  # só mostra o resultado
cd backend && uv run portal-importar --pasta ../dados --gravar
```

O relatório fica em `dados/relatorio-importacao.md`. Na tela **Crianças**, o filtro *Só o que falta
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

As fontes Baloo 2 e Nunito são distribuídas sob a SIL Open Font License.
