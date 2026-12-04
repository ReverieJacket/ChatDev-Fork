# CDO: funções candidatas por RF

Candidatas = funções do app executadas pelas requisições de ação dos testes do RF, sem filtro. Cada uma deve ser confirmada ou descartada pela regra de dependência de poda (cabeçalho de `cdo.py`), e funções do RF não executadas devem ser acrescentadas a partir de `funcoes_do_app.csv`.

Funções do app no escopo: 187.

| RF | RF atendido | Candidatas |
|---|---|---|
| RF01 Configuração inicial | sim | 16 |
| RF02 Convite e ativação | não | 19 |
| RF03 Autenticação | não | 4 |
| RF04 Usuários da organização | não | 82 |
| RF05 Projetos | não | 20 |
| RF06 Perfil | não | 9 |
| RF07 Papéis e permissões | não | 72 |
| RF08 Participantes | sim | 51 |
| RF09 Itens | não | 73 |
| RF10 Progresso e conclusão | sim | 49 |
| RF11 Estados do marco | sim | 25 |
| RF12 Situação da meta | sim | 28 |
| RF13 Mudança de status | não | 20 |
| RF14 Resumo do projeto | não | 32 |
| RF15 Visão de metas e marcos | sim | 18 |
| RF16 Visões de tarefas | não | 20 |
| RF17 Minhas demandas | sim | 14 |
| RF18 Status das tarefas | não | 53 |
| RF19 Histórico | não | 28 |
| RF20 Sprints | não | 57 |
| RF21 Cópia entre projetos | não | 10 |

Conferência com as regiões de função do coverage.py: as duas listas coincidem em todos os RFs.
