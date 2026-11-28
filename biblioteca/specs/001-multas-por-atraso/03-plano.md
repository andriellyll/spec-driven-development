# Plano — Multa por atraso na devolução

**Spec:** `02-spec.md` (v1, aprovada) · **Status:** rascunho

## Abordagem técnica

A multa é calculada **uma única vez, em `Biblioteca.devolver`** (`biblioteca/servicos.py:105-113`),
e gravada como dois campos inteiros novos no `Emprestimo`: `dias_atraso` e `multa_centavos`. Isso
atende RN-05 (valor congelado): consultas posteriores apenas leem o que foi gravado, e mudar a
constante ou a data simulada não altera nada. O cálculo usa a data já obtida de
`self.relogio.hoje()` (RN-04): `dias = max(0, (hoje - data_prevista).days)` e
`multa = dias * MULTA_POR_DIA_CENTAVOS`. O `max(0, ...)` cobre RN-02 (devolução no prazo, antecipada
ou com data simulada anterior). A nova constante `MULTA_POR_DIA_CENTAVOS = 100` fica logo abaixo de
`PRAZO_EMPRESTIMO_DIAS` (`servicos.py:15`). A verificação "já foi devolvido" continua antes de
qualquer cálculo, então a segunda devolução falha com a mesma mensagem e não toca na multa (CA-10).

**Dinheiro em centavos inteiros** (RN-08): evita `float` e também `Decimal` (que não serializa em
`json.dumps`, `repositorio.py:41` / `web.py:154`). Os campos novos do modelo têm default `0`; como a
carga já faz `Emprestimo(**d)` (`repositorio.py:60-65`) e a gravação usa `asdict`, JSON antigo sem
os campos carrega com 0/0 (RF-08, RN-07) e os campos novos são gravados automaticamente — **não é
preciso alterar `repositorio.py`** (os campos não são datas, então não entram nas listas de
`repositorio.py:54`/`:62`). A compatibilidade é garantida por teste. Empréstimos ativos também
ficam com 0/0 (CA-08), pois só `devolver` preenche os campos. O modelo continua sem lógica.

**Nomes na API** (decisão delegada pela spec): no empréstimo, `"dias_atraso"` (int) e
`"multa_centavos"` (int), adicionados em `AppWeb._emprestimo` (`web.py:61-73`), que já é usado na
resposta de devolução, na criação e na listagem de `/api/estado` — RF-04 sai de um só lugar. Em
`/api/estado`, `"multa_por_dia_centavos": 100`, ao lado de `prazo_dias` (`web.py:46`). Nenhuma rota
nova; os erros continuam pelo mapeamento existente (404/422).

**Formatação** (apresentação, não regra): centavos viram `R$ 3,00` por um helper em cada interface,
sem separador de milhar (`R$ 365,00`, `R$ 1234,00`): `cli.py` ganha `_reais(centavos)`
(`f"R$ {centavos // 100},{centavos % 100:02d}"`), e `app.js` ganha `reais(centavos)` com a mesma
lógica (`Math.floor(c / 100)` + `String(c % 100).padStart(2, "0")`). Não usar
`Intl.NumberFormat`/`toLocaleString` com `currency`, que insere espaço não separável e separador de
milhar, divergindo da CLI e do texto dos critérios. O frontend só formata o que recebe da API; nunca
calcula dias nem multa (CA-17).

**Textos exatos** (decisão delegada pela spec):
- CLI, após a linha atual `Empréstimo #N devolvido em dd/mm/aaaa`, somente quando
  `multa_centavos > 0`: `Multa por atraso: R$ 3,00 (3 dias de atraso)`; singular
  `Multa por atraso: R$ 1,00 (1 dia de atraso)`.
- Tela, aviso após "Devolver", somente quando `multa_centavos > 0`:
  `“<título>” devolvido. Multa por atraso: R$ 3,00 (3 dias).`; singular `(1 dia).`. Sem multa,
  continua `“<título>” devolvido.`.
- Tela, lista com "mostrar devolvidos": na célula "Situação", após o selo atual
  `Devolvido dd/mm/aaaa`, um segundo selo `<span class="selo ruim">Multa R$ 3,00</span>` somente
  para empréstimos devolvidos com `multa_centavos > 0`. Não muda o cabeçalho da tabela nem o
  `colspan`, nem o CSS (reusa `.selo.ruim`, `estilo.css:101`).

**Testes:** seguem o estilo atual — `RelogioFixo` + `Repositorio()` em memória em
`tests/test_servicos.py`; servidor em porta 0 com `PUT /api/hoje` em `tests/test_web.py`; `main([...])`
com arquivo temporário em `tests/test_cli.py`. O helper `rodar` de `test_cli.py` fixa `--hoje
2026-03-10`; ele ganha um parâmetro nomeado `hoje="2026-03-10"` (mesmo comportamento para os testes
existentes) para permitir devolver em outra data. A tela não tem infraestrutura de teste JS (e não
pode ganhar dependências); CA-14 a CA-17 são verificados por roteiro manual em T-06, mais um teste
estático leve em `test_web.py` garantindo que `app.js` usa os campos da API.

## Arquivos
| Arquivo | Ação | O que muda |
|---------|------|------------|
| `biblioteca/modelos.py` | alterar | `Emprestimo` ganha `dias_atraso: int = 0` e `multa_centavos: int = 0` (após `data_devolucao`) |
| `biblioteca/servicos.py` | alterar | Constante `MULTA_POR_DIA_CENTAVOS = 100`; `devolver` calcula e grava dias de atraso e multa |
| `biblioteca/web.py` | alterar | Importa a constante; `estado()` expõe `multa_por_dia_centavos`; `_emprestimo` expõe `dias_atraso` e `multa_centavos` |
| `biblioteca/cli.py` | alterar | Helper `_reais`; comando `devolver` imprime a linha de multa quando houver |
| `biblioteca/web/app.js` | alterar | Helper `reais`; aviso de devolução com multa; selo de multa em devolvidos |
| `tests/test_servicos.py` | alterar | Nova classe `TestMultas` |
| `tests/test_repositorio.py` | alterar | Persistência da multa e carga de JSON antigo |
| `tests/test_web.py` | alterar | Campos novos em `/api/estado`, devolução e listagem; JSON antigo; teste estático de `app.js` |
| `tests/test_cli.py` | alterar | Parâmetro `hoje` em `rodar`; testes da linha de multa e do `exemplo` |
| `biblioteca/repositorio.py` | sem alteração | Já serializa via `asdict` e carrega via `Emprestimo(**d)`; coberto por teste em T-02 |

## Tarefas

- [ ] **T-01 — Modelo e regra de cálculo da multa na devolução**
  - Cobre: RF-01, RF-02 (em memória) · Verifica: CA-01, CA-02, CA-03, CA-04, CA-05, CA-07, CA-08, CA-09, CA-10
  - Testes primeiro (`tests/test_servicos.py`, nova classe `TestMultas(BaseBiblioteca)`; para fixar
    `data_prevista` use `self.relogio` = data do empréstimo e depois troque/avance o relógio, ou
    atribua `e.data_prevista` diretamente quando a data do empréstimo não importa):
    - `test_multa_por_dia_e_um_real` — `MULTA_POR_DIA_CENTAVOS == 100`
    - `test_devolucao_com_tres_dias_de_atraso` — prevista 10/11/2026, devolve em 13/11/2026 → `dias_atraso == 3`, `multa_centavos == 300` (CA-01)
    - `test_um_dia_de_atraso_sem_carencia` — devolve em 11/11/2026 → 1 / 100 (CA-02)
    - `test_devolucao_na_data_prevista_sem_multa` — devolve em 10/11/2026 → 0 / 0 (CA-03)
    - `test_devolucao_com_data_anterior_nao_gera_multa_negativa` — devolve em 01/11/2026 (inclusive antes de `data_emprestimo`) → 0 / 0 (CA-04)
    - `test_multa_sem_teto` — prevista 01/01/2026, devolve 01/01/2027 → 365 / 36500 (CA-05)
    - `test_multa_fica_congelada_apos_mudar_a_data` — após devolver com 300, avançar relógio 30 dias e reconsultar `repo.emprestimos[id]` → continua 3 / 300 (CA-07)
    - `test_emprestimo_ativo_atrasado_nao_tem_multa` — empréstimo ativo com relógio 20 dias após a prevista → 0 / 0 (CA-08)
    - `test_multa_nao_bloqueia_novo_emprestimo` — Ana devolve com multa 500; `emprestar` outro livro disponível para Ana não levanta exceção (CA-09)
    - `test_segunda_devolucao_falha_e_nao_altera_multa` — devolve com 300, avança relógio, segunda `devolver` levanta `RegraViolada` com mensagem exatamente `"Empréstimo N já foi devolvido."`; multa continua 300 e `data_devolucao` inalterada (CA-10)
  - Implementação: campos em `modelos.py`; constante e cálculo em `servicos.py::devolver` (calcular após a verificação de `ativo`, antes de `salvar`).
  - Pronto quando: os novos testes e os 25 existentes passam com `python -m unittest`.

- [ ] **T-02 — Persistência e compatibilidade com JSON antigo**
  - Cobre: RF-02, RF-08 · Verifica: CA-06, CA-21 (parte de dados)
  - Testes primeiro (`tests/test_repositorio.py`):
    - `test_multa_sobrevive_a_reabertura` — com arquivo temporário, empresta com relógio fixo, devolve 3 dias após a prevista, reabre `Repositorio(caminho)` → `dias_atraso == 3`, `multa_centavos == 300` (CA-06)
    - `test_json_antigo_sem_multa_carrega_com_zero` — grava à mão um JSON no formato atual (sem `dias_atraso`/`multa_centavos`) com um empréstimo devolvido 5 dias após a prevista; `Repositorio(caminho)` carrega sem erro e o empréstimo tem 0 / 0 (CA-21, RN-07)
  - Implementação: nenhuma esperada em `repositorio.py`; se algum teste falhar, ajustar `_emprestimo_de_dict`/`_emprestimo_para_dict` mantendo o formato existente.
  - Pronto quando: os dois testes passam e o JSON gravado contém as chaves `dias_atraso` e `multa_centavos`.

- [ ] **T-03 — API: multa no empréstimo e valor por dia no estado**
  - Cobre: RF-03, RF-04, RF-08 · Verifica: CA-07, CA-08, CA-11, CA-12, CA-13, CA-21 (API)
  - Testes primeiro (`tests/test_web.py`; hoje fixado em 2026-03-10 no `setUp`, empréstimo criado nessa data tem prevista 2026-03-24):
    - `test_estado_informa_multa_por_dia` — `GET /api/estado` → `multa_por_dia_centavos == 100` (CA-11)
    - `test_devolucao_com_atraso_retorna_multa` — cria livro, membro, empréstimo; `PUT /api/hoje` 2026-03-27; `POST /api/emprestimos/1/devolver` → 200, `dias_atraso == 3`, `multa_centavos == 300` (CA-12)
    - `test_listagem_mostra_multa_congelada` — após o caso anterior, `PUT /api/hoje` 2026-04-26 (30 dias depois); `GET /api/estado` → o empréstimo em `emprestimos` tem 3 / 300 (CA-13, CA-07)
    - `test_emprestimo_ativo_atrasado_tem_multa_zero_na_api` — empréstimo ativo, hoje 2026-04-10 → em `/api/estado` o empréstimo tem `dias_atraso == 0`, `multa_centavos == 0` (CA-08)
    - `test_json_antigo_aparece_sem_multa_na_api` — grava JSON antigo (sem campos de multa, empréstimo devolvido 5 dias após a prevista) em arquivo temporário, sobe `criar_servidor(Repositorio(caminho), porta=0)` próprio e `GET /api/estado` → 200, empréstimo com 0 / 0 (CA-21)
  - Implementação: em `web.py`, importar `MULTA_POR_DIA_CENTAVOS`; adicionar `"multa_por_dia_centavos"` em `estado()` logo após `"prazo_dias"`; adicionar `"dias_atraso": e.dias_atraso` e `"multa_centavos": e.multa_centavos` em `_emprestimo`, após `"ativo"`.
  - Pronto quando: testes novos e existentes de `test_web.py` passam.

- [ ] **T-04 — CLI: linha de multa no `devolver`**
  - Cobre: RF-07, RF-01 · Verifica: CA-18, CA-19, CA-20, CA-22
  - Testes primeiro (`tests/test_cli.py`; antes, mudar a assinatura para `def rodar(self, *args: str, hoje: str = "2026-03-10")`, usando `hoje` no `--hoje`):
    - `test_devolver_com_atraso_mostra_multa` — cadastra 4 livros e 1 membro, faz 4 empréstimos com `hoje="2026-10-27"` (prevista 10/11/2026), `rodar("devolver", "4", hoje="2026-11-13")` → código 0; saída contém `Empréstimo #4 devolvido em 13/11/2026` e a linha `Multa por atraso: R$ 3,00 (3 dias de atraso)` (CA-18)
    - `test_devolver_no_prazo_nao_mostra_multa` — devolve na data prevista → saída é exatamente `Empréstimo #N devolvido em dd/mm/aaaa\n`, sem "Multa" (CA-19)
    - `test_multa_de_um_dia_no_singular` — devolve 1 dia após a prevista → contém `Multa por atraso: R$ 1,00 (1 dia de atraso)` (CA-20)
    - `test_exemplo_com_atrasados_gera_multa_na_devolucao` — `rodar("exemplo", hoje="2026-11-18")` → código 0; `rodar("devolver", "1", hoje="2026-11-18")` (empréstimo de 20 dias atrás, prevista 6 dias atrás) → contém `Multa por atraso: R$ 6,00 (6 dias de atraso)` (CA-22)
  - Implementação: em `cli.py`, função `_reais(centavos: int) -> str`; no ramo `devolver`, depois do `print` atual, se `e.multa_centavos > 0` imprimir `f"Multa por atraso: {_reais(e.multa_centavos)} ({e.dias_atraso} {'dia' if e.dias_atraso == 1 else 'dias'} de atraso)"`. Não alterar `emprestimos` nem `exemplo`.
  - Pronto quando: testes novos e existentes de `test_cli.py` passam.

- [ ] **T-05 — Tela: aviso de multa ao devolver e selo de multa nos devolvidos**
  - Cobre: RF-05, RF-06 · Verifica: CA-14, CA-15, CA-16, CA-17
  - Testes primeiro (`tests/test_web.py`):
    - `test_app_js_exibe_multa_vinda_da_api` — `GET /app.js` → 200 e o conteúdo contém `multa_centavos`, `dias_atraso` e `Multa por atraso:` (guarda contra regressão; o comportamento visual é verificado em T-06)
  - Implementação em `biblioteca/web/app.js`:
    - Em "utilidades", `const reais = (centavos) => \`R$ ${Math.floor(centavos / 100)},${String(centavos % 100).padStart(2, "0")}\`;`
    - No clique de `data-devolver` (`app.js:171-176`): montar a mensagem `“${e.livro_titulo}” devolvido.` e, se `e.multa_centavos > 0`, acrescentar ` Multa por atraso: ${reais(e.multa_centavos)} (${e.dias_atraso} ${e.dias_atraso === 1 ? "dia" : "dias"}).`
    - Em `renderizarEmprestimos` (`app.js:112`): após o selo de situação, se `!e.ativo && e.multa_centavos > 0`, acrescentar ` <span class="selo ruim">Multa ${reais(e.multa_centavos)}</span>`.
    - Não alterar `situacao()` nem `renderizarIndicadores()` (fora do escopo). Nenhuma comparação de datas nova.
  - Pronto quando: o teste passa e `app.js` não contém nenhum cálculo de dias/multa (só leitura de `multa_centavos`/`dias_atraso`).

- [ ] **T-06 — Verificação manual da tela e regressão completa**
  - Cobre: RF-05, RF-06, RF-08 · Verifica: CA-14, CA-15, CA-16, CA-17, CA-21 (tela), CA-22 (tela)
  - Testes primeiro: n/a (roteiro manual; a suíte automatizada é executada ao final)
  - Roteiro:
    1. `python -m biblioteca --db <tmp>/demo.json --hoje 2026-11-18 exemplo`, depois `python -m biblioteca --db <tmp>/demo.json servidor`; no navegador, fixar a data simulada em 18/11/2026.
    2. Aba Empréstimos: devolver o empréstimo de "Dom Casmurro" (atrasado 6 dias) → aviso `“Dom Casmurro” devolvido. Multa por atraso: R$ 6,00 (6 dias).` (CA-14, CA-22)
    3. Devolver o de "Grande Sertão: Veredas" (em dia) → aviso `“Grande Sertão: Veredas” devolvido.` sem multa (CA-15)
    4. Marcar "mostrar devolvidos" → Dom Casmurro mostra selo `Multa R$ 6,00`; Grande Sertão não mostra selo de multa (CA-16)
    5. Mudar a data simulada para 30 dias depois → o selo continua `Multa R$ 6,00` (CA-07 na tela)
    6. Ler o diff de `app.js`: valores vêm de `multa_centavos`/`dias_atraso` da resposta (CA-17)
    7. Parar o servidor, editar `demo.json` removendo `dias_atraso`/`multa_centavos` de um empréstimo devolvido, subir de novo → página carrega e esse empréstimo não exibe multa (CA-21)
  - Pronto quando: roteiro sem divergências e `python -m unittest` passa por completo (25 antigos + novos).

## Matriz de cobertura
| Critério | Tarefa(s) | Teste(s) |
|----------|-----------|----------|
| CA-01 | T-01 | `test_devolucao_com_tres_dias_de_atraso` |
| CA-02 | T-01 | `test_um_dia_de_atraso_sem_carencia` |
| CA-03 | T-01 | `test_devolucao_na_data_prevista_sem_multa` |
| CA-04 | T-01 | `test_devolucao_com_data_anterior_nao_gera_multa_negativa` |
| CA-05 | T-01 | `test_multa_sem_teto` |
| CA-06 | T-02 | `test_multa_sobrevive_a_reabertura` |
| CA-07 | T-01, T-03, T-06 | `test_multa_fica_congelada_apos_mudar_a_data`, `test_listagem_mostra_multa_congelada`, roteiro passo 5 |
| CA-08 | T-01, T-03 | `test_emprestimo_ativo_atrasado_nao_tem_multa`, `test_emprestimo_ativo_atrasado_tem_multa_zero_na_api` |
| CA-09 | T-01 | `test_multa_nao_bloqueia_novo_emprestimo` |
| CA-10 | T-01 | `test_segunda_devolucao_falha_e_nao_altera_multa` |
| CA-11 | T-03 | `test_estado_informa_multa_por_dia` |
| CA-12 | T-03 | `test_devolucao_com_atraso_retorna_multa` |
| CA-13 | T-03 | `test_listagem_mostra_multa_congelada` |
| CA-14 | T-05, T-06 | `test_app_js_exibe_multa_vinda_da_api`, roteiro passo 2 |
| CA-15 | T-05, T-06 | roteiro passo 3 |
| CA-16 | T-05, T-06 | roteiro passo 4 |
| CA-17 | T-05, T-06 | `test_app_js_exibe_multa_vinda_da_api`, roteiro passo 6 |
| CA-18 | T-04 | `test_devolver_com_atraso_mostra_multa` |
| CA-19 | T-04 | `test_devolver_no_prazo_nao_mostra_multa` |
| CA-20 | T-04 | `test_multa_de_um_dia_no_singular` |
| CA-21 | T-02, T-03, T-06 | `test_json_antigo_sem_multa_carrega_com_zero`, `test_json_antigo_aparece_sem_multa_na_api`, roteiro passo 7 |
| CA-22 | T-04, T-06 | `test_exemplo_com_atrasados_gera_multa_na_devolucao`, roteiro passo 2 |

## Riscos técnicos
| Risco | Mitigação |
|-------|-----------|
| JSON antigo sem os campos novos quebrar a carga | Defaults `0` no dataclass + `Emprestimo(**d)`; testes de carga em T-02 e T-03 com arquivo no formato atual |
| Campos novos posicionados antes de campos sem default quebrarem o dataclass | Declarar `dias_atraso` e `multa_centavos` **depois** de `data_devolucao` (todos com default) |
| Formatação divergente entre CLI e tela (espaço não separável, separador de milhar do `Intl`) | Helpers manuais idênticos em `cli.py` e `app.js`, sem `Intl`/`locale` |
| Data simulada anterior à prevista gerar atraso negativo | `max(0, ...)` no serviço; CA-04 testado |
| Testes da CLI presos a `--hoje 2026-03-10` | Parâmetro nomeado `hoje` no helper `rodar`, com o mesmo default (testes existentes inalterados) |
| `test_exemplo_...` depender da data real | Sempre passar `hoje="2026-11-18"` em `exemplo` e `devolver` |
| Ausência de testes automatizados de JavaScript | Teste estático do conteúdo de `app.js` + roteiro manual T-06; mudança no JS mínima e localizada |
| Teste de `/api/estado` comparando o dicionário inteiro quebrar | Os testes atuais só verificam chaves específicas; campos novos são aditivos |

## Sugestões para a spec
<!-- Coisas que parecem necessárias mas não estão na spec. A pessoa decide. -->
- **Separador de milhar:** a spec define `R$ 3,00` (vírgula, duas casas) mas não diz como exibir
  valores a partir de R$ 1.000,00. O plano exibe sem separador (`R$ 1234,00`). Se a pessoa quiser
  `R$ 1.234,00`, basta ajustar os dois helpers de formatação.
- **Status da spec:** o cabeçalho de `02-spec.md` ainda diz "Status: rascunho", embora
  `00-status.md` registre a aprovação. Vale atualizar o cabeçalho.
