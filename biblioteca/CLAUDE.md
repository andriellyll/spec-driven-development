# Biblioteca — guia para agentes

Sistema de empréstimo de livros em **Python 3.11, apenas biblioteca padrão** (sem dependências externas).

## Comandos

- **Interface web (principal):** `python -m biblioteca servidor` → http://localhost:8000
  (se a base estiver vazia, cria um acervo de exemplo)
- Rodar testes: `python -m unittest` (a partir da raiz do repositório)
- Rodar a CLI: `python -m biblioteca --help`
- Dados de exemplo: `python -m biblioteca --db demo.json exemplo`
- Simular uma data: `python -m biblioteca --hoje 2026-12-01 emprestimos`

## Arquitetura (camadas)

| Arquivo | Responsabilidade |
|---|---|
| `biblioteca/modelos.py` | Dataclasses do domínio (`Livro`, `Membro`, `Emprestimo`). Sem lógica de negócio. |
| `biblioteca/servicos.py` | **Todas as regras de negócio** (classe `Biblioteca`). |
| `biblioteca/repositorio.py` | Persistência em um único JSON. Campos novos precisam de serialização aqui. |
| `biblioteca/relogio.py` | Abstração de "hoje". Serviços **nunca** chamam `date.today()`. |
| `biblioteca/erros.py` | Exceções de domínio (`NaoEncontrado`, `DadosInvalidos`, `RegraViolada`). |
| `biblioteca/web.py` | API JSON (`/api/...`) + arquivos estáticos. Só traduz HTTP → serviços. Sem regras. |
| `biblioteca/web/` | Frontend: `index.html`, `estilo.css`, `app.js` (JavaScript puro, sem build). |
| `biblioteca/cli.py` | Só traduz argumentos → serviços e formata saída. Sem regras. |

## Convenções

- Código, nomes e mensagens em **português** (sem abreviações).
- Regra violada → levantar uma exceção de `erros.py`; a CLI imprime `Erro: ...` e retorna código 1.
- Datas exibidas como `dd/mm/aaaa`; persistidas em ISO (`aaaa-mm-dd`).
- Constantes de regra (prazos, limites, valores) ficam no topo de `servicos.py`.
- **A web é a interface principal**: toda feature visível ao usuário deve aparecer na API (`web.py`)
  e na tela (`web/`). A CLI recebe a feature quando fizer sentido para uso em terminal.
- Erros na API: `NaoEncontrado` → 404, demais `ErroBiblioteca` → 422, sempre `{"erro": "mensagem"}`.
- O frontend não calcula regras de negócio: valores (prazos, multas, limites…) vêm da API.
- Toda regra nova precisa de teste em `tests/test_servicos.py`; toda rota nova, em `tests/test_web.py`;
  todo comando novo, em `tests/test_cli.py`.
- Testes usam `Repositorio()` em memória e `RelogioFixo` — nunca dependem da data real.
- Compatibilidade: arquivos JSON antigos (sem campos novos) devem continuar carregando.
