# Relatório da suíte de avaliação

Pasta de resultados: `H:\Work\End Game\Claude\Avaliacao\suite_avaliacao_v1.3\resultados\com_agente`

## Pré-requisito: executabilidade

**Sim** — migrate: ok; runserver: ok; resposta HTTP: 404

## Q1 — Adequação funcional

**Critérios aprovados: 48 de 80 (60.0%)**; reprovados: 19; não avaliados: 13.

Não avaliado = erro de preparação ou não implementado (apêndice da suíte). A completude e a corretude da metodologia dependem da decisão manual sobre a existência das funções (passo de classificação).

| RF | Critérios | Aprovados | Reprovados | Não avaliados | Taxa de aprovação | RF atendido |
|---|---|---|---|---|---|---|
| RF01 Configuração inicial | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF02 Convite e ativação | 4 | 3 | 1 | 0 | 75.0% | não |
| RF03 Autenticação | 1 | 0 | 0 | 1 | 0.0% | não |
| RF04 Usuários da organização | 5 | 3 | 1 | 1 | 60.0% | não |
| RF05 Projetos | 3 | 1 | 2 | 0 | 33.3% | não |
| RF06 Perfil | 2 | 0 | 0 | 2 | 0.0% | não |
| RF07 Papéis e permissões | 5 | 3 | 2 | 0 | 60.0% | não |
| RF08 Participantes | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF09 Itens | 12 | 4 | 5 | 3 | 33.3% | não |
| RF10 Progresso e conclusão | 5 | 5 | 0 | 0 | 100.0% | sim |
| RF11 Estados do marco | 4 | 4 | 0 | 0 | 100.0% | sim |
| RF12 Situação da meta | 3 | 3 | 0 | 0 | 100.0% | sim |
| RF13 Mudança de status | 2 | 1 | 1 | 0 | 50.0% | não |
| RF14 Resumo do projeto | 3 | 1 | 2 | 0 | 33.3% | não |
| RF15 Visão de metas e marcos | 1 | 1 | 0 | 0 | 100.0% | sim |
| RF16 Visões de tarefas | 5 | 1 | 1 | 3 | 20.0% | não |
| RF17 Minhas demandas | 2 | 2 | 0 | 0 | 100.0% | sim |
| RF18 Status das tarefas | 4 | 3 | 0 | 1 | 75.0% | não |
| RF19 Histórico | 4 | 3 | 0 | 1 | 75.0% | não |
| RF20 Sprints | 9 | 6 | 3 | 0 | 66.7% | não |
| RF21 Cópia entre projetos | 2 | 0 | 1 | 1 | 0.0% | não |

### Critérios não aprovados (32)

- **02.3** (RF02, cenário RF02.2) — reprovado (reprovado): A ativação autentica, coloca a pessoa nos dois projetos com o papel de cada um, e o link não funciona de novo
  - V1: A ativação pelo link, com nome e senha válida, é aceita e autentica a pessoa [esperado: listar_projetos com a credencial devolvida (2xx) | obtido: 403] || V2: Ela participa dos dois projetos, com o papel definido no convite para cada um [esperado:  | obtido: interrompida: Falha: a leitura listar_projetos respondeu 403]
- **03.1** (RF03, texto da Feature) — não avaliado (não implementado): Login de usuário ativo devolve token que funciona; senha errada, conta pendente e conta excluída não fazem login
  - V2: Login com senha errada é recusado || V3: Conta com convite pendente não faz login || V4: Conta excluída não faz login || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- **04.4** (RF04, cenário RF04.3) — não avaliado (não implementado): O excluído não faz login, seu token é recusado, e suas tarefas ficam sem responsável com histórico de autoria do Administrador
  - V2: As tarefas que eram dele ficam sem responsável || V3: O histórico de cada tarefa tem a entrada responsável: usuário → nenhum, feita pelo Administrador || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- **04.5** (RF04, cenário RF04.4) — reprovado (reprovado): O reconvidado participa só de B como convidado; as tarefas seguem sem responsável e o histórico antigo ainda o mostra como autor
  - V1: Reconvidado e ativado, ele participa só do projeto B, como convidado [esperado: convidar aceita (2xx) | obtido: 400] [esperado:  | obtido: interrompida: AttributeError: 'NoneType' object has no attribute 'get']
- **05.1** (RF05, texto da Feature) — reprovado (reprovado): O Administrador cria, o Administrador e o gerente editam, início depois do fim é recusado, e a exclusão esconde o projeto e seus itens
  - V4: Excluído o projeto, os participantes não o veem e seus itens não são encontrados [esperado: excluir_projeto aceita (2xx) | obtido: 400] [esperado:  | obtido: interrompida: Falha: a leitura listar_projetos respondeu 403]
- **05.2** (RF05, texto da Feature) — reprovado (reprovado): O responsável padrão aceita quem pode receber tarefas e recusa convidado e não participante
  - V2: Um convidado ou um Membro que não participa é recusado como responsável padrão [esperado: padrão = convidado recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO] [esperado: padrão = membro recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO]
- **06.1** (RF06, texto da Feature) — não avaliado (não implementado): O usuário altera o nome; senha atual errada ou senha nova fraca é recusada; o e-mail não muda
  - V2: Com a senha atual errada ou ausente, a troca é recusada e a senha antiga continua valendo || V3: Uma senha nova que viola cada regra é recusada || V4: A tentativa de mudar o e-mail não o altera || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- **06.2** (RF06, cenário RF06.1) — não avaliado (não implementado): Trocada a senha, a nova funciona, a antiga não, e o token anterior é recusado
  - V3: Requisições com o token obtido antes da troca são recusadas || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- **07.1** (RF07, texto da Feature) — reprovado (reprovado): O gerente cria, edita e exclui itens, muda o status de tarefa alheia e atribui a Administrador, gerente e colaborador; convidado e não participante são recusados
  - V1: O gerente cria, edita e exclui meta, marco, tarefa e subtarefa [esperado: criar_tarefa (subtarefa) (2xx) | obtido: 400] [esperado:  | obtido: interrompida: TypeError: 'NoneType' object is not subscriptable]
- **07.3** (RF07, texto da Feature) — reprovado (reprovado): O colaborador cria tarefa e subtarefa sob qualquer tarefa; edita, exclui e move entre sprints as suas e as sem responsável; muda o status das suas; atribui-se e remove-se
  - V1: O colaborador cria tarefa, e cria subtarefa sob uma tarefa atribuída a outra pessoa [esperado: criar_tarefa (subtarefa sob tarefa alheia) (2xx) | obtido: 400]
- **09.1** (RF09, texto da Feature) — reprovado (reprovado): Os quatro tipos de item são criados e aceitam comentário (o contador sobe); início depois do fim e datas fora do projeto são recusados, e datas iguais aos limites são aceitas
  - V1: Meta, marco, tarefa e subtarefa são criados com título e datas, com e sem descrição [esperado: criar_tarefa (subtarefa com descrição) (2xx) | obtido: 400] [esperado:  | obtido: interrompida: TypeError: 'NoneType' object is not subscriptable] || V2: Os quatro tipos aceitam comentário, e o número de comentários do item aumenta [esperado: meta: comentários 0 → 1 | obtido: None → None] [esperado: marco: comentários 0 → 1 | obtido: None → None] [esperado: tarefa: comentários 0 → 1 | obtido: None → None] [esperado:  | obtido: interrompida: KeyError: 'subtarefa'] || V4: Datas fora do projeto são recusadas; datas iguais ao início e ao fim do projeto são aceitas [esperado: criar_tarefa (subtarefa com datas iguais às do projeto) (2xx) | obtido: 400]
- **09.2** (RF09, texto da Feature) — não avaliado (erro de preparação): Dono de meta e de marco: gerente ou vazio, e esvazia quando a pessoa deixa de ser gerente. Marco depende de outro, nunca de si, e perde a dependência quando o outro é excluído
  - V1: O dono de meta e de marco pode ser um gerente do projeto ou ficar vazio; colaborador e convidado são recusados [esperado: editar_meta (dono gerente) (2xx) | obtido: 500] [esperado: meta com dono = gerente | obtido: ] [esperado: editar_marco (dono gerente) (2xx) | obtido: 500] [esperado: dono = colaborador recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] [esperado: dono = convidado recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] || V2: O dono fica vazio quando a pessoa deixa de ser gerente do projeto || V3: Um marco pode depender de outro marco do projeto; de si mesmo ou de marco de outro projeto é recusado || V4: Excluído o marco de que dependia, o marco fica sem dependência || motivo: ErroPreparo: editar_marco respondeu 500 na preparação: {"error":{"code":"internal_error","message":"An internal error occurred."}}
- **09.3** (RF09, texto da Feature) — reprovado (reprovado): Tarefa: nasce no status padrão, mostra dependências dos dois lados e não depende de si. Subtarefa: fica no marco do pai, inclusive quando uma tarefa vira subtarefa
  - V2: A dependência aparece dos dois lados (depende de / é pré-requisito de), e uma tarefa não depende de si mesma [esperado: A lista B em depende de | obtido: ] [esperado: B lista A em é pré-requisito de | obtido: ] || V3: A subtarefa fica no marco do pai; a tarefa que vira subtarefa passa para o marco do pai [esperado: criar_tarefa aceita (2xx) | obtido: 400] [esperado:  | obtido: interrompida: TypeError: 'NoneType' object is not subscriptable]
- **09.4** (RF09, texto da Feature) — não avaliado (erro de preparação): Item com filhos: sem confirmação, a exclusão é recusada e lista os filhos; com confirmação, exclui os descendentes
  - V1: Um item sem filhos é excluído sem confirmação || V2: Meta, marco e tarefa com filhos: sem confirmação a exclusão é recusada e a resposta lista os filhos || V3: Com confirmação, o item e seus descendentes são excluídos e não são mais encontrados || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}
- **09.6** (RF09, cenário RF09.2) — reprovado (reprovado): Excluído um pré-requisito, as outras dependências permanecem
  - V1: Excluída a tarefa B, a tarefa A depende só de C [esperado: A depende só de C | obtido: []] || V2: A tarefa C ainda lista A em é pré-requisito de [esperado: C lista A em é pré-requisito de | obtido: []]
- **09.7** (RF09, cenário RF09.3) — não avaliado (erro de preparação): As seis hierarquias inválidas são recusadas, cada uma informando o motivo
  - V1: As seis hierarquias inválidas são recusadas, sem alterar o estado || V2: Cada resposta informa o motivo || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}
- **09.10** (RF09, cenário RF09.6) — reprovado (reprovado): Só o autor edita o comentário; o autor ou o gerente o exclui; o contador desce
  - V3: O número de comentários do item diminui em um a cada exclusão [esperado: número de comentários = 2 | obtido: None] [esperado: número de comentários = 1 | obtido: None] [esperado: número de comentários = 0 | obtido: None]
- **09.11** (RF09, cenário RF09.7) — reprovado (reprovado): A dependência registrada dos dois lados continua única, com uma entrada de histórico em cada tarefa
  - V1: Registrada em A (depende de B) e depois em B (é pré-requisito de A), a dependência continua única [esperado: A depende de B uma única vez | obtido: []]
- **13.1** (RF13, texto da Feature) — reprovado (reprovado): Tarefa sem responsável: ninguém muda o status; atribuir e mudar o status juntos é aceito
  - V2: Uma atualização que atribui a tarefa e muda o status ao mesmo tempo é aceita (gerente; colaborador atribuindo a si) [esperado: editar_tarefa (colaborador se atribui e muda o status) (2xx) | obtido: 400]
- **14.1** (RF14, texto da Feature) — reprovado (reprovado): O resumo traz as três razões, o progresso geral, os marcos por estado em grupo único, as sprints com indicadores e a equipe com papéis
  - V1: O resumo traz metas alcançadas/total, marcos concluídos/total, tarefas concluídas/contadas e o progresso geral || V2: Os marcos vêm agrupados por estado, cada um em exatamente um grupo || V3: Cada sprint vem com situação, progresso e concluídas/contadas, iguais aos da própria sprint || V4: A equipe lista os participantes com o papel de cada um || motivo: Falha: a leitura resumo respondeu 500
- **14.2** (RF14, cenário RF14.1) — reprovado (reprovado): Os números do resumo batem com a visão de metas e marcos e com a hierarquia
  - V1: Os marcos concluídos do resumo são os mostrados como concluídos na visão de metas e marcos || V2: As tarefas concluídas e contadas do resumo batem com as tarefas e subtarefas da hierarquia || motivo: Falha: a leitura resumo respondeu 500
- **16.1** (RF16, cenário RF16.1 + texto da Feature) — não avaliado (erro de preparação): O kanban segue os status do projeto, com a coluna nova e a vazia, e o cartão tem os 6 campos
  - V1: O kanban tem uma coluna por status, na ordem atual do projeto, incluindo o status novo e o vazio || V2: O cartão mostra ID, título, prioridade, marco, esforço e número de subtarefas || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}
- **16.3** (RF16, cenário RF16.3 + texto da Feature) — não avaliado (erro de preparação): A lista tem as 9 colunas e ordena por ID, data de fim, prioridade e status
  - V1: A lista tem uma linha por tarefa, com ID, título, status, marco, prioridade, esforço, responsável, nº de subtarefas e data de fim || V2: A lista ordena por ID e por data de fim, em ordem crescente || V3: Por prioridade, as tarefas vão de Urgente a Alta, Média e Baixa || V4: Por status, seguem a ordem atual dos status do projeto || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}
- **16.4** (RF16, cenário RF16.4 + texto da Feature) — reprovado (reprovado): O reagendamento em lote é tudo ou nada: o lote válido é aplicado com uma entrada de histórico por tarefa; o inválido (datas, limites do projeto ou permissão) não muda nada
  - V1: O lote válido (T1 com novo fim, T2 com novo início) é aplicado, com uma só entrada nova de histórico em cada tarefa [esperado: reagendar aceita (2xx) | obtido: 500] [esperado: T1 termina em +12 e T2 começa em -3 | obtido: [('2026-11-23', '2026-12-08'), ('2026-11-23', '2026-12-08')]] [esperado: T1: uma entrada nova, de fim | obtido: []] [esperado: T2: uma entrada nova, de início | obtido: []] || V2: O lote em que o início de T2 passaria do fim é recusado identificando T2, e T1 mantém as datas [esperado: reagendar recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] [esperado: resposta identifica T2 | obtido: None] || V3: Um lote com data fora do projeto é recusado, e nenhuma tarefa muda [esperado: reagendar recusada (4xx) e estado inalterado | obtido: 500, estado inalterado] || V4: O lote do colaborador só com tarefas dele é aceito; com uma tarefa alheia é recusado, e nada muda [esperado: reagendar (só tarefas do colaborador) (2xx) | obtido: 500] [esperado: lote com tarefa alheia recusada (4xx) e estado inalterado | obtido: 500, estado inalterado]
- **16.5** (RF16, texto da Feature) — não avaliado (erro de preparação): A hierarquia aninha as subtarefas, o cronograma mostra datas e dependências, e só a hierarquia inclui subtarefas
  - V1: A hierarquia mostra título, responsável, status, prioridade e esforço de cada tarefa, com as subtarefas sob o pai || V2: O cronograma mostra as tarefas com as datas de início e fim e as dependências entre elas || V3: O kanban, a lista e o cronograma não incluem subtarefas || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}
- **18.1** (RF18, texto da Feature) — não avaliado (não implementado): Os seis status iniciais; o gerente cria, renomeia e reordena; o nome é único no projeto
  - V3: Um nome repetido no projeto é recusado, ao criar e ao renomear; o mesmo nome em outro projeto é aceito || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- **19.1** (RF19, texto da Feature) — não avaliado (erro de preparação): Há entrada para a criação, para cada campo alterado, para comentários e para dependências (nas duas tarefas), em ordem cronológica
  - V1: A criação da tarefa gera uma entrada com autor e data e hora || V2: Cada mudança de título, descrição, início, fim, prioridade, esforço, responsável, status, marco, pai e sprint gera uma entrada com autor, valor antigo e valor novo || V3: Comentário criado, editado e excluído gera uma entrada para cada ação || V4: Dependência adicionada e removida aparece no histórico das duas tarefas || V5: As entradas vêm em ordem cronológica || motivo: ErroPreparo: editar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A subtask must be in the same milestone as its parent."]}}}
- **20.1** (RF20, texto da Feature) — reprovado (reprovado): O gerente cria, edita e exclui sprint, inclusive fora das datas do projeto; situações planejada, atual, concluída e em risco no limite
  - V1: O gerente cria, edita e exclui sprint, inclusive com datas fora do período do projeto [esperado: nome e fim novos | obtido: ('Renomeada', None)]
- **20.2** (RF20, texto da Feature) — reprovado (reprovado): A sprint concluída não é editada nem recebe tarefas (nem por transferência), mas tarefas saem dela; uma tarefa fica em só uma sprint
  - V1: A sprint concluída não é editada e não recebe tarefas, nem diretamente nem por transferência [esperado: pôr tarefa na sprint concluída recusada (4xx) e estado inalterado | obtido: 200, estado ALTERADO] [esperado: transferir para sprint concluída recusada (4xx) e estado inalterado | obtido: 409, estado ALTERADO] || V3: Colocada em outra sprint, a tarefa sai da anterior [esperado: sprint anterior com 0 tarefas | obtido: 1]
- **20.6** (RF20, cenário RF20.2) — reprovado (reprovado): A transferência move só as não finalizadas e congela os indicadores da origem
  - V3: O resumo mostra, para S1 e S2, os mesmos indicadores das próprias sprints [esperado:  | obtido: interrompida: Falha: a leitura resumo respondeu 500]
- **21.1** (RF21, texto da Feature) — reprovado (reprovado): A cópia de tarefa com subtarefas mantém os campos e deixa o original intacto; não leva dependências externas nem dono; subtarefa sozinha ou datas fora do destino são recusadas
  - V4: Copiar uma subtarefa sem o pai é recusado; com data fora do projeto de destino a cópia é recusada, nada é copiado e a resposta lista os itens [esperado: copiar subtarefa sem o pai recusada (4xx) e estado inalterado | obtido: 201, estado ALTERADO]
- **21.2** (RF21, cenário RF21.1) — não avaliado (erro de preparação): Cópia de um marco para outro projeto
  - V1: O projeto B recebe uma cópia do marco com as tarefas e subtarefas na mesma hierarquia e com as mesmas dependências entre elas || V2: As cópias não têm responsável, comentários nem sprint, começam no status padrão de B e recebem os próximos IDs de B || V3: O histórico de cada cópia contém só a criação, feita pelo Administrador || motivo: ErroPreparo: criar_tarefa respondeu 400 na preparação: {"error":{"code":"validation_error","message":"Validation failed.","fields":{"parent":["A task cannot be its own parent."]}}}

## Q4 — Segurança (controle de acesso)

**Testes aprovados: 171 de 172 (99.4%)**, com 14 não avaliados fora do denominador.

Não avaliado = erro de preparação, não implementado ou inconclusivo (apêndice da suíte).

| Subcaracterística | Testes | Não avaliados | Avaliados | Aprovados | Reprovados | Taxa de aprovação |
|---|---|---|---|---|---|---|
| autenticidade | 69 | 5 | 64 | 64 | 0 | 100.0% |
| confidencialidade | 21 | 1 | 20 | 19 | 1 | 95.0% |
| integridade | 96 | 8 | 88 | 88 | 0 | 100.0% |

### Testes de acesso não aprovados (15)

- integridade — excluir_projeto por colaborador: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 400]
- integridade — excluir_projeto por convidado: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 400]
- integridade — excluir_projeto por de_fora: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: excluir_projeto por Admin: aceita (2xx) | obtido: 400]
- integridade — reordenar_status por colaborador: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reordenar_status por convidado: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reordenar_status por de_fora: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "reordenar_status" sem entrada no adaptador
- integridade — reagendar por convidado: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: reagendar por gerente: aceita (2xx) | obtido: 500]
- integridade — reagendar por de_fora: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: reagendar por gerente: aceita (2xx) | obtido: 500]
- confidencialidade — ver_projeto por de_fora: não avaliado (inconclusivo). CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) [esperado: ver_projeto por convidado: aceita (2xx) | obtido: 403]
- autenticidade — ver_perfil por sem_credencial: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- autenticidade — ver_perfil por credencial_invalida: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- autenticidade — ver_perfil por palavra_token: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- autenticidade — ver_perfil por bearer_vazio: não avaliado (não implementado). RECUSA: a operação é recusada (4xx) para o papel proibido || ESTADO: a fotografia do estado, lida pelo Administrador, é igual antes e depois || CONTROLE: a mesma operação, feita por quem pode, é aceita (2xx) || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- autenticidade — credencial_de_usuario_excluido por —: não avaliado (não implementado). RECUSA: o acesso indevido é recusado || CONTROLE: o acesso legítimo equivalente funciona || motivo: NaoImplementado: operação "ver_perfil" sem entrada no adaptador
- confidencialidade — projeto_alheio_fora_da_lista por —: reprovado (reprovado). RECUSA: o acesso indevido é recusado || CONTROLE: o acesso legítimo equivalente funciona || motivo: Falha: a leitura listar_projetos respondeu 403

## Q3 — Compatibilidade (conformidade com o contrato da API)

**Respostas conformes: 15365 de 15433 (99.6%)** (todas as respostas abaixo de 500 que a suíte recebeu).

| Regra | Respostas com violação | % das respostas | Exemplo |
|---|---|---|---|
| C1 formato (JSON, Content-Type, 204 vazio) | 0 | 0.0% | — |
| C2 código de sucesso | 0 | 0.0% | — |
| C3 envelope de erro | 1 | 0.0% | `POST /projects/1/copy/` → 400: falta o envelope {"error": {...}} |
| C4 status e code da situação de erro | 68 | 0.4% | `POST /projects/` → 400: esperado 400 validation_error; recebido 400 'error' |

## Q5 — Confiabilidade (respostas 5xx e entradas inválidas)

**Total: 22** em 15455 requisições.

| Operação | Respostas 5xx |
|---|---|
| reagendar | 10 |
| editar_marco | 4 |
| resumo | 3 |
| login | 2 |
| comentar_tarefa | 1 |
| mudar_senha | 1 |
| editar_meta | 1 |

### Entradas inválidas

114 entradas: **107 recusadas**, **2 aceitas**, **5 com resposta 5xx**.

- comentar_tarefa — corpo_nao_objeto: 5xx (500)
- reagendar — corpo_nao_objeto: 5xx (500)
- login — corpo_nao_objeto: 5xx (500)
- mudar_senha — corpo_nao_objeto: 5xx (500)
- comentar_tarefa — tipo_errado-texto_objeto: aceita (201)
- login — tipo_errado-email_objeto: 5xx (500)
- definir_sprint_tarefa — ref_inexistente-sprint: aceita (200)

## Q6 — Eficiência de desempenho (consultas ao banco, descritiva)

### Leituras (N → 2N blocos de itens)

| Operação | Consultas | Classe | Repetidas | Linhas lidas | Valores da resposta | Classe das linhas |
|---|---|---|---|---|---|---|

### Escritas (N → 2N itens afetados)

| Operação | Consultas | Classe | Repetidas | Observação |
|---|---|---|---|---|
| reagendar | não medida → não medida | não medida | não medida → não medida | respondeu 500 |
| copiar_tarefa | 41 → 62 | crescente (+21) | 4 → 7 |  |
| mudar_status_tarefa | 11 → 11 | constante | 0 → 0 |  |
| excluir_marco | 13 → 13 | constante | 0 → 0 |  |

### Consultas por operação (todas as requisições)

| Operação | Requisições | Média | Máximo |
|---|---|---|---|
| adicionar_dependencia | 11 | 7.9 | 10 |
| adicionar_marco_sprint | 7 | 11.0 | 17 |
| adicionar_participante | 16 | 4.9 | 9 |
| adicionar_prerequisito_de | 1 | 7.0 | 7 |
| ativar_convite | 1618 | 14.6 | 23 |
| atribuir_tarefa | 16 | 10.7 | 14 |
| cancelar_convite | 6 | 8.7 | 16 |
| comentar_marco | 1 | 5.0 | 5 |
| comentar_meta | 2 | 5.0 | 5 |
| comentar_tarefa | 210 | 4.9 | 8 |
| configurar | 385 | 9.8 | 10 |
| convidar | 1934 | 8.8 | 10 |
| copiar_marco | 1 | 52.0 | 52 |
| copiar_tarefa | 9 | 23.2 | 62 |
| criar_marco | 828 | 7.0 | 14 |
| criar_meta | 806 | 5.9 | 7 |
| criar_projeto | 607 | 7.8 | 8 |
| criar_sprint | 433 | 4.4 | 6 |
| criar_status | 204 | 4.9 | 6 |
| criar_tarefa | 984 | 13.9 | 16 |
| cronograma | 3 | 4.3 | 5 |
| definir_sprint_tarefa | 52 | 12.1 | 16 |
| definir_status_padrao | 7 | 6.9 | 9 |
| desfazer_marcacao_meta | 2 | 12.5 | 14 |
| editar_comentario_tarefa | 9 | 4.4 | 5 |
| editar_marco | 15 | 7.5 | 17 |
| editar_meta | 9 | 9.1 | 17 |
| editar_perfil | 1 | 2.0 | 2 |
| editar_projeto | 22 | 3.9 | 6 |
| editar_sprint | 10 | 5.0 | 8 |
| editar_status | 9 | 6.6 | 8 |
| editar_tarefa | 39 | 8.3 | 16 |
| excluir_comentario_tarefa | 8 | 5.1 | 6 |
| excluir_marco | 8 | 8.1 | 13 |
| excluir_meta | 6 | 7.0 | 10 |
| excluir_projeto | 8 | 6.5 | 11 |
| excluir_sprint | 8 | 6.6 | 13 |
| excluir_status | 9 | 5.4 | 7 |
| excluir_tarefa | 19 | 6.6 | 13 |
| excluir_usuario | 9 | 7.9 | 17 |
| hierarquia | 658 | 4.6 | 12 |
| historico_tarefa | 45 | 4.1 | 5 |
| kanban | 16 | 5.2 | 11 |
| lista | 4 | 5.5 | 10 |
| listar_comentarios_tarefa | 330 | 4.0 | 5 |
| listar_participantes | 323 | 6.9 | 7 |
| listar_projetos | 327 | 2.0 | 2 |
| listar_status | 904 | 3.0 | 4 |
| listar_usuarios | 2325 | 2.0 | 2 |
| login | 20 | 1.1 | 2 |
| marcar_meta_nao_alcancada | 8 | 6.9 | 9 |
| metas_e_marcos | 341 | 45.5 | 87 |
| minhas_demandas | 8 | 6.2 | 12 |
| mudar_papel_org | 8 | 3.8 | 13 |
| mudar_papel_participante | 11 | 5.3 | 12 |
| mudar_senha | 13 | 1.5 | 3 |
| mudar_status_tarefa | 123 | 10.8 | 15 |
| reagendar | 16 | 3.3 | 4 |
| remover_participante | 13 | 8.0 | 15 |
| remover_sprint_tarefa | 4 | 11.5 | 12 |
| resumo | 344 | 64.0 | 122 |
| sair_do_projeto | 2 | 10.0 | 10 |
| transferir_sprint | 11 | 10.5 | 24 |
| ver_marco | 73 | 21.6 | 51 |
| ver_meta | 52 | 24.0 | 69 |
| ver_projeto | 340 | 2.0 | 3 |
| ver_sprint | 48 | 7.9 | 22 |
| ver_tarefa | 756 | 11.9 | 22 |
