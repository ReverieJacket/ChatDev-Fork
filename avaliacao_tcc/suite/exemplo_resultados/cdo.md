# CDO: funções candidatas por RF

Candidatas = funções do app executadas pelas requisições de ação dos testes do RF, sem filtro. Cada uma deve ser confirmada ou descartada pela regra de dependência de poda (cabeçalho de `cdo.py`), e funções do RF não executadas devem ser acrescentadas a partir de `funcoes_do_app.csv`.

Funções do app no escopo: 131.

| RF | RF atendido | Candidatas |
|---|---|---|
| RF01 Configuração inicial | sim | 17 |
| RF02 Convite e ativação | sim | 23 |
| RF03 Autenticação | sim | 7 |
| RF04 Usuários da organização | sim | 70 |
| RF05 Projetos | sim | 27 |
| RF06 Perfil | sim | 12 |
| RF07 Papéis e permissões | sim | 72 |
| RF08 Participantes | sim | 48 |
| RF09 Itens | sim | 70 |
| RF10 Progresso e conclusão | sim | 35 |
| RF11 Estados do marco | sim | 23 |
| RF12 Situação da meta | sim | 24 |
| RF13 Mudança de status | sim | 23 |
| RF14 Resumo do projeto | sim | 33 |
| RF15 Visão de metas e marcos | sim | 16 |
| RF16 Visões de tarefas | sim | 34 |
| RF17 Minhas demandas | sim | 14 |
| RF18 Status das tarefas | sim | 44 |
| RF19 Histórico | sim | 30 |
| RF20 Sprints | sim | 47 |
| RF21 Cópia entre projetos | sim | 33 |

Conferência com as regiões de função do coverage.py: as duas listas coincidem em todos os RFs.
