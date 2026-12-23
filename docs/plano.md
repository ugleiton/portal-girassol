# Plano de desenvolvimento

Guia das etapas. Marque o que foi entregue e registre aqui toda mudança de decisão.
As telas prontas estão no [README](../README.md).

## Decisões

| Tema | Decisão |
|---|---|
| Acesso dos pais | Celular e CPF. Quem veio das planilhas registra o CPF no primeiro acesso, sem outra confirmação |
| Acesso da equipe | Celular e senha própria, pois a equipe vê dados de várias famílias |
| Período | Cada período define suas datas (ano ou semestre). Começa com o ano de 2027 |
| Vagas | Campo opcional. Vazio significa sem limite |
| Cronograma | Só o gestor edita. O instrutor consulta e imprime |
| Planos de aula | Planos prontos formam um acervo por tema, que qualquer instrutor pode copiar |
| Turmas | Letra e faixa: "A - Bebês", "B - 3-4". As faixas pertencem ao período |
| Idade | Calculada em 1º de março, por padrão. Nunca gravada |

## Regras

- A inscrição é o único lugar que diz em que turma a criança está.
- Uma criança tem no máximo uma inscrição por período.
- O encaixe automático só mexe em quem está sem turma. Fora da faixa ou acima das vagas, o gestor
  informa o motivo.
- O convite do período (link e mensagem) só vai para a família que tem inscrição nele.
- Há uma chamada por encontro, e encontro com chamada não pode ser apagado.
- O responsável só alcança os próprios filhos; o instrutor, as próprias turmas.
- Alterações de ficha, turma e presença ficam no histórico.
- `dominio` não importa nada de fora; `aplicacao` só importa `dominio`. Há teste para isso.

## Importação

- Pelo terminal, com simulação antes de gravar. As pendências aparecem na tela Crianças.
- A mesma criança em dois anos vira um cadastro, com uma inscrição em cada ano. Vale o dado mais recente.
- Pai e mãe em respostas separadas viram dois responsáveis da mesma criança.
- Grupo que o Excel transformou em data ("3-4") volta ao texto original.
- Nascimento improvável, telefone sem DDD e nomes parecidos ficam marcados para conferir.

## Etapas

- [x] **1. Fundação.** Camadas, Docker, MongoDB, testes e CI.
- [x] **2. Acesso e equipe.** Entrada dos três perfis, permissões, limite de tentativas, histórico.
  Pronto quando um perfil não alcança dados de outro, com teste para cada caso.
- [x] **3. Importação.** Planilhas de 2025 e 2026, com simulação e relatório.
  Pronto quando rodar duas vezes não duplica ninguém.
- [x] **4. Inscrição dos pais.** Período, QR code, meus filhos e renovação.
  Pronto quando uma família conhecida renova sem redigitar os dados.
- [x] **5. Turmas e encaixe.** Proposta por idade, ajuste manual e publicação.
  Pronto quando toda inscrição está em uma turma ou em uma pendência visível.
- [x] **6. Turma e presença.** Lista do instrutor, chamada, frequência e lista em PDF.
- [x] **7. Temas e cronograma.** Aulas, oficinas, cópia entre turmas e anos, PDF.
- [x] **8. Plano de aula.** Momentos, acervo por tema, cópia e PDF.
