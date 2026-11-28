# Spec Driven Development com agentes

Material da apresentação sobre como usar IA no desenvolvimento, com foco em **Spec Driven Development (SDD)**: primeiro escrevemos e aprovamos *o quê* deve ser feito (a spec), depois *como* (o plano), e só então os agentes implementam, revisam e entregam.

O repositório tem duas partes:

| Pasta | O que é |
|---|---|
| [`orquestrador-sdd/`](orquestrador-sdd/) | O comando `/sdd` para o Claude Code: um orquestrador que leva uma demanda da pesquisa até a entrega, com agentes especializados e aprovação humana da spec e do plano. Inclui um painel web para acompanhar os documentos. |
| [`biblioteca/`](biblioteca/) | Um sistema pequeno de biblioteca (livros, membros, empréstimos) usado como exemplo: um sistema que já existe e onde desenvolvemos uma feature nova com o `/sdd`. |

## Pré-requisitos

- Python 3.11 ou mais novo (o projeto usa só a biblioteca padrão; não há `pip install`)
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview), no terminal ou no editor
- Git

## 1. Rodar o sistema de exemplo

```bash
cd biblioteca
python -m biblioteca servidor     # abre em http://localhost:8000
python -m unittest                # roda os testes
```

Na primeira execução ele cria um acervo de exemplo, com alguns empréstimos já atrasados. A data simulada no topo da tela permite "avançar no tempo" para ver atrasos acontecendo.

Mais detalhes em [`biblioteca/README.md`](biblioteca/README.md).

## 2. Instalar o `/sdd` no sistema de exemplo

O comando é um conjunto de arquivos na pasta `.claude/` do projeto onde você vai usá-lo.

**Windows (PowerShell):**
```powershell
cd orquestrador-sdd
.\instalar.ps1                    # instala em ..\biblioteca
```

**macOS / Linux:**
```bash
mkdir -p biblioteca/.claude
cp -r orquestrador-sdd/.claude/* biblioteca/.claude/
```

## 3. Desenvolver uma feature com o `/sdd`

Abra a pasta **`biblioteca`** como projeto no Claude Code (o comando só aparece em sessões iniciadas nessa pasta) e rode, por exemplo:

```
/sdd quero cobrar multa quando o livro for devolvido com atraso
```

O fluxo:

1. **Pesquisa**: um agente lê o código e levanta dúvidas de negócio.
2. **Clarificação**: você responde às dúvidas.
3. **Spec**: você aprova (ou ajusta) os requisitos, regras e critérios de aceitação.
4. **Plano**: você aprova as tarefas técnicas.
5. **Implementação** com testes primeiro, numa branch própria.
6. **Code review** independente, critério por critério.
7. **Entrega** com matriz de rastreabilidade; o commit só acontece com a sua confirmação.

O painel em http://localhost:8765 sobe sozinho e mostra os documentos de cada fase. Todos eles ficam em `biblioteca/specs/NNN-nome/`.

Outras ideias de feature para praticar: renovação de empréstimo, relatório de atrasados, limite de empréstimos por membro, fila de reservas.

## Exemplo de um ensaio

[`biblioteca/specs/001-multas-por-atraso/`](biblioteca/specs/001-multas-por-atraso/) mostra os documentos gerados num ensaio real: pesquisa, clarificação, spec aprovada e o plano. O plano foi cancelado no portão de aprovação, então não há código; é um bom exemplo de que os portões existem para isso.

Como funciona cada agente, quais modelos usam e as decisões de design estão em [`orquestrador-sdd/README.md`](orquestrador-sdd/README.md).
