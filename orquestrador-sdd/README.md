# Orquestrador SDD (`/sdd`)

Um orquestrador de **Spec Driven Development** para o Claude Code. Recebe uma demanda em linguagem
natural e a conduz até a entrega, com aprovação humana nos pontos que importam.

```
/sdd quero que a biblioteca cobre multa por atraso na devolução
```

## O fluxo

```
 demanda
    │
    ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐ 🚦 ┌──────────────┐ 🚦
│ 1 Pesquisa   │──▶│ 1.5 Clarifica│──▶│ 2 Spec       │───▶│ 3 Plano      │───┐
│ pesquisador  │   │ (perguntas)  │   │ especificador│    │ planejador   │   │
└──────────────┘   └──────────────┘   └──────────────┘    └──────────────┘   │
                                                                             ▼
                   ┌──────────────┐ 🚦 ┌──────────────┐    ┌──────────────┐
                   │ 6 Entrega    │◀───│ 5 Review     │◀──▶│ 4 Implementa │
                   │ orquestrador │    │ revisor      │ ↺  │ implementador│
                   └──────────────┘    └──────────────┘    └──────────────┘
🚦 = portão de aprovação humana    ↺ = até 2 ciclos de correção
```

| Fase | Quem | Artefato | Ferramentas | Modelo |
|------|------|----------|-------------|--------|
| 1 Pesquisa | `sdd-pesquisador` | `01-pesquisa.md` | leitura + testes | sonnet (rápido) |
| 1.5 Clarificação | orquestrador | decisões em `00-status.md` | perguntas ao humano | — |
| 2 Spec 🚦 | `sdd-especificador` | `02-spec.md` | só escreve a spec | herda |
| 3 Plano 🚦 | `sdd-planejador` | `03-plano.md` | só escreve o plano | herda |
| 4 Implementação | `sdd-implementador` | código + `04-implementacao.md` | edição + testes (TDD) | herda |
| 5 Review | `sdd-revisor` | `05-review.md` | leitura + testes | opus (rigoroso) |
| 6 Entrega 🚦 | orquestrador | `06-entrega.md` + commit | git | — |

## Visualizador (somente leitura)

Um servidorzinho (Python puro) que mostra as demandas de `specs/` como um painel: pipeline com a
situação de cada fase, métricas (RFs, critérios, tarefas concluídas, veredito do review) e os
documentos renderizados — com os IDs de rastreabilidade (`RF-01`, `CA-03`, `T-02`, `R-01`) realçados
(passe o mouse para ver todas as ocorrências).

```bash
python .claude/skills/sdd/visualizador/servidor.py       # http://localhost:8765
```

O `/sdd` sobe o visualizador sozinho na Fase 0. Com **"seguir os agentes"** ligado, a página troca
para o documento que acabou de ser escrito — ótimo para projetar durante a demo.
**As aprovações continuam no Claude Code**; a página não altera nada.

## Decisões de design (bons pontos para a apresentação)

- **Orquestrador não executa, delega.** A skill `/sdd` roda na conversa principal e só coordena —
  é ela que pode falar com o humano (subagentes não podem).
- **Contexto limpo por fase.** Cada subagente começa do zero e recebe só os caminhos dos artefatos
  de que precisa. O revisor *não viu* a implementação acontecer — revisão independente de verdade.
- **Artefatos em disco, não na conversa.** `specs/NNN-slug/` vira a documentação da feature, vai
  para o commit e permite retomar (`/sdd continuar`). O visualizador só lê esses arquivos.
- **Menor privilégio.** Cada agente declara suas ferramentas e tem regras explícitas sobre quais
  arquivos pode alterar.
- **Modelo certo para cada fase.** Pesquisa num modelo rápido; review no mais rigoroso.
- **Rastreabilidade ponta a ponta.** `RF-xx` → `CA-xx` → `T-xx` → teste → achado `R-xx` → matriz na entrega.
- **Spec é a fonte da verdade.** Se o plano muda o *quê*, volta para a spec. Se o implementador
  descobre que a spec está errada, ele para e pergunta — não improvisa.

## Estrutura

```
.claude/
├── skills/sdd/
│   ├── SKILL.md            ← o orquestrador (/sdd)
│   ├── templates/          ← formato de cada artefato
│   └── visualizador/       ← painel web somente leitura (servidor.py + index.html)
│       ├── status.md  pesquisa.md  spec.md  plano.md
│       └── implementacao.md  review.md  entrega.md
├── agents/
│   ├── sdd-pesquisador.md
│   ├── sdd-especificador.md
│   ├── sdd-planejador.md
│   ├── sdd-implementador.md
│   └── sdd-revisor.md
└── settings.json           ← permissões pré-aprovadas (menos prompts na demo)
```

## Instalação

```powershell
.\instalar.ps1                        # no projeto de exemplo (..\biblioteca)
.\instalar.ps1 -Destino C:\outro\repo # em qualquer projeto
.\instalar.ps1 -Global                # para todos os projetos (~\.claude)
```

Depois abra o Claude Code **na pasta do projeto** e rode `/sdd <demanda>`.
Para retomar uma demanda interrompida: `/sdd continuar` (ou `/sdd continuar 001-multas`).

> `settings.json` traz permissões pensadas para o projeto `biblioteca` (rodar testes, git de
> leitura). Ajuste para outros projetos.
