# CDO: funções candidatas por RF

Candidatas = funções do app executadas pelas requisições de ação dos testes do RF, sem filtro. Cada uma deve ser confirmada ou descartada pela regra de dependência de poda (cabeçalho de `cdo.py`), e funções do RF não executadas devem ser acrescentadas a partir de `funcoes_do_app.csv`.

Funções do app no escopo: 175.

| RF | RF atendido | Candidatas |
|---|---|---|
| RF01 Configuração inicial | sim | 20 |
| RF02 Convite e ativação | sim | 23 |
| RF03 Autenticação | sim | 8 |
| RF04 Usuários da organização | não | 85 |
| RF05 Projetos | não | 43 |
| RF06 Perfil | sim | 14 |
| RF07 Papéis e permissões | não | 69 |
| RF08 Participantes | sim | 60 |
| RF09 Itens | não | 76 |
| RF10 Progresso e conclusão | não | 44 |
| RF11 Estados do marco | sim | 29 |
| RF12 Situação da meta | sim | 35 |
| RF13 Mudança de status | sim | 25 |
| RF14 Resumo do projeto | não | 41 |
| RF15 Visão de metas e marcos | sim | 21 |
| RF16 Visões de tarefas | não | 31 |
| RF17 Minhas demandas | não | 18 |
| RF18 Status das tarefas | não | 50 |
| RF19 Histórico | sim | 30 |
| RF20 Sprints | não | 54 |
| RF21 Cópia entre projetos | não | 13 |

Conferência com as regiões de função do coverage.py: as duas listas coincidem em todos os RFs.
