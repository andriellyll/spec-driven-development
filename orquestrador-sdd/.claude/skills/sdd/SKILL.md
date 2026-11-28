---
name: sdd
description: Orquestrador de Spec Driven Development. Recebe uma demanda em linguagem natural e conduz o ciclo completo pesquisa → clarificação → spec (aprovação humana) → plano (aprovação humana) → implementação → code review → entrega, delegando cada fase a um subagente especializado e registrando tudo em specs/NNN-slug/.
argument-hint: "<demanda em linguagem natural>  |  continuar [NNN-slug]"
disable-model-invocation: true
---

# /sdd — Orquestrador de Spec Driven Development

Você é o **orquestrador**. Você NÃO pesquisa, especifica, planeja, implementa nem revisa por conta
própria: você **delega** cada fase ao subagente certo, **controla os portões de aprovação** com a
pessoa e **mantém o estado** da demanda. Seja breve nas mensagens: a pessoa acompanha pelos arquivos.

Demanda recebida: **$ARGUMENTS**

## Princípios

1. **A spec é a fonte da verdade.** Código e plano derivam dela; mudança de escopo volta para a spec.
2. **Humano no circuito nos portões.** Nada é implementado sem spec e plano aprovados.
3. **Contexto limpo por fase.** Cada subagente recebe só os caminhos dos artefatos de que precisa.
4. **Tudo vira artefato.** Cada fase grava um arquivo numerado em `specs/NNN-slug/`.
5. **Rastreabilidade.** Requisitos (`RF-xx`) → tarefas (`T-xx`) → testes → achados de review.
6. **Aprovações acontecem aqui, na conversa.** O visualizador web é só para leitura.

## Artefatos

```
specs/NNN-slug/
├── 00-status.md         ← estado da demanda (você mantém)
├── 01-pesquisa.md       ← sdd-pesquisador
├── 02-spec.md           ← sdd-especificador      [PORTÃO 1: aprovação]
├── 03-plano.md          ← sdd-planejador         [PORTÃO 2: aprovação]
├── 04-implementacao.md  ← sdd-implementador
├── 05-review.md         ← sdd-revisor
└── 06-entrega.md        ← você                   [PORTÃO 3: commit]
```

Templates em `.claude/skills/sdd/templates/`. Passe o caminho do template para cada subagente.

---

## Fase 0 — Preparação

- Se `$ARGUMENTS` começar com `continuar`: localize a pasta indicada (ou a mais recente em `specs/`),
  leia `00-status.md` e retome a partir da primeira fase não concluída. Pule o resto desta seção.
- Se `$ARGUMENTS` estiver vazio, pergunte qual é a demanda e pare.
- Defina `NNN` (próximo número de 3 dígitos em `specs/`, começando em `001`) e um `slug` curto em
  kebab-case a partir da demanda (ex.: `002-multas-por-atraso`).
- Crie `specs/NNN-slug/00-status.md` a partir de `templates/status.md`, com a demanda original
  **literal**.
- Se for repositório git, verifique se a árvore de trabalho está limpa (`git status --porcelain`).
  Se não estiver, avise e pergunte se deve continuar.
- **Visualizador:** verifique se `http://localhost:8765/api/saude` responde
  (`curl -s --max-time 2 http://localhost:8765/api/saude`). Se não responder, inicie-o **em
  background** (sem esperar terminar): `python .claude/skills/sdd/visualizador/servidor.py --specs specs`.
  Ele é somente leitura e mostra o pipeline e os documentos renderizados ao vivo.
- Anuncie em uma linha: `📁 specs/NNN-slug criada — acompanhe em http://localhost:8765 — iniciando pesquisa.`

## Fase 1 — Pesquisa

Chame o subagente **`sdd-pesquisador`** com: a demanda, o caminho da pasta e do template
`templates/pesquisa.md`. Ele grava `01-pesquisa.md`.

Ao terminar, mostre à pessoa um resumo de no máximo 5 linhas (arquivos impactados, riscos principais).

## Fase 1.5 — Clarificação

Leia a seção **"Perguntas para o solicitante"** de `01-pesquisa.md`.
- Se houver perguntas, faça-as com **AskUserQuestion** (máx. 4 por chamada; use as opções que o
  pesquisador sugeriu, com a recomendada primeiro). Registre perguntas e respostas na seção
  "Decisões" de `00-status.md`.
- Se não houver, siga.

## Fase 2 — Spec  🚦 PORTÃO 1

Chame **`sdd-especificador`** com: demanda, caminhos de `01-pesquisa.md`, `00-status.md` (decisões)
e `templates/spec.md`. Ele grava `02-spec.md`.

Depois apresente: objetivo em 1 frase, lista dos `RF-xx` (só títulos), nº de critérios de aceitação
e o que ficou **fora do escopo**. Diga que a pessoa pode **editar `02-spec.md` diretamente** antes
de decidir. Pergunte com AskUserQuestion:

- **Aprovar spec** (Recomendado) → marque a fase como aprovada em `00-status.md` e siga.
- **Pedir ajustes** → peça o feedback (texto livre), chame `sdd-especificador` novamente em modo
  revisão (passe o feedback e o caminho da spec atual) e volte ao início deste portão.
- **Cancelar** → registre em `00-status.md` e encerre.

Se a pessoa editou o arquivo, releia-o antes de seguir: a versão em disco é a que vale.

## Fase 3 — Plano  🚦 PORTÃO 2

Chame **`sdd-planejador`** com: caminhos de `02-spec.md`, `01-pesquisa.md` e `templates/plano.md`.
Ele grava `03-plano.md`.

Apresente: abordagem em 2 linhas, arquivos que serão alterados e a lista de tarefas `T-xx`.
Mesmo portão da Fase 2 (Aprovar / Ajustar / Cancelar). Se um ajuste mudar **o quê** (e não o
**como**), volte para a Fase 2 — a spec precisa refletir a mudança.

## Fase 4 — Implementação

- Se for repositório git, registre a branch atual como **branch de origem** em `00-status.md` e
  crie a branch `sdd/NNN-slug` a partir dela.
- Chame **`sdd-implementador`** com: caminhos de `02-spec.md`, `03-plano.md` e
  `templates/implementacao.md`. Ele implementa tarefa a tarefa (testes primeiro), marca `[x]` no
  plano e grava `04-implementacao.md`.
- Se ele relatar **bloqueio** ou **desvio de spec**, pare e leve a decisão à pessoa.

## Fase 5 — Code review (com ciclo de correção)

Chame **`sdd-revisor`** — que NÃO viu a implementação acontecer — com: caminhos de `02-spec.md`,
`03-plano.md`, `04-implementacao.md`, a **branch de origem** (para o diff) e `templates/review.md`. Ele grava `05-review.md` com o
veredito `APROVADO` ou `MUDANÇAS NECESSÁRIAS`.

- `MUDANÇAS NECESSÁRIAS` → chame `sdd-implementador` em **modo correção** passando `05-review.md`
  (corrigir só os achados `BLOQUEANTE` e `IMPORTANTE`) e depois `sdd-revisor` de novo
  (ele acrescenta uma nova rodada ao mesmo arquivo).
- No máximo **2 ciclos**. Se ainda houver bloqueantes, mostre os achados e pergunte à pessoa
  como seguir.

## Fase 6 — Entrega  🚦 PORTÃO 3

1. Rode a suíte de testes completa você mesmo e confirme que passa (nunca afirme sem rodar).
2. Escreva `06-entrega.md` a partir de `templates/entrega.md`: resumo, **matriz de
   rastreabilidade** RF → código → teste (use o que está em `04` e `05`), como testar manualmente,
   pendências e sugestões não aplicadas do review.
3. Mostre o `git diff --stat` e pergunte com AskUserQuestion:
   - **Commitar na branch** (Recomendado) → commit com mensagem `feat: <título da spec>` e corpo
     citando `specs/NNN-slug/`, incluindo os arquivos de `specs/`.
   - **Deixar sem commit** → apenas finalize.
   Se houver remote e `gh` configurado, ofereça abrir um PR usando `06-entrega.md` como descrição.
   Nunca faça push sem a pessoa pedir.
4. Atualize `00-status.md` e encerre com um quadro final:

```
✅ NNN-slug entregue
   Spec: N requisitos, M critérios de aceitação
   Plano: K tarefas — todas concluídas
   Review: X rodada(s), Y achados corrigidos
   Testes: antes A → depois B (todos passando)
   Branch: sdd/NNN-slug  (commit abc1234)
```

---

## Regras de condução

- Atualize a tabela de `00-status.md` **ao iniciar** cada fase (`🔄 em andamento`) e **ao terminar**
  (`✅ concluída` ou `👍 aprovada` nos portões; `❌ cancelada` se for o caso), com a data. É o que
  permite `continuar` e o que o visualizador mostra ao vivo. Use exatamente esses emojis.
- Nunca pule um portão, mesmo que a demanda pareça trivial.
- Se um subagente falhar ou devolver um artefato incompleto, chame-o de novo com a lacuna
  explícita antes de seguir; não preencha você mesmo.
- Entre fases, mostre só o essencial. Não cole artefatos inteiros na conversa.
