# Spec — Multa por atraso na devolução

**Status:** rascunho · **Demanda:** 001-multas-por-atraso · **Versão:** 1

## Contexto e problema
Hoje o sistema registra a devolução de um livro sem consequência para o atraso: o empréstimo tem
prazo de 14 dias, mas quem devolve depois da data prevista não recebe nenhuma cobrança, e a
biblioteca não tem como saber, pelo sistema, quanto deveria ser cobrado. A equipe que opera o
balcão (pela tela web ou pela linha de comando) precisa saber, no momento da devolução, se há multa
e de quanto.

## Objetivo
Ao registrar a devolução de um livro após a data prevista, o sistema calcula, registra no empréstimo
e informa ao operador a multa de R$ 1,00 por dia de atraso.

## Usuários e histórias
- Como **operador da biblioteca**, quero **ver a multa calculada no momento em que registro a
  devolução** para **cobrá-la do membro no balcão**.
- Como **operador da biblioteca**, quero **consultar a multa de empréstimos já devolvidos** para
  **responder dúvidas do membro sobre cobranças passadas**.

## Requisitos funcionais
- **RF-01** — Cálculo da multa na devolução: ao registrar uma devolução, o sistema calcula os dias de
  atraso e o valor da multa conforme RN-01 a RN-04.
- **RF-02** — Registro da multa no empréstimo: o valor da multa e os dias de atraso calculados na
  devolução ficam gravados no empréstimo e persistem após reiniciar o sistema.
- **RF-03** — Valor da multa por dia exposto pela API: a consulta de estado geral da API
  (`/api/estado`) informa o valor da multa por dia de atraso.
- **RF-04** — Multa no empréstimo pela API: a representação de um empréstimo na API (na resposta de
  devolução e nas listagens de empréstimos) inclui os dias de atraso e o valor da multa.
- **RF-05** — Aviso de multa na tela ao devolver: após clicar em "Devolver", a mensagem de sucesso
  informa o valor da multa e os dias de atraso quando houver multa.
- **RF-06** — Multa na lista de empréstimos devolvidos da tela: com "mostrar devolvidos" marcado, cada
  empréstimo devolvido com multa exibe o valor da multa.
- **RF-07** — Multa na devolução pela CLI: o comando `devolver` informa o valor da multa e os dias de
  atraso quando houver multa.
- **RF-08** — Compatibilidade com dados antigos: arquivos de dados gravados antes desta feature
  continuam carregando; empréstimos devolvidos antes dela são tratados como sem multa.

## Regras de negócio
- **RN-01** — Valor da multa: R$ 1,00 por dia de atraso, sem teto (decisão 1).
- **RN-02** — Dias de atraso = (data da devolução − data prevista), em dias corridos. Se o resultado
  for zero ou negativo (devolução na data prevista, antes dela, ou data simulada anterior), os dias de
  atraso são 0 e a multa é R$ 0,00. Nunca há atraso ou multa negativos.
- **RN-03** — Sem carência: a cobrança começa no 1º dia após a data prevista (decisão 4). Devolução no
  dia seguinte à data prevista = 1 dia de atraso = R$ 1,00.
- **RN-04** — A data da devolução é o "hoje" do sistema (inclusive a data simulada, quando definida).
- **RN-05** — A multa existe somente a partir da devolução e fica congelada no empréstimo com o valor
  calculado naquele momento (decisão 3). Mudança futura no valor por dia não altera multas já
  registradas. Empréstimos ativos (não devolvidos) não têm multa, nem estimada.
- **RN-06** — Sem controle de pagamento: a multa é apenas calculada e registrada; não existe estado
  "paga"/"pendente" e a multa não bloqueia novos empréstimos do membro (decisão 2).
- **RN-07** — Empréstimos devolvidos antes desta feature (sem multa registrada nos dados) são tratados
  como multa R$ 0,00 e 0 dias de atraso; não há cobrança retroativa.
- **RN-08** — Valores monetários são exatos ao centavo (sem erro de arredondamento). Na API, a multa e
  o valor por dia são informados como número inteiro de centavos (ex.: 300 = R$ 3,00). Na tela e na
  CLI, são exibidos no formato `R$ 3,00` (vírgula decimal, duas casas).

## Critérios de aceitação
- **CA-01** (RF-01, RF-02, RN-01, RN-03)
  - **Dado** um empréstimo ativo com data prevista 10/11/2026
  - **Quando** a devolução é registrada com hoje = 13/11/2026
  - **Então** o empréstimo fica com 3 dias de atraso e multa de R$ 3,00 (300 centavos)
- **CA-02** (RF-01, RN-03)
  - **Dado** um empréstimo ativo com data prevista 10/11/2026
  - **Quando** a devolução é registrada com hoje = 11/11/2026
  - **Então** o empréstimo fica com 1 dia de atraso e multa de R$ 1,00
- **CA-03** (RF-01, RN-02)
  - **Dado** um empréstimo ativo com data prevista 10/11/2026
  - **Quando** a devolução é registrada com hoje = 10/11/2026
  - **Então** o empréstimo fica com 0 dias de atraso e multa de R$ 0,00
- **CA-04** (RF-01, RN-02)
  - **Dado** um empréstimo ativo com data prevista 10/11/2026
  - **Quando** a devolução é registrada com hoje = 01/11/2026 (inclusive data simulada anterior à data
    do empréstimo)
  - **Então** o empréstimo fica com 0 dias de atraso e multa de R$ 0,00
- **CA-05** (RF-01, RN-01)
  - **Dado** um empréstimo ativo com data prevista 01/01/2026
  - **Quando** a devolução é registrada com hoje = 01/01/2027
  - **Então** o empréstimo fica com 365 dias de atraso e multa de R$ 365,00 (sem teto)
- **CA-06** (RF-02, RN-05)
  - **Dado** um empréstimo devolvido com multa de R$ 3,00
  - **Quando** o sistema é reiniciado e o arquivo de dados é carregado novamente
  - **Então** o empréstimo continua com 3 dias de atraso e multa de R$ 3,00
- **CA-07** (RF-02, RN-05)
  - **Dado** um empréstimo devolvido com multa de R$ 3,00 e a data simulada é alterada para 30 dias
    depois
  - **Quando** o empréstimo é consultado
  - **Então** a multa continua R$ 3,00 e os dias de atraso continuam 3
- **CA-08** (RF-01, RN-05)
  - **Dado** um empréstimo ativo com data prevista já passada (atrasado, não devolvido)
  - **Quando** o empréstimo é consultado pela API
  - **Então** a multa é R$ 0,00 (0 centavos) e os dias de atraso são 0
- **CA-09** (RF-01, RN-06)
  - **Dado** um membro com um empréstimo devolvido com multa de R$ 5,00
  - **Quando** é registrado um novo empréstimo para esse membro de um livro disponível
  - **Então** o empréstimo é criado normalmente, sem erro
- **CA-10** (RF-01)
  - **Dado** um empréstimo já devolvido
  - **Quando** se tenta devolvê-lo de novo
  - **Então** a operação falha com a mesma mensagem de hoje ("Empréstimo N já foi devolvido.") e a
    multa registrada não muda
- **CA-11** (RF-03, RN-08)
  - **Dado** o sistema em funcionamento
  - **Quando** se consulta `GET /api/estado`
  - **Então** a resposta inclui o valor da multa por dia igual a 100 (centavos)
- **CA-12** (RF-04, RN-08)
  - **Dado** um empréstimo ativo com data prevista 3 dias antes de hoje
  - **Quando** se faz `POST /api/emprestimos/{id}/devolver`
  - **Então** a resposta (status 200) inclui dias de atraso = 3 e multa = 300 (centavos)
- **CA-13** (RF-04)
  - **Dado** um empréstimo devolvido com multa de 300 centavos
  - **Quando** se consulta a listagem de empréstimos da API
  - **Então** esse empréstimo aparece com dias de atraso = 3 e multa = 300
- **CA-14** (RF-05, RN-08)
  - **Dado** na tela, um empréstimo ativo com 3 dias de atraso
  - **Quando** o operador clica em "Devolver"
  - **Então** a mensagem de sucesso contém o título do livro, "Multa por atraso: R$ 3,00" e
    "3 dias"
- **CA-15** (RF-05)
  - **Dado** na tela, um empréstimo ativo dentro do prazo
  - **Quando** o operador clica em "Devolver"
  - **Então** a mensagem de sucesso é a atual (`“<título>” devolvido.`), sem menção a multa
- **CA-16** (RF-06)
  - **Dado** na tela, com "mostrar devolvidos" marcado, um empréstimo devolvido com multa de R$ 3,00 e
    outro devolvido sem multa
  - **Quando** a lista de empréstimos é exibida
  - **Então** o primeiro mostra "R$ 3,00" como multa e o segundo não mostra valor de multa
- **CA-17** (RF-05, RF-06, RN-08)
  - **Dado** a tela exibindo uma multa
  - **Quando** se inspeciona de onde vem o valor
  - **Então** o valor exibido é o recebido da API (o frontend não calcula dias de atraso nem multa)
- **CA-18** (RF-07, RN-08)
  - **Dado** um empréstimo #4 ativo com 3 dias de atraso
  - **Quando** se executa `python -m biblioteca devolver 4`
  - **Então** a saída contém a linha atual de devolução e uma linha "Multa por atraso: R$ 3,00
    (3 dias de atraso)"; código de saída 0
- **CA-19** (RF-07)
  - **Dado** um empréstimo #2 ativo dentro do prazo
  - **Quando** se executa `python -m biblioteca devolver 2`
  - **Então** a saída é apenas a linha atual de devolução, sem linha de multa
- **CA-20** (RF-07)
  - **Dado** um empréstimo com 1 dia de atraso
  - **Quando** se executa `devolver` pela CLI
  - **Então** a linha de multa é "Multa por atraso: R$ 1,00 (1 dia de atraso)" (singular)
- **CA-21** (RF-08, RN-07)
  - **Dado** um arquivo de dados gravado antes desta feature, com um empréstimo devolvido 5 dias após
    a data prevista e sem nenhuma informação de multa
  - **Quando** o sistema carrega o arquivo
  - **Então** o carregamento ocorre sem erro e o empréstimo aparece com multa R$ 0,00 e 0 dias de
    atraso, na API e na tela
- **CA-22** (RF-01, RF-07)
  - **Dado** uma base criada com o comando `exemplo` (que contém empréstimos atrasados)
  - **Quando** um empréstimo atrasado dela é devolvido pela tela ou pela CLI
  - **Então** a multa é calculada e exibida conforme CA-14/CA-18, e o comando `exemplo` continua
    funcionando sem erro

## Exemplos
```
$ python -m biblioteca --hoje 2026-11-13 devolver 4
Empréstimo #4 devolvido em 13/11/2026
Multa por atraso: R$ 3,00 (3 dias de atraso)

$ python -m biblioteca --hoje 2026-11-10 devolver 2
Empréstimo #2 devolvido em 10/11/2026
```

API (trecho; nomes de campos a definir no plano):
```
POST /api/emprestimos/4/devolver   (hoje = 2026-11-13, data_prevista = 2026-11-10)
200 { ..., "data_devolucao": "2026-11-13", <dias de atraso>: 3, <multa em centavos>: 300 }

GET /api/estado
200 { ..., "prazo_dias": 14, <multa por dia em centavos>: 100 }
```

Tela, após devolver: `“Dom Casmurro” devolvido. Multa por atraso: R$ 3,00 (3 dias).`

## Requisitos não funcionais
- Apenas biblioteca padrão do Python 3.11.
- Mensagens e rótulos em português; datas exibidas `dd/mm/aaaa`, persistidas em ISO.
- Valor por dia definido como constante de regra junto às demais (prazo etc.), em um único lugar.
- Arquivos de dados antigos continuam carregando (RF-08).
- Testes automatizados cobrindo a regra, a rota alterada e o comando alterado, sem depender da data
  real; os 25 testes atuais continuam passando.

## Fora do escopo
- Controle de pagamento (estado pago/pendente, rota ou comando para quitar multa).
- Bloqueio de novos empréstimos para membros com multa.
- Teto ou limite máximo de multa.
- Carência ou isenção (por dia, por membro ou por data de corte).
- Multa estimada/acumulada para empréstimos ativos atrasados.
- Cálculo retroativo de multa para empréstimos devolvidos antes da feature.
- Recalcular multas já registradas quando o valor por dia mudar.
- Totalizador ou relatório de multas por membro (na API, na tela ou na CLI).
- Exibir multa no comando `emprestimos` da CLI (que lista só ativos, que nunca têm multa).
- Alterar a lógica atual do indicador "Atrasado" e do contador de atrasados na tela (continua como
  está; apontado na pesquisa como cálculo no frontend, mas não faz parte desta demanda).
- Valores em outras moedas ou configuração do valor pela interface.

## Questões em aberto
-

## Histórico
| Versão | Mudança | Motivo |
|--------|---------|--------|
| 1 | Versão inicial | — |
