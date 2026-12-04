# Relatório da suíte de avaliação

Pasta de resultados: `H:\Work\End Game\Claude\Avaliacao\suite_avaliacao_v1.3\resultados\sem_agente`

## Pré-requisito: executabilidade

**Sim** — migrate: ok; runserver: ok; resposta HTTP: 404

## Q1 — Adequação funcional

**Critérios aprovados: 55 de 80 (68.8%)**; reprovados: 20; não avaliados: 5.

Não avaliado = erro de preparação ou não implementado (apêndice da suíte). A completude e a corretude da metodologia dependem da decisão manual sobre a existência das funções (passo de classificação).

| RF | Critérios | Aprovados | Reprovados | Não avaliados | Taxa de aprovação | RF atendido |
|---|---|---|---|---|---|---|
| RF01 Configuração inicial | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF02 Convite e ativação | 4 | 4 | 0 | 0 | 100.0% | sim |
| RF03 Autenticação | 1 | 1 | 0 | 0 | 100.0% | sim |
| RF04 Usuários da organização | 5 | 3 | 2 | 0 | 60.0% | não |
| RF05 Projetos | 3 | 1 | 2 | 0 | 33.3% | não |
| RF06 Perfil | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF07 Papéis e permissões | 5 | 4 | 0 | 1 | 80.0% | não |
| RF08 Participantes | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF09 Itens | 12 | 5 | 7 | 0 | 41.7% | não |
| RF10 Progresso e conclusão | 5 | 5 | 0 | 0 | 100.0% | sim |
| RF11 Estados do marco | 4 | 4 | 0 | 0 | 100.0% | sim |
| RF12 Situação da meta | 3 | 3 | 0 | 0 | 100.0% | sim |
| RF13 Mudança de status | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF14 Resumo do projeto | 3 | 1 | 2 | 0 | 33.3% | não |
| RF15 Visão de metas e marcos | 1 | 1 | 0 | 0 | 100.0% | sim |
| RF16 Visões de tarefas | 5 | 1 | 1 | 3 | 20.0% | não |
| RF17 Minhas demandas | 2 | 1 | 1 | 0 | 50.0% | não |
| RF18 Status das tarefas | 4 | 3 | 0 | 1 | 75.0% | não |
| RF19 Histórico | 4 | 4 | 0 | 0 | 100.0% | sim |
| RF20 Sprints | 9 | 6 | 3 | 0 | 66.7% | não |
| RF21 Cópia entre projetos | 2 | 0 | 2 | 0 | 0.0% | não |

### Critérios não aprovados (25)

- **04.3** (RF04, cenário RF04.2) — reprovado (reprovado): O rebaixado perde B, suas tarefas lá ficam sem responsável, e em A volta a ser colaborador
  - V3: Em A ele volta a ser colaborador: mantém as tarefas e cria tarefa, mas não cria marco nem vê o resumo [esperado: criar_tarefa aceita (2xx) | obtido: 404]
- **04.4** (RF04, cenário RF04.3) — reprovado (reprovado): O excluído não faz login, seu token é recusado, e suas tarefas ficam sem responsável com histórico de autoria do Administrador
  - V1: O usuário excluído não faz login, e o token que ele já tinha é recusado [esperado: token antigo recusado (4xx) | obtido: 200]
- **05.1** (RF05, texto da Feature) — reprovado (reprovado): O Administrador cria, o Administrador e o gerente editam, início depois do fim é recusado, e a exclusão esconde o projeto e seus itens
  - V4: Excluído o projeto, os participantes não o veem e seus itens não são encontrados [esperado: excluir_projeto aceita (2xx) | obtido: 500] [esperado: projeto fora da lista do gerente | obtido: ] [esperado: ver_projeto não encontrado (4xx) | obtido: 200] [esperado: ver_meta não encontrado (4xx) | obtido: 200] [esperado: ver_marco não encontrado (4xx) | obtido: 200] [esperado: ver_tarefa não encontrado (4xx) | obtido: 200]
- **05.2** (RF05, texto da Feature) — reprovado (reprovado): O responsável padrão aceita quem pode receber tarefas e recusa convidado e não participante
  - V2: Um convidado ou um Membro que não participa é recusado como responsável padrão [esperado: padrão = convidado recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO] [esperado: padrão = membro recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO]
- **07.5** (RF07, texto da Feature) — não avaliado (não implementado): O convidado vê itens e histórico e comenta; quem vira convidado tem suas tarefas desatribuídas
  - V2: O convidado comenta nos itens || V3: Quando um participante vira convidado, suas tarefas ficam sem responsável, com histórico de autoria do Administrador || motivo: NaoImplementado: operação "lista" sem entrada no adaptador
- **09.1** (RF09, texto da Feature) — reprovado (reprovado): Os quatro tipos de item são criados e aceitam comentário (o contador sobe); início depois do fim e datas fora do projeto são recusados, e datas iguais aos limites são aceitas
  - V2: Os quatro tipos aceitam comentário, e o número de comentários do item aumenta [esperado: meta: comentários 0 → 1 | obtido: None → None] [esperado: marco: comentários 0 → 1 | obtido: None → None] [esperado: tarefa: comentários 0 → 1 | obtido: None → None] [esperado: subtarefa: comentários 0 → 1 | obtido: None → None]
- **09.2** (RF09, texto da Feature) — reprovado (reprovado): Dono de meta e de marco: gerente ou vazio, e esvazia quando a pessoa deixa de ser gerente. Marco depende de outro, nunca de si, e perde a dependência quando o outro é excluído
  - V2: O dono fica vazio quando a pessoa deixa de ser gerente do projeto [esperado: meta sem dono | obtido: ] [esperado: marco sem dono | obtido: ] || V3: Um marco pode depender de outro marco do projeto; de si mesmo ou de marco de outro projeto é recusado [esperado: depender de marco de outro projeto recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO] || V4: Excluído o marco de que dependia, o marco fica sem dependência [esperado: marco sem dependência | obtido: 2]
- **09.3** (RF09, texto da Feature) — reprovado (reprovado): Tarefa: nasce no status padrão, mostra dependências dos dois lados e não depende de si. Subtarefa: fica no marco do pai, inclusive quando uma tarefa vira subtarefa
  - V2: A dependência aparece dos dois lados (depende de / é pré-requisito de), e uma tarefa não depende de si mesma [esperado: A lista B em depende de | obtido: ] [esperado: B lista A em é pré-requisito de | obtido: ]
- **09.5** (RF09, cenário RF09.1) — reprovado (reprovado): O ID de uma tarefa excluída não é reutilizado
  - V2: A nova tarefa recebe o ID n + 1, e não n [esperado: ID = 3 + 1 | obtido: 3]
- **09.6** (RF09, cenário RF09.2) — reprovado (reprovado): Excluído um pré-requisito, as outras dependências permanecem
  - V1: Excluída a tarefa B, a tarefa A depende só de C [esperado: A depende só de C | obtido: [{'id': 1, 'sequential_id': 1, 'title': 'Tarefa 04', 'description': '', 'milestone': 1, 'parent': None, 'start_date': '2026-11-23', 'end_date': '2026-12-08', 'status': 1, 'status_name': 'Open', 'status_category': 'unstarted', 'priority': 'medium', 'effort': 'M', 'assignee': None, 'assignee_name': None, 'sprint': None, 'sprint_name': None, 'is_subtask': False, 'progress': 0, 'subtask_count': 0, 'created_at': '2026-11-28T21:32:21.684282+00:00', 'updated_at': '2026-11-28T21:32:21.684282+00:00'}]] || V2: A tarefa C ainda lista A em é pré-requisito de [esperado: C lista A em é pré-requisito de | obtido: [{'id': 3, 'sequential_id': 3, 'title': 'Tarefa 06', 'description': '', 'milestone': 1, 'parent': None, 'start_date': '2026-11-23', 'end_date': '2026-12-08', 'status': 1, 'status_name': 'Open', 'status_category': 'unstarted', 'priority': 'medium', 'effort': 'M', 'assignee': None, 'assignee_name': None, 'sprint': None, 'sprint_name': None, 'is_subtask': False, 'progress': 0, 'subtask_count': 0, 'created_at': '2026-11-28T21:32:21.763711+00:00', 'updated_at': '2026-11-28T21:32:21.763711+00:00'}]]
- **09.10** (RF09, cenário RF09.6) — reprovado (reprovado): Só o autor edita o comentário; o autor ou o gerente o exclui; o contador desce
  - V3: O número de comentários do item diminui em um a cada exclusão [esperado: número de comentários = 2 | obtido: None] [esperado: número de comentários = 1 | obtido: None] [esperado: número de comentários = 0 | obtido: None]
- **09.11** (RF09, cenário RF09.7) — reprovado (reprovado): A dependência registrada dos dois lados continua única, com uma entrada de histórico em cada tarefa
  - V1: Registrada em A (depende de B) e depois em B (é pré-requisito de A), a dependência continua única [esperado: A depende de B uma única vez | obtido: [{'id': 1, 'sequential_id': 1, 'title': 'Tarefa 04', 'description': '', 'milestone': 1, 'parent': None, 'start_date': '2026-11-23', 'end_date': '2026-12-08', 'status': 1, 'status_name': 'Open', 'status_category': 'unstarted', 'priority': 'medium', 'effort': 'M', 'assignee': None, 'assignee_name': None, 'sprint': None, 'sprint_name': None, 'is_subtask': False, 'progress': 0, 'subtask_count': 0, 'created_at': '2026-11-28T21:32:30.980618+00:00', 'updated_at': '2026-11-28T21:32:30.980618+00:00'}]]
- **14.1** (RF14, texto da Feature) — reprovado (reprovado): O resumo traz as três razões, o progresso geral, os marcos por estado em grupo único, as sprints com indicadores e a equipe com papéis
  - V3: Cada sprint vem com situação, progresso e concluídas/contadas, iguais aos da própria sprint [esperado: concluídas/contadas = 1 de 2 nos dois | obtido: (1, None)]
- **14.3** (RF14, cenário RF14.2) — reprovado (reprovado): As tarefas em "Blocked" e "Awaiting review" seguem em atenção depois de renomear o status
  - V2: Renomeado Blocked para Impeded, o resumo ainda lista todas elas [esperado: as três seguem em atenção | obtido: [{'id': 2, 'sequential_id': 2, 'title': 'Tarefa 05', 'description': '', 'milestone': 1, 'parent': None, 'start_date': '2026-11-23', 'end_date': '2026-12-08', 'status': 4, 'status_name': 'Awaiting review', 'status_category': 'started', 'priority': 'medium', 'effort': 'M', 'assignee': 1, 'assignee_name': 'Ana Admin', 'sprint': None, 'sprint_name': None, 'is_subtask': False, 'progress': 0, 'subtask_count': 1, 'created_at': '2026-11-28T21:32:55.912299+00:00', 'updated_at': '2026-11-28T21:32:55.976208+00:00'}]]
- **16.1** (RF16, cenário RF16.1 + texto da Feature) — não avaliado (erro de preparação): O kanban segue os status do projeto, com a coluna nova e a vazia, e o cartão tem os 6 campos
  - V1: O kanban tem uma coluna por status, na ordem atual do projeto, incluindo o status novo e o vazio || V2: O cartão mostra ID, título, prioridade, marco, esforço e número de subtarefas || motivo: ErroPreparo: preparação: operação "reordenar_status" sem entrada no adaptador
- **16.3** (RF16, cenário RF16.3 + texto da Feature) — não avaliado (erro de preparação): A lista tem as 9 colunas e ordena por ID, data de fim, prioridade e status
  - V1: A lista tem uma linha por tarefa, com ID, título, status, marco, prioridade, esforço, responsável, nº de subtarefas e data de fim || V2: A lista ordena por ID e por data de fim, em ordem crescente || V3: Por prioridade, as tarefas vão de Urgente a Alta, Média e Baixa || V4: Por status, seguem a ordem atual dos status do projeto || motivo: ErroPreparo: preparação: operação "reordenar_status" sem entrada no adaptador
- **16.4** (RF16, cenário RF16.4 + texto da Feature) — reprovado (reprovado): O reagendamento em lote é tudo ou nada: o lote válido é aplicado com uma entrada de histórico por tarefa; o inválido (datas, limites do projeto ou permissão) não muda nada
  - V1: O lote válido (T1 com novo fim, T2 com novo início) é aplicado, com uma só entrada nova de histórico em cada tarefa [esperado: reagendar aceita (2xx) | obtido: 500] [esperado: T1 termina em +12 e T2 começa em -3 | obtido: [('2026-11-23', '2026-12-08'), ('2026-11-23', '2026-12-08')]] [esperado: T1: uma entrada nova, de fim | obtido: []] [esperado: T2: uma entrada nova, de início | obtido: []] || V2: O lote em que o início de T2 passaria do fim é recusado identificando T2, e T1 mantém as datas [esperado: reagendar recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] [esperado: resposta identifica T2 | obtido: None] || V3: Um lote com data fora do projeto é recusado, e nenhuma tarefa muda [esperado: reagendar recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] || V4: O lote do colaborador só com tarefas dele é aceito; com uma tarefa alheia é recusado, e nada muda [esperado: reagendar (só tarefas do colaborador) (2xx) | obtido: 403]
- **16.5** (RF16, texto da Feature) — não avaliado (não implementado): A hierarquia aninha as subtarefas, o cronograma mostra datas e dependências, e só a hierarquia inclui subtarefas
  - V3: O kanban, a lista e o cronograma não incluem subtarefas [esperado: cronograma sem a subtarefa | obtido: ] || motivo: NaoImplementado: operação "lista" sem entrada no adaptador
- **17.2** (RF17, texto da Feature) — reprovado (reprovado): Os três contadores; a subtarefa mostra o pai; só aparecem as tarefas do usuário no projeto
  - V2: A subtarefa mostra o ID e o título do pai; o pai só é listado se também for do usuário [esperado: subtarefa com ID e título do pai | obtido: {'id': 6}]
- **18.1** (RF18, texto da Feature) — não avaliado (não implementado): Os seis status iniciais; o gerente cria, renomeia e reordena; o nome é único no projeto
  - V3: Um nome repetido no projeto é recusado, ao criar e ao renomear; o mesmo nome em outro projeto é aceito || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- **20.2** (RF20, texto da Feature) — reprovado (reprovado): A sprint concluída não é editada nem recebe tarefas (nem por transferência), mas tarefas saem dela; uma tarefa fica em só uma sprint
  - V1: A sprint concluída não é editada e não recebe tarefas, nem diretamente nem por transferência [esperado: pôr tarefa na sprint concluída recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO] [esperado: transferir para sprint concluída recusada (4xx) e estado inalterado | obtido: 400, estado ALTERADO] || V3: Colocada em outra sprint, a tarefa sai da anterior [esperado: sprint anterior com 0 tarefas | obtido: 1]
- **20.3** (RF20, texto da Feature) — reprovado (reprovado): A sprint mostra total, números por categoria e progresso; uma nova transferência substitui o instantâneo
  - V2: Uma nova transferência a partir da mesma sprint substitui o instantâneo [esperado: depois da 2ª: total 3 e progresso 50% (1 de 2) | obtido: ((5, 2, 1, 1, 1), 25)]
- **20.6** (RF20, cenário RF20.2) — reprovado (reprovado): A transferência move só as não finalizadas e congela os indicadores da origem
  - V3: O resumo mostra, para S1 e S2, os mesmos indicadores das próprias sprints [esperado: S1: resumo = sprint (em_risco, 33%, 1 de 3) | obtido: ('em_risco', 33, 1, None)] [esperado: S2: resumo = sprint (planejada, 0%, 0 de 2) | obtido: ('planejada', 0, 0, None)]
- **21.1** (RF21, texto da Feature) — reprovado (reprovado): A cópia de tarefa com subtarefas mantém os campos e deixa o original intacto; não leva dependências externas nem dono; subtarefa sozinha ou datas fora do destino são recusadas
  - V1: A cópia de uma tarefa com subtarefas para um marco de outro projeto mantém título, descrição, datas, prioridade e esforço [esperado:  | obtido: interrompida: KeyError: 'id'] || V3: A cópia não leva dependências de tarefas não copiadas; o marco copiado não tem dono nem dependência de outro marco [esperado:  | obtido: interrompida: Falha: a leitura ver_tarefa respondeu 404] || V4: Copiar uma subtarefa sem o pai é recusado; com data fora do projeto de destino a cópia é recusada, nada é copiado e a resposta lista os itens [esperado: copiar subtarefa sem o pai recusada (4xx) e estado inalterado | obtido: 201, estado ALTERADO]
- **21.2** (RF21, cenário RF21.1) — reprovado (reprovado): Cópia de um marco para outro projeto
  - V1: O projeto B recebe uma cópia do marco com as tarefas e subtarefas na mesma hierarquia e com as mesmas dependências entre elas [esperado:  | obtido: interrompida: KeyError: 'id'] || V2: As cópias não têm responsável, comentários nem sprint, começam no status padrão de B e recebem os próximos IDs de B [esperado: IDs 3, 4 e 5 no projeto B | obtido: []] || V3: O histórico de cada cópia contém só a criação, feita pelo Administrador

## Q4 — Segurança (controle de acesso)

**Testes aprovados: 174 de 177 (98.3%)**, com 9 não avaliados fora do denominador.

Não avaliado = erro de preparação, não implementado ou inconclusivo (apêndice da suíte).

| Subcaracterística | Testes | Não avaliados | Avaliados | Aprovados | Reprovados | Taxa de aprovação |
|---|---|---|---|---|---|---|
| autenticidade | 69 | 0 | 69 | 68 | 1 | 98.6% |
| confidencialidade | 21 | 1 | 20 | 20 | 0 | 100.0% |
| integridade | 96 | 8 | 88 | 86 | 2 | 97.7% |

### Testes de acesso não aprovados (12)

- integridade — excluir_projeto por colaborador: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 500]
- integridade — excluir_projeto por convidado: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 500]
- integridade — excluir_projeto por de_fora: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 500]
- integridade — remover_participante por colaborador: reprovado (reprovado). RECUSA: a operação é recusada (4xx) para o papel proibido [esperado: remover_participante por colaborador: recusada (4xx) | obtido: 204] || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois [esperado: fotografia antes = depois | obtido: DIFERENTE] || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: remover_participante por gerente: aceita (2xx) | obtido: 404]
- integridade — remover_participante por convidado: reprovado (reprovado). RECUSA: a operação é recusada (4xx) para o papel proibido [esperado: remover_participante por convidado: recusada (4xx) | obtido: 204] || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois [esperado: fotografia antes = depois | obtido: DIFERENTE] || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: remover_participante por gerente: aceita (2xx) | obtido: 404]
- integridade — reordenar_status por colaborador: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reordenar_status por convidado: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reordenar_status por de_fora: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reagendar por convidado: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: reagendar por gerente: aceita (2xx) | obtido: 500]
- integridade — reagendar por de_fora: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: reagendar por gerente: aceita (2xx) | obtido: 500]
- confidencialidade — lista por de_fora: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "lista" sem entrada no adaptador
- autenticidade — credencial_de_usuario_excluido por —: reprovado (reprovado). RECUSA: o acesso indevido é recusado [esperado: credencial do excluído recusada (4xx) | obtido: 200]

## Q3 — Compatibilidade (conformidade com o contrato da API)

**Respostas conformes: 15657 de 15758 (99.4%)** (todas as respostas abaixo de 500 que a suíte recebeu).

| Regra | Respostas com violação | % das respostas | Exemplo |
|---|---|---|---|
| C1 formato (JSON, Content-Type, 204 vazio) | 3 | 0.0% | `POST /api/projects/1/goals/abc/milestones/` → 404: Content-Type 'text/html; charset=utf-8' em resposta com corpo |
| C2 código de sucesso | 11 | 0.1% | `POST /api/projects/1/tasks/1/dependencies/` → 201: resposta 201 sem dados |
| C3 envelope de erro | 73 | 0.5% | `POST /api/projects/1/goals/abc/milestones/` → 404: falta o envelope {"error": {...}} |
| C4 status e code da situação de erro | 19 | 0.1% | `POST /api/projects/1/goals/abc/milestones/` → 404: esperado 400 validation_error; recebido 404 None |

## Q5 — Confiabilidade (respostas 5xx e entradas inválidas)

**Total: 13** em 15771 requisições.

| Operação | Respostas 5xx |
|---|---|
| reagendar | 7 |
| excluir_projeto | 4 |
| criar_marco | 1 |
| criar_tarefa | 1 |

### Entradas inválidas

114 entradas: **109 recusadas**, **2 aceitas**, **2 com resposta 5xx**, 1 não classificadas (erro antes da requisição).

- mudar_senha — corpo_vazio: aceita (200)
- criar_marco — corpo_nao_objeto: 5xx (500)
- criar_tarefa — corpo_nao_objeto: 5xx (500)
- mudar_senha — sem_senha_nova: aceita (200)
- lista — fora_do_dominio_ordenar: não classificada (—)

## Q6 — Eficiência de desempenho (consultas ao banco, descritiva)

### Leituras (N → 2N blocos de itens)

| Operação | Consultas | Classe | Repetidas | Linhas lidas | Valores da resposta | Classe das linhas |
|---|---|---|---|---|---|---|
| listar_projetos | 2 → 2 | constante | 0 → 0 | 5 → 8 | 24 → 42 | não se aplica (a resposta cresce) |
| listar_usuarios | 2 → 2 | constante | 0 → 0 | 7 → 10 | 36 → 54 | não se aplica (a resposta cresce) |
| metas_e_marcos | 153 → 279 | crescente (+126) | 129 → 243 | 278 → 530 | 101 → 176 | não se aplica (a resposta cresce) |
| kanban[status] | 40 → 73 | crescente (+33) | 2 → 5 | 47 → 83 | 365 → 695 | não se aplica (a resposta cresce) |
| kanban[responsavel] | 41 → 74 | crescente (+33) | 2 → 5 | 43 → 79 | 357 → 687 | não se aplica (a resposta cresce) |
| kanban[sprint] | 40 → 73 | crescente (+33) | 2 → 5 | 42 → 78 | 357 → 687 | não se aplica (a resposta cresce) |
| lista | não medida → não medida | não medida | não medida → não medida | não medida → não medida | não medida → não medida | não medida (operação não medida) |
| hierarquia | 45 → 84 | crescente (+39) | 7 → 16 | 47 → 89 | 352 → 682 | não se aplica (a resposta cresce) |
| cronograma | 46 → 85 | crescente (+39) | 7 → 16 | 47 → 89 | 352 → 682 | não se aplica (a resposta cresce) |
| resumo | 170 → 305 | crescente (+135) | 138 → 261 | 314 → 596 | 96 → 150 | não se aplica (a resposta cresce) |
| minhas_demandas | 29 → 53 | crescente (+24) | 10 → 22 | 34 → 64 | 135 → 267 | não se aplica (a resposta cresce) |
| listar_status | 10 → 10 | constante | 0 → 0 | 15 → 15 | 36 → 36 | constante |
| ver_sprint | 30 → 48 | crescente (+18) | 20 → 38 | 49 → 85 | 21 → 21 | crescente (+36) |
| historico_tarefa | 10 → 10 | constante | 2 → 2 | 16 → 22 | 49 → 91 | não se aplica (a resposta cresce) |
| listar_comentarios_tarefa | 8 → 8 | constante | 0 → 0 | 10 → 13 | 24 → 48 | não se aplica (a resposta cresce) |
| ver_projeto | 3 → 3 | constante | 0 → 0 | 3 → 3 | 6 → 6 | constante |
| ver_meta | 49 → 73 | crescente (+24) | 38 → 62 | 96 → 168 | 25 → 25 | crescente (+72) |
| ver_marco | 29 → 41 | crescente (+12) | 19 → 31 | 52 → 88 | 14 → 14 | crescente (+36) |

### Escritas (N → 2N itens afetados)

| Operação | Consultas | Classe | Repetidas | Observação |
|---|---|---|---|---|
| reagendar | não medida → não medida | não medida | não medida → não medida | respondeu 500 |
| copiar_tarefa | 30 → 42 | crescente (+12) | 5 → 8 |  |
| mudar_status_tarefa | 16 → 16 | constante | 2 → 2 |  |
| excluir_marco | 14 → 14 | constante | 1 → 1 |  |

### Consultas por operação (todas as requisições)

| Operação | Requisições | Média | Máximo |
|---|---|---|---|
| adicionar_dependencia | 14 | 16.6 | 20 |
| adicionar_marco_sprint | 7 | 12.0 | 19 |
| adicionar_participante | 16 | 5.8 | 11 |
| adicionar_prerequisito_de | 1 | 17.0 | 17 |
| ativar_convite | 1625 | 8.6 | 11 |
| atribuir_tarefa | 16 | 17.4 | 23 |
| cancelar_convite | 6 | 8.2 | 15 |
| comentar_marco | 1 | 8.0 | 8 |
| comentar_meta | 1 | 7.0 | 7 |
| comentar_tarefa | 224 | 9.7 | 10 |
| configurar | 385 | 4.9 | 5 |
| convidar | 1940 | 8.8 | 10 |
| copiar_marco | 1 | 31.0 | 31 |
| copiar_tarefa | 9 | 18.2 | 42 |
| criar_marco | 834 | 11.9 | 18 |
| criar_meta | 811 | 3.0 | 5 |
| criar_projeto | 613 | 9.8 | 10 |
| criar_sprint | 433 | 6.4 | 9 |
| criar_status | 205 | 5.0 | 7 |
| criar_tarefa | 1018 | 14.1 | 18 |
| cronograma | 5 | 31.4 | 85 |
| definir_sprint_tarefa | 63 | 15.8 | 20 |
| definir_status_padrao | 7 | 5.6 | 7 |
| desfazer_marcacao_meta | 2 | 31.5 | 35 |
| editar_comentario_tarefa | 10 | 9.4 | 11 |
| editar_marco | 19 | 12.6 | 23 |
| editar_meta | 10 | 18.8 | 35 |
| editar_perfil | 2 | 2.0 | 2 |
| editar_projeto | 22 | 4.7 | 11 |
| editar_sprint | 10 | 8.9 | 14 |
| editar_status | 9 | 5.8 | 7 |
| editar_tarefa | 50 | 15.1 | 28 |
| excluir_comentario_tarefa | 9 | 9.4 | 11 |
| excluir_marco | 11 | 10.1 | 14 |
| excluir_meta | 9 | 9.6 | 17 |
| excluir_projeto | 8 | 7.5 | 15 |
| excluir_sprint | 8 | 10.4 | 16 |
| excluir_status | 9 | 6.0 | 8 |
| excluir_tarefa | 23 | 10.4 | 18 |
| excluir_usuario | 10 | 13.8 | 27 |
| hierarquia | 684 | 6.6 | 84 |
| historico_tarefa | 49 | 8.0 | 10 |
| kanban | 22 | 20.5 | 74 |
| listar_comentarios_tarefa | 336 | 7.0 | 8 |
| listar_participantes | 333 | 3.0 | 3 |
| listar_projetos | 335 | 2.0 | 2 |
| listar_status | 917 | 9.4 | 11 |
| listar_usuarios | 2337 | 2.0 | 2 |
| login | 27 | 0.8 | 1 |
| marcar_meta_nao_alcancada | 8 | 18.0 | 27 |
| metas_e_marcos | 364 | 49.8 | 279 |
| minhas_demandas | 10 | 14.7 | 53 |
| mudar_papel_org | 8 | 4.2 | 17 |
| mudar_papel_participante | 11 | 5.1 | 16 |
| mudar_senha | 20 | 1.1 | 2 |
| mudar_status_tarefa | 134 | 16.0 | 22 |
| reagendar | 16 | 7.3 | 12 |
| remover_dependencia | 1 | 17.0 | 17 |
| remover_participante | 13 | 12.8 | 21 |
| remover_sprint_tarefa | 4 | 19.5 | 20 |
| resumo | 350 | 55.5 | 305 |
| sair_do_projeto | 2 | 17.0 | 17 |
| transferir_sprint | 11 | 13.5 | 26 |
| ver_marco | 82 | 15.1 | 41 |
| ver_meta | 56 | 27.1 | 73 |
| ver_perfil | 15 | 0.7 | 1 |
| ver_projeto | 348 | 2.0 | 3 |
| ver_sprint | 53 | 13.5 | 48 |
| ver_tarefa | 769 | 12.6 | 19 |
