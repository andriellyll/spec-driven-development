# 001-multas-por-atraso — Status

**Demanda original (literal):**
> quero criar uma feature no sistema para cobrar multa por atraso na devoluçao

**Criada em:** 2026-11-18 · **Branch de origem:** main · **Branch de trabalho:** sdd/001-multas-por-atraso

## Fases

| # | Fase | Situação | Atualizado em |
|---|------|----------|---------------|
| 1 | Pesquisa | ✅ concluída | 2026-11-18 |
| 1.5 | Clarificação | ✅ concluída | 2026-11-18 |
| 2 | Spec | 👍 aprovada | 2026-11-18 |
| 3 | Plano | ❌ cancelada | 2026-11-18 |
| 4 | Implementação | ⏳ pendente | |
| 5 | Code review | ⏳ pendente | |
| 6 | Entrega | ⏳ pendente | |

<!-- Situações: ⏳ pendente · 🔄 em andamento · ✅ concluída · 👍 aprovada · ❌ cancelada -->

## Decisões

| # | Pergunta | Resposta | Fase |
|---|----------|----------|------|
| 1 | Como calcular a multa? | R$ 1,00 por dia de atraso, sem teto | 1.5 |
| 2 | Controle de pagamento? | Só calcular e registrar; sem status pago/pendente nem bloqueio | 1.5 |
| 3 | Quando a multa existe? | Só na devolução, valor congelado no empréstimo | 1.5 |
| 4 | Carência? | Sem carência: cobra a partir do 1º dia de atraso | 1.5 |

## Histórico de aprovações

- 2026-11-18 — Spec (02-spec.md v1) aprovada pela solicitante.
- 2026-11-18 — Plano (03-plano.md) apresentado no portão 2; a solicitante escolheu **Cancelar**. Demanda encerrada sem implementação.
