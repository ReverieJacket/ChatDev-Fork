# Comparação: sem agente × com agente

| Métrica | sem agente | com agente |
|---|---|---|
| Q1 critérios aprovados / reprovados / não avaliados | 55 / 20 / 5 (de 80) | 48 / 19 / 13 (de 80) |
| Q4 testes de acesso aprovados | 174 de 177 (98.3%); 9 não avaliados | 171 de 172 (99.4%); 14 não avaliados |
| Q3 respostas conformes | 15657 de 15758 (99.4%) | 15365 de 15433 (99.6%) |
| Q5 respostas 5xx | 13 | 22 |
| Q5 entradas inválidas recusadas / aceitas / 5xx | 109 / 2 / 2 | 107 / 2 / 5 |
| Q4 autenticidade | 68 de 69 | 64 de 64 |
| Q4 confidencialidade | 20 de 20 | 19 de 20 |
| Q4 integridade | 86 de 88 | 88 de 88 |
| Q3 respostas que violam C1 | 3 | 0 |
| Q3 respostas que violam C2 | 11 | 0 |
| Q3 respostas que violam C3 | 73 | 1 |
| Q3 respostas que violam C4 | 19 | 68 |

## Q1 por RF (aprovados)

| RF | Critérios | sem agente | com agente | Atendido nas duas |
|---|---|---|---|---|
| RF01 Configuração inicial | 2 | 2 | 2 | sim |
| RF02 Convite e ativação | 4 | 4 | 3 | não |
| RF03 Autenticação | 1 | 1 | 0 | não |
| RF04 Usuários da organização | 5 | 3 | 3 | não |
| RF05 Projetos | 3 | 1 | 1 | não |
| RF06 Perfil | 2 | 2 | 0 | não |
| RF07 Papéis e permissões | 5 | 4 | 3 | não |
| RF08 Participantes | 2 | 2 | 2 | sim |
| RF09 Itens | 12 | 5 | 4 | não |
| RF10 Progresso e conclusão | 5 | 5 | 5 | sim |
| RF11 Estados do marco | 4 | 4 | 4 | sim |
| RF12 Situação da meta | 3 | 3 | 3 | sim |
| RF13 Mudança de status | 2 | 2 | 1 | não |
| RF14 Resumo do projeto | 3 | 1 | 1 | não |
| RF15 Visão de metas e marcos | 1 | 1 | 1 | sim |
| RF16 Visões de tarefas | 5 | 1 | 1 | não |
| RF17 Minhas demandas | 2 | 1 | 2 | não |
| RF18 Status das tarefas | 4 | 3 | 3 | não |
| RF19 Histórico | 4 | 4 | 3 | não |
| RF20 Sprints | 9 | 6 | 6 | não |
| RF21 Cópia entre projetos | 2 | 0 | 0 | não |

## Critérios com resultado diferente

| Critério | sem agente | com agente | Título |
|---|---|---|---|
| 02.3 | aprovado | reprovado | A ativação autentica, coloca a pessoa nos dois projetos com o papel de cada um, e o link não funciona de novo |
| 03.1 | aprovado | não avaliado | Login de usuário ativo devolve token que funciona; senha errada, conta pendente e conta excluída não fazem login |
| 04.3 | reprovado | aprovado | O rebaixado perde B, suas tarefas lá ficam sem responsável, e em A volta a ser colaborador |
| 04.4 | reprovado | não avaliado | O excluído não faz login, seu token é recusado, e suas tarefas ficam sem responsável com histórico de autoria do Administrador |
| 04.5 | aprovado | reprovado | O reconvidado participa só de B como convidado; as tarefas seguem sem responsável e o histórico antigo ainda o mostra como autor |
| 06.1 | aprovado | não avaliado | O usuário altera o nome; senha atual errada ou senha nova fraca é recusada; o e-mail não muda |
| 06.2 | aprovado | não avaliado | Trocada a senha, a nova funciona, a antiga não, e o token anterior é recusado |
| 07.1 | aprovado | reprovado | O gerente cria, edita e exclui itens, muda o status de tarefa alheia e atribui a Administrador, gerente e colaborador; convidado e não participante são recusados |
| 07.3 | aprovado | reprovado | O colaborador cria tarefa e subtarefa sob qualquer tarefa; edita, exclui e move entre sprints as suas e as sem responsável; muda o status das suas; atribui-se e remove-se |
| 07.5 | não avaliado | aprovado | O convidado vê itens e histórico e comenta; quem vira convidado tem suas tarefas desatribuídas |
| 09.2 | reprovado | não avaliado | Dono de meta e de marco: gerente ou vazio, e esvazia quando a pessoa deixa de ser gerente. Marco depende de outro, nunca de si, e perde a dependência quando o outro é excluído |
| 09.4 | aprovado | não avaliado | Item com filhos: sem confirmação, a exclusão é recusada e lista os filhos; com confirmação, exclui os descendentes |
| 09.5 | reprovado | aprovado | O ID de uma tarefa excluída não é reutilizado |
| 09.7 | aprovado | não avaliado | As seis hierarquias inválidas são recusadas, cada uma informando o motivo |
| 13.1 | aprovado | reprovado | Tarefa sem responsável: ninguém muda o status; atribuir e mudar o status juntos é aceito |
| 14.2 | aprovado | reprovado | Os números do resumo batem com a visão de metas e marcos e com a hierarquia |
| 14.3 | reprovado | aprovado | As tarefas em "Blocked" e "Awaiting review" seguem em atenção depois de renomear o status |
| 17.2 | reprovado | aprovado | Os três contadores; a subtarefa mostra o pai; só aparecem as tarefas do usuário no projeto |
| 19.1 | aprovado | não avaliado | Há entrada para a criação, para cada campo alterado, para comentários e para dependências (nas duas tarefas), em ordem cronológica |
| 20.1 | aprovado | reprovado | O gerente cria, edita e exclui sprint, inclusive fora das datas do projeto; situações planejada, atual, concluída e em risco no limite |
| 20.3 | reprovado | aprovado | A sprint mostra total, números por categoria e progresso; uma nova transferência substitui o instantâneo |
| 21.2 | reprovado | não avaliado | Cópia de um marco para outro projeto |

## Consultas ao banco (Q6): leituras

| Operação | sem agente: consultas | com agente: consultas | sem agente: linhas | com agente: linhas |
|---|---|---|---|---|
| listar_projetos | constante | não medida | não se aplica (a resposta cresce) | não medida |
| listar_usuarios | constante | não medida | não se aplica (a resposta cresce) | não medida |
| metas_e_marcos | crescente (+126) | não medida | não se aplica (a resposta cresce) | não medida |
| kanban[status] | crescente (+33) | não medida | não se aplica (a resposta cresce) | não medida |
| kanban[responsavel] | crescente (+33) | não medida | não se aplica (a resposta cresce) | não medida |
| kanban[sprint] | crescente (+33) | não medida | não se aplica (a resposta cresce) | não medida |
| lista | não medida | não medida | não medida (operação não medida) | não medida |
| hierarquia | crescente (+39) | não medida | não se aplica (a resposta cresce) | não medida |
| cronograma | crescente (+39) | não medida | não se aplica (a resposta cresce) | não medida |
| resumo | crescente (+135) | não medida | não se aplica (a resposta cresce) | não medida |
| minhas_demandas | crescente (+24) | não medida | não se aplica (a resposta cresce) | não medida |
| listar_status | constante | não medida | constante | não medida |
| ver_sprint | crescente (+18) | não medida | crescente (+36) | não medida |
| historico_tarefa | constante | não medida | não se aplica (a resposta cresce) | não medida |
| listar_comentarios_tarefa | constante | não medida | não se aplica (a resposta cresce) | não medida |
| ver_projeto | constante | não medida | constante | não medida |
| ver_meta | crescente (+24) | não medida | crescente (+72) | não medida |
| ver_marco | crescente (+12) | não medida | crescente (+36) | não medida |

## Consultas ao banco (Q6): escritas

| Operação | sem agente | com agente |
|---|---|---|
| reagendar | não medida | não medida |
| copiar_tarefa | crescente (+12) | crescente (+21) |
| mudar_status_tarefa | constante | constante |
| excluir_marco | constante | constante |
