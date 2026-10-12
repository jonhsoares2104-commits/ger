# GER · Gerenciador de Tarefas

App desktop de tarefas feito em **Python + tkinter** (sem dependências externas), com tema escuro, prioridades, categorias, prazos e salvamento automático.

## Recursos

- **Painel** com total, pendentes, concluídas, atrasadas e barra de progresso
- **Prioridade** (Alta / Média / Baixa), **categoria** livre e **prazo** (com atalhos Hoje / Amanhã / +7 dias)
- **Destaques visuais**: atrasadas em vermelho, prioridade alta em negrito, concluídas riscadas
- **Busca** por título/categoria, **filtros** (status e categoria) e **ordenação** (prazo, prioridade, recentes, A-Z)
- **Persistência** automática em `tarefas.json` (gravação atômica; arquivo corrompido vira `.bak`)
- **Desfazer** remoções (tarefa removida ou "limpar concluídas")
- Menu de contexto (botão direito) e atalhos de teclado

## Como executar

Requer Python 3.10+ (no Windows o tkinter já vem junto).

```bash
python ger.py
```

## Atalhos

| Atalho | Ação |
|---|---|
| `Ctrl+N` | Nova tarefa |
| `Ctrl+F` | Buscar |
| `Enter` / duplo clique | Editar tarefa selecionada |
| `Espaço` | Concluir / reabrir |
| `Delete` | Remover |
| `Ctrl+Z` | Desfazer remoção |
| `Esc` | Limpar busca |

## Testes

```bash
python -m unittest -v
```

## Estrutura

```
ger.py        # modelo (Tarefa), armazenamento (Repositorio), filtros e interface (App)
test_ger.py   # testes da lógica: datas, persistência, filtros e ordenação
```

A lógica (modelo, JSON, filtros) é separada da interface, o que facilita testar e trocar a interface depois (por exemplo, por uma API FastAPI).

## Ideias para o futuro

- Tarefas recorrentes e lembretes
- Exportar para CSV/Excel
- Tema claro
- API REST (FastAPI) reaproveitando `Tarefa` e `Repositorio`
