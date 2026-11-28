# 📚 Biblioteca

Sistema simples (e didático) de empréstimo de livros, com interface web e linha de comando.
Só Python 3.11 — nenhuma dependência para instalar.

## O que já faz

- Cadastro, listagem e busca de **livros** (com nº de exemplares)
- Cadastro de **membros** (e-mail único)
- **Empréstimo** com prazo de 14 dias e **devolução**
- Lista de empréstimos ativos (geral ou por membro)
- Persistência em arquivo JSON
- Interface web com acervo, empréstimos (situação em dia / vence hoje / atrasado) e membros
- **Data simulada**: escolha outro "hoje" na tela para ver atrasos acontecerem

## Interface web

```bash
python -m biblioteca servidor           # http://localhost:8000
```

## Linha de comando

```bash
python -m biblioteca exemplo            # cria um acervo de exemplo em biblioteca.json
python -m biblioteca livro listar
python -m biblioteca livro buscar machado
python -m biblioteca emprestar 2 3      # livro 2 para o membro 3
python -m biblioteca emprestimos
python -m biblioteca devolver 1
python -m biblioteca --hoje 2026-12-25 emprestimos   # simula outra data
```

## Testes

```bash
python -m unittest
```
