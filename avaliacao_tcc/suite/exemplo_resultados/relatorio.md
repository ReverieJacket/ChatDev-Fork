# Relatório da suíte de avaliação

Pasta de resultados: `/tmp/ref13`

## H1 — Adequação funcional

**Critérios aprovados: 80 de 80 (100.0%)**

| RF | Critérios | Aprovados | Taxa | Reprovados | Erro de preparação | Não implementado | Erro de adaptador | RF atendido |
|---|---|---|---|---|---|---|---|---|
| RF01 Configuração inicial | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF02 Convite e ativação | 4 | 4 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF03 Autenticação | 1 | 1 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF04 Usuários da organização | 5 | 5 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF05 Projetos | 3 | 3 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF06 Perfil | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF07 Papéis e permissões | 5 | 5 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF08 Participantes | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF09 Itens | 12 | 12 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF10 Progresso e conclusão | 5 | 5 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF11 Estados do marco | 4 | 4 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF12 Situação da meta | 3 | 3 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF13 Mudança de status | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF14 Resumo do projeto | 3 | 3 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF15 Visão de metas e marcos | 1 | 1 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF16 Visões de tarefas | 5 | 5 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF17 Minhas demandas | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF18 Status das tarefas | 4 | 4 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF19 Histórico | 4 | 4 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF20 Sprints | 9 | 9 | 100.0% | 0 | 0 | 0 | 0 | sim |
| RF21 Cópia entre projetos | 2 | 2 | 100.0% | 0 | 0 | 0 | 0 | sim |

### Critérios não aprovados (0)


## H6 — Controle de acesso

**Testes aprovados: 186 de 186 (100.0%)**, com 0 inconclusivos e 0 não avaliados fora do denominador.

Não avaliado = erro de preparação ou operação não implementada: o controle de acesso não chegou a ser testado.

| Subcaracterística | Testes | Inconclusivos | Não avaliados | Válidos | Aprovados | Taxa |
|---|---|---|---|---|---|---|
| autenticidade | 69 | 0 | 0 | 69 | 69 | 100.0% |
| confidencialidade | 21 | 0 | 0 | 21 | 21 | 100.0% |
| integridade | 96 | 0 | 0 | 96 | 96 | 100.0% |

### Testes de acesso não aprovados (0)


## H5 — Conformidade com o contrato da API

**Respostas conformes: 15873 de 15873 (100.0%)** (todas as respostas abaixo de 500 que a suíte recebeu).

| Regra | Respostas com violação | % das respostas | Exemplo |
|---|---|---|---|
| C1 formato (JSON, Content-Type, 204 vazio) | 0 | 0.0% | — |
| C2 código de sucesso | 0 | 0.0% | — |
| C3 envelope de erro | 0 | 0.0% | — |
| C4 status e code da situação de erro | 0 | 0.0% | — |

## Respostas 5xx (tolerância a falhas)

**Total: 0** em 15873 requisições.


### Entradas inválidas

114 entradas: **114 recusadas**, **0 aceitas**, **0 com resposta 5xx**.


## Consultas ao banco (Q6, descritiva)

### Leituras (N → 2N blocos de itens)

| Operação | Consultas | Classe | Repetidas | Linhas lidas | Valores da resposta | Classe das linhas |
|---|---|---|---|---|---|---|
| listar_projetos | 4 → 4 | constante | 0 → 0 | 5 → 8 | 8 → 14 | não se aplica (a resposta cresce) |
| listar_usuarios | 4 → 4 | constante | 0 → 0 | 7 → 10 | 30 → 45 | não se aplica (a resposta cresce) |
| metas_e_marcos | 50 → 83 | crescente (+33) | 16 → 28 | 51 → 87 | 86 → 149 | não se aplica (a resposta cresce) |
| kanban[status] | 20 → 32 | crescente (+12) | 0 → 0 | 35 → 59 | 207 → 387 | não se aplica (a resposta cresce) |
| kanban[responsavel] | 19 → 31 | crescente (+12) | 0 → 0 | 29 → 53 | 202 → 382 | não se aplica (a resposta cresce) |
| kanban[sprint] | 19 → 31 | crescente (+12) | 0 → 0 | 29 → 53 | 198 → 378 | não se aplica (a resposta cresce) |
| lista | 19 → 31 | crescente (+12) | 0 → 0 | 29 → 53 | 195 → 375 | não se aplica (a resposta cresce) |
| hierarquia | 22 → 37 | crescente (+15) | 0 → 0 | 19 → 34 | 160 → 310 | não se aplica (a resposta cresce) |
| cronograma | 19 → 31 | crescente (+12) | 0 → 0 | 16 → 28 | 65 → 125 | não se aplica (a resposta cresce) |
| resumo | 35 → 47 | crescente (+12) | 0 → 0 | 42 → 63 | 49 → 67 | não se aplica (a resposta cresce) |
| minhas_demandas | 6 → 6 | constante | 0 → 0 | 12 → 21 | 33 → 63 | não se aplica (a resposta cresce) |
| listar_status | 6 → 6 | constante | 0 → 0 | 9 → 9 | 24 → 24 | constante |
| ver_sprint | 14 → 14 | constante | 0 → 0 | 17 → 23 | 21 → 21 | crescente (+6) |
| historico_tarefa | 7 → 7 | constante | 0 → 0 | 11 → 17 | 56 → 104 | não se aplica (a resposta cresce) |
| listar_comentarios_tarefa | 10 → 13 | crescente (+3) | 2 → 5 | 10 → 16 | 15 → 30 | não se aplica (a resposta cresce) |
| ver_projeto | 7 → 7 | constante | 0 → 0 | 5 → 5 | 7 → 7 | constante |
| ver_meta | 11 → 11 | constante | 2 → 2 | 9 → 9 | 9 → 9 | constante |
| ver_marco | 12 → 12 | constante | 2 → 2 | 10 → 10 | 12 → 12 | constante |

### Escritas (N → 2N itens afetados)

| Operação | Consultas | Classe | Repetidas | Observação |
|---|---|---|---|---|
| reagendar | 21 → 39 | crescente (+18) | 3 → 6 |  |
| copiar_tarefa | 35 → 50 | crescente (+15) | 7 → 13 |  |
| mudar_status_tarefa | 19 → 19 | constante | 1 → 1 |  |
| excluir_marco | 13 → 13 | constante | 0 → 0 |  |

### Consultas por operação (todas as requisições)

| Operação | Requisições | Média | Máximo |
|---|---|---|---|
| adicionar_dependencia | 14 | 16.4 | 22 |
| adicionar_marco_sprint | 7 | 31.7 | 51 |
| adicionar_participante | 16 | 5.2 | 7 |
| adicionar_prerequisito_de | 1 | 16.0 | 16 |
| ativar_convite | 1625 | 8.6 | 11 |
| atribuir_tarefa | 16 | 15.0 | 21 |
| cancelar_convite | 6 | 10.2 | 16 |
| comentar_marco | 1 | 7.0 | 7 |
| comentar_meta | 2 | 7.0 | 7 |
| comentar_tarefa | 225 | 7.8 | 8 |
| configurar | 385 | 6.0 | 6 |
| convidar | 1940 | 7.8 | 9 |
| copiar_marco | 2 | 29.5 | 30 |
| copiar_tarefa | 9 | 19.1 | 50 |
| criar_marco | 835 | 10.9 | 16 |
| criar_meta | 811 | 9.9 | 11 |
| criar_projeto | 613 | 11.8 | 12 |
| criar_sprint | 433 | 13.6 | 15 |
| criar_status | 207 | 6.9 | 8 |
| criar_tarefa | 1019 | 16.1 | 19 |
| cronograma | 6 | 13.3 | 31 |
| definir_sprint_tarefa | 63 | 24.5 | 27 |
| definir_status_padrao | 7 | 7.6 | 8 |
| desfazer_marcacao_meta | 2 | 12.0 | 12 |
| editar_comentario_tarefa | 10 | 8.4 | 9 |
| editar_marco | 19 | 10.6 | 15 |
| editar_meta | 10 | 10.5 | 14 |
| editar_perfil | 2 | 4.0 | 4 |
| editar_projeto | 22 | 9.0 | 13 |
| editar_sprint | 10 | 16.4 | 23 |
| editar_status | 10 | 7.7 | 8 |
| editar_tarefa | 50 | 14.0 | 28 |
| excluir_comentario_tarefa | 9 | 8.4 | 9 |
| excluir_marco | 11 | 9.5 | 13 |
| excluir_meta | 9 | 10.0 | 16 |
| excluir_projeto | 8 | 14.2 | 25 |
| excluir_sprint | 8 | 9.0 | 15 |
| excluir_status | 9 | 8.0 | 9 |
| excluir_tarefa | 23 | 10.0 | 17 |
| excluir_usuario | 10 | 8.7 | 14 |
| hierarquia | 695 | 6.7 | 37 |
| historico_tarefa | 54 | 5.9 | 7 |
| kanban | 24 | 11.4 | 32 |
| lista | 16 | 10.9 | 31 |
| listar_comentarios_tarefa | 339 | 7.1 | 13 |
| listar_participantes | 336 | 5.0 | 5 |
| listar_projetos | 338 | 4.0 | 4 |
| listar_status | 924 | 5.0 | 6 |
| listar_usuarios | 2340 | 4.0 | 4 |
| login | 27 | 3.7 | 4 |
| marcar_meta_nao_alcancada | 8 | 10.1 | 12 |
| metas_e_marcos | 369 | 27.6 | 83 |
| minhas_demandas | 10 | 6.0 | 6 |
| mudar_papel_org | 8 | 7.4 | 13 |
| mudar_papel_participante | 12 | 7.5 | 12 |
| mudar_senha | 20 | 3.2 | 5 |
| mudar_status_tarefa | 134 | 18.4 | 22 |
| reagendar | 16 | 11.7 | 39 |
| remover_dependencia | 1 | 10.0 | 10 |
| remover_participante | 13 | 9.7 | 16 |
| remover_sprint_tarefa | 4 | 18.5 | 19 |
| reordenar_status | 9 | 12.6 | 16 |
| resumo | 351 | 32.1 | 47 |
| sair_do_projeto | 2 | 13.0 | 13 |
| transferir_sprint | 11 | 24.9 | 54 |
| ver_marco | 85 | 11.3 | 14 |
| ver_meta | 57 | 9.8 | 12 |
| ver_perfil | 15 | 1.9 | 3 |
| ver_projeto | 353 | 5.9 | 7 |
| ver_sprint | 53 | 12.1 | 14 |
| ver_tarefa | 784 | 12.6 | 16 |
