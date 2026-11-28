# Pesquisa — Multa por atraso na devolução

## Entendimento da demanda
Cobrar multa do membro quando um livro é devolvido após a data prevista. Hoje o sistema só registra a devolução; não há consequência financeira para o atraso. A demanda não diz valor, forma de cálculo, nem o que acontece com a multa depois de calculada.

## Estado atual do sistema
- Prazo fixo de 14 dias, constante única: `biblioteca/servicos.py:15`. `emprestar` calcula `data_prevista = hoje + prazo` (`servicos.py:93-100`).
- `devolver` apenas grava `data_devolucao = hoje` e salva (`servicos.py:105-113`). Não compara com `data_prevista` e retorna só o `Emprestimo`.
- `Emprestimo` não tem campo de multa (`modelos.py:25-36`). `ativo` = `data_devolucao is None` (`modelos.py:34-36`).
- Atraso já existe só como conceito de exibição: o frontend calcula "Atrasado" comparando `data_prevista < estado.hoje` (`web/app.js:33`, `web/app.js:64`). Isso é regra no frontend, o que a convenção do CLAUDE.md proíbe para valores de negócio.
- Persistência: `Emprestimo(**d)` na carga (`repositorio.py:60-65`); `asdict` na gravação (`repositorio.py:52-57`). Campo novo com default carrega JSON antigo sem problema; se for data, precisa entrar nas listas de campos de data (`repositorio.py:54`, `:62`).
- API: `_emprestimo` serializa o empréstimo (`web.py:61-73`); `estado()` expõe `prazo_dias` (`web.py:46`); devolução em `web.py:99-101`.
- CLI: `devolver` imprime só "devolvido em ..." (`cli.py:101-103`); `emprestimos` lista ativos (`cli.py:~105-111`). O comando `exemplo` cria empréstimos com 20, 3, 30 e 10 dias atrás (`cli.py:144`), ou seja, haverá atrasados nos dados de demonstração.
- Frontend: botão Devolver em `web/app.js:113`/`:171-173`; mensagem de sucesso por ação em `web/app.js:~180-185`.

## Pontos de impacto
| Arquivo | Trecho | Por que é afetado |
|---------|--------|-------------------|
| `biblioteca/servicos.py` | `:15` (constantes), `:105-113` (`devolver`) | Nova constante de valor da multa; cálculo de dias de atraso e multa na devolução; possível consulta de multas por membro |
| `biblioteca/modelos.py` | `:25-36` | Campo(s) novo(s) em `Emprestimo` (ex.: multa, e estado de pagamento se houver); sem lógica de negócio |
| `biblioteca/repositorio.py` | `:52-65` | Serializar campo(s) novo(s); defaults para JSON antigo |
| `biblioteca/web.py` | `:46`, `:61-73`, `:99-101` | Expor valor/regra da multa em `/api/estado` e no empréstimo; eventual rota de pagamento |
| `biblioteca/web/app.js`, `index.html` | `:33`, `:64`, `:105-113`, `:171-185` | Mostrar multa devida/paga, avisar na devolução; valores vêm da API |
| `biblioteca/cli.py` | `:101-111` | Exibir multa na devolução e nas listagens; comando de pagamento se aplicável |
| `tests/test_servicos.py`, `tests/test_web.py`, `tests/test_cli.py` | — | Testes obrigatórios por convenção para regra, rota e comando novos |

## Padrões e convenções a seguir
- Regras só em `servicos.py`; constantes no topo (`servicos.py:15`; CLAUDE.md).
- Violação de regra via exceções de `erros.py` (`servicos.py:86`, `:110`); API mapeia `NaoEncontrado`→404, demais→422 (`web.py:150-153`).
- "Hoje" sempre via `self.relogio.hoje()` (`servicos.py:93`, `:111`); nunca `date.today()`.
- Feature visível deve existir na API e na tela; CLI quando fizer sentido.
- Frontend não calcula regras: a lógica de atraso hoje em `app.js:33` e `:64` é só exibição, mas multa deve vir da API.
- Mensagens em português, datas `dd/mm/aaaa` na exibição e ISO na persistência.

## Restrições técnicas
- Apenas biblioteca padrão. Valor monetário: evitar `float` (considerar `Decimal` ou centavos inteiros). Isso afeta a serialização JSON, pois `Decimal` não serializa nativamente em `json.dumps` (`repositorio.py:41`, `web.py:154`).
- JSON antigo sem os campos novos deve continuar carregando (CLAUDE.md). Empréstimos já devolvidos em atraso no histórico ficarão sem multa registrada, a menos que ela seja calculada sob demanda.
- Decisão de design para o planejador: multa persistida na devolução (congelada) versus derivada de `data_prevista`/`data_devolucao` (recalculada). Isso interage com a mudança futura do valor da constante.

## Linha de base de testes
`python -m unittest` → 25 testes, todos passando (OK em ~3,4s).

## Riscos e casos de borda
- Devolução exatamente em `data_prevista` ou antes: sem multa (limite do atraso é inclusivo ou não?).
- Atraso em empréstimo ainda ativo (não devolvido): a multa só nasce na devolução, ou acumula e aparece antes?
- Valor monetário e arredondamento; formato de exibição (R$ com vírgula) vs. API.
- Data simulada (`PUT /api/hoje`, `web.py:103-110`) pode ser anterior ao empréstimo ou à data prevista; garantir atraso nunca negativo.
- Multa em aberto de um membro deve impedir novos empréstimos? Hoje `emprestar` não consulta nada do membro além de existência e duplicidade (`servicos.py:82-91`).
- Dados de exemplo (`cli.py:144`) já terão atrasos; a demo deve mostrar multas sem quebrar o `exemplo`.
- Concorrência: a API usa trava global (`web.py:146`), então não é preocupação adicional.
- Histórico: empréstimos já devolvidos com atraso antes da feature.

## Perguntas para o solicitante
<!-- Só decisões de negócio que o código não responde. Máx. 4. Recomendada primeiro. -->

### P1. Como a multa é calculada?
- **Valor fixo por dia de atraso, R$ 1,00/dia (recomendada)** — simples, previsível e fácil de explicar ao membro.
- Valor por dia com teto (ex.: R$ 1,00/dia, máximo R$ 30,00) — evita multa maior que o valor do livro.
- Valor fixo único por devolução atrasada (ex.: R$ 5,00) — mais simples, mas não cresce com o atraso.
- Outro valor/regra (informar).

### P2. A multa precisa ser registrada como paga e bloquear o membro?
- **Apenas calcular e registrar a multa na devolução, sem controle de pagamento (recomendada)** — menor escopo; pagamento tratado fora do sistema.
- Registrar multa com status pendente/paga e rota/comando para quitar — controle completo, escopo maior.
- Registrar pendente/paga e bloquear novos empréstimos de quem tem multa pendente — regra mais forte, exige também o fluxo de pagamento.

### P3. Quando a multa passa a existir?
- **Somente na devolução, congelada com o valor calculado naquele dia (recomendada)** — consistente com o histórico, mesmo se o valor da multa mudar depois.
- Também exibir multa estimada acumulada para empréstimos ainda ativos e atrasados — informa o membro antes, mas é valor provisório.

### P4. Há carência ou isenção?
- **Sem carência: multa a partir do 1º dia após a data prevista (recomendada)** — regra direta.
- Carência de 1 a 3 dias antes de começar a cobrar — mais tolerante.
- Sem multa para empréstimos devolvidos antes de uma data de corte (histórico anterior à feature) — evita cobrar retroativamente. Neste caso, informe se vale.

## Referências
- `CLAUDE.md` (arquitetura e convenções)
- `biblioteca/servicos.py`, `biblioteca/modelos.py`, `biblioteca/repositorio.py`, `biblioteca/web.py`, `biblioteca/cli.py`, `biblioteca/web/app.js`
- Commits anteriores: `eb79f24` (interface web), `b740218` (versão inicial)
