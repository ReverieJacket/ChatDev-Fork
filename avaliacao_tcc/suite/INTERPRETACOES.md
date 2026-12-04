# Tabela de interpretações

Pontos em que o texto dos requisitos (anexo v4) ou do contrato admite mais de uma leitura, a leitura adotada pela
suíte e o trecho que a sustenta. **Revise antes do congelamento.** A situação esperada (`espera`) de cada recusa está
em `ESPERAS.md`.

## A. Requisitos funcionais

| # | Ponto | Leitura adotada | Trecho que sustenta | Onde pesa |
|---|---|---|---|---|
| A1 | O que é "recusado" | Resposta 4xx **e** estado igual numa leitura feita logo depois. Resposta 5xx nunca é recusa | Convenção: erros de entrada e de estado são 4xx | Todos os critérios com recusa |
| A2 | Prova de que a organização não mudou (RF01) | Não há consulta de organização no texto. A suíte convida alguém e confere que o e-mail cita o nome original | RF02: o e-mail traz "the organization's name" | 01.1 |
| A3 | "No organization or user is created" (RF01.1) | Conferido por dois efeitos: o login com o e-mail recusado falha, e uma configuração válida depois é aceita | RF01.1: "so the setup can still be done" | 01.2 |
| A4 | URL pública do link | O adaptador declara o nome da configuração; o teste define um valor e exige que o link do e-mail comece com ele | RF02: "at the configured public URL" | 02.1 |
| A5 | Link "igual" no e-mail e na API | Compara-se o **token** extraído dos dois links, não o texto inteiro | RF02: "carries a unique token" | 02.1 |
| A6 | Usuário excluído na lista de usuários | Não é verificado se ele aparece ou não: o texto não diz | RF04 só diz que ele "loses access" | — |
| A7 | Autor do histórico depois do reconvite | A entrada antiga deve referir-se à mesma conta (id, nome ou e-mail). O teste reativa com o mesmo nome | RF04: "makes the same account active again" | 04.5 |
| A8 | Administrador como responsável padrão e como responsável de tarefa | Aceito, mesmo sem participar do projeto | RF07: "Tasks can be assigned to Administrators" | 05.2, 07.1 |
| A9 | Administrador como dono de meta ou marco | Não é testado (nem aceite, nem recusa) | RF09 diz "a project manager of the project"; RF04 diz que o Administrador "acts as project manager" | — |
| A10 | Itens fora das novas datas do projeto | A resposta deve identificar cada item pelo título ou, se não usar títulos, pelo id. "Não lista os de dentro" é conferido pelo título | RF05.1: "lists only the items that would fall outside" | 05.3 |
| A11 | E-mail imutável | A tentativa pode ser recusada ou ignorada; exige-se que o e-mail não mude. App sem campo de e-mail na edição do perfil atende | RF06: "cannot be changed" | 06.1 |
| A12 | Prioridade e esforço na criação | Os testes sempre os enviam; não se testa valor padrão | RF09 não define padrão | — |
| A13 | Datas iguais às do projeto | Aceitas, inclusive início = fim | RF09: "dates equal to the project's start or end date are accepted" | 09.1 |
| A14 | "Lists the children that would be deleted" | Exige-se o filho direto (meta→marco, marco→tarefa, tarefa→subtarefa). Descendentes mais profundos são opcionais | RF09: "lists the children" | 09.4 |
| A15 | "States the reason" | A resposta deve conter ao menos uma palavra-chave em inglês ligada à regra (lista no próprio teste) | O app é gerado de requisitos em inglês | 09.7, 18.3 |
| A16 | Hierarquia impossível pela própria rota | Se a rota do app exige o parâmetro omitido (ex.: `/goals/{id}/milestones/`), o subcaso conta como atendido | A regra não pode ser violada por construção | 09.7 |
| A17 | Segundo registro da mesma dependência | Pode responder 2xx ou 4xx; exige-se só que a relação e o histórico continuem únicos | RF09: "registering it again changes nothing" | 09.11 |
| A18 | Dependência circular entre tarefas | Não é testada: o texto não a proíbe nem a permite | — | — |
| A19 | Percentuais | Aceita-se 0–100 ou fração 0–1, com tolerância de 1 ponto. Valores até 1 são lidos como fração | "Percentages are shown rounded" não fixa a escala | Todos os de progresso |
| A20 | Fração decorrida de 74% e 75% | 74% = início há 37 dias e fim daqui a 13 (37/50). 75% = início há 3 dias e fim amanhã (3/4). Progresso de 75% = 3 de 4 tarefas | RF11: dias do início até hoje ÷ dias do início ao fim | 11.3, 12.1, 20.1, 20.6 |
| A21 | Marco "em andamento" com início hoje | Início hoje já "chegou" | Preâmbulo: "a date has arrived when it is today or earlier" | 11.1 |
| A22 | Meta sem tarefas contadas e fim passado | Não é testada isoladamente | RF12: "progress below 100%" | — |
| A23 | Status sem responsável: colaborador | A recusa vale para todos. Para o colaborador aceita-se 403 ou 400 na H5 | RF13 ("by anyone") e RF07 (só as dele) valem ao mesmo tempo | 13.1 |
| A24 | Tarefas "em atenção" depois de renomear | A identidade é do status inicial, não do nome | RF14.2 | 14.3 |
| A25 | Equipe no resumo | Exigem-se os participantes com papel. Administrador não participante e convites pendentes não são verificados | Preâmbulo: participantes são "the Members who have a role in it" | 14.1 |
| A26 | Sprint no resumo × própria sprint | Concluídas = número da categoria concluída; contadas = total − canceladas | RF14: "completed tasks over counted tasks (RF20)" | 14.1, 20.6 |
| A27 | Ordenação por ID e por data de fim | Ordem crescente | RF16 só fixa a direção para prioridade e status | 16.3 |
| A28 | Coluna "nenhum" | Reconhecida por valor vazio ou por texto declarado no adaptador | RF16: "a 'none' column" | 16.2, 20.9 |
| A29 | Subtarefas no kanban por sprint | Não aparecem: só a hierarquia inclui subtarefas | RF16: "Only the hierarchy includes subtasks" | 16.5 |
| A30 | Permissão no reagendamento em lote | O colaborador reagenda só as tarefas dele; uma alheia no lote recusa o lote inteiro | RF16: "with the permissions of RF07. If any task is refused, no task is changed" | 16.4 |
| A31 | Valores antigo e novo no histórico | Formato livre: texto, id ou referência. "Nenhum" pode ser vazio ou texto declarado no adaptador | RF19 não fixa o formato | 04.4, 19.x, 20.9 |
| A32 | "Entries cannot be edited or deleted" | PUT, PATCH, DELETE e POST na rota do histórico não podem ser aceitos, e o histórico deve ficar igual | RF19 | 19.2 |
| A33 | Instantâneo da transferência | É tirado **antes** de as tarefas saírem | RF20.2: "so it remains 'at risk'" (depois da saída o progresso seria 100%) | 20.3, 20.6 |
| A34 | Tarefa numa sprint concluída | O estado é montado editando as datas de uma sprint atual para o passado | RF20: "tasks can still leave it" pressupõe tarefas lá | 20.2 |
| A35 | Burndown em dias passados | Usa simulação de tempo (`time-machine`), só neste critério. Depois de cada avanço o ator refaz o login | RF20: "from the moment it last became completed" | 20.4 |
| A36 | Burndown de sprint concluída depois do fim | Não é testado | "until today" é literal, mas ambíguo | — |
| A37 | Sprint com início depois do fim | Não é testada: o texto não traz a regra para sprints | — | — |
| A38 | "Next IDs" na cópia | O projeto de destino já tem as tarefas 1 e 2; as três cópias devem receber 3, 4 e 5, em qualquer ordem | RF21.1 | 21.2 |
| A39 | Cópia: itens fora das datas do destino | A resposta deve identificar a tarefa (título ou id) | RF21: "the response lists those items" | 21.1 |

## B. Contrato da API

| # | Ponto | Leitura adotada | Trecho que sustenta |
|---|---|---|---|
| B1 | Código de sucesso de configurar, login e ativar | 200 ou 201 com dados (ou 204) | O texto não diz se obter um token é "criação de um novo objeto" |
| B2 | Adicionar participante e registrar dependência | 200, 201 ou 204 | Idem: podem ser ação ou criação |
| B3 | Cancelar convite, remover participante, remover dependência, tirar de sprint, sair do projeto, reordenar, definir padrão, transferir, marcar meta | "Ação": 200 com dados ou 204 vazio | Seção 3: "Deletion, or action with nothing to return" |
| B4 | Criações (inclusive convite, comentário e cópia) | 201 com o objeto | Seção 3 |
| B5 | Exclusões de usuário, projeto, meta, marco, tarefa, status, sprint e comentário | 204 vazio | Seção 3 |
| B6 | 400 ou 409 | Regra do contrato: se outra requisição teria sucesso no estado atual, 400; se não, 409 | Seção 4 |
| B7 | Segunda configuração, link de ativação já usado, único Administrador se rebaixar ou se excluir, editar sprint concluída, excluir status padrão ou em uso | 409 | Nenhuma entrada diferente teria sucesso nesse estado |
| B8 | Link de convite cancelado | 404 | O convite não existe mais |
| B9 | Exclusão de item com filhos, sem confirmação | 400 | A mesma requisição com confirmação teria sucesso |
| B10 | Mudar status de tarefa sem responsável | 400 | Uma requisição que também atribui teria sucesso |
| B11 | Pôr tarefa em sprint concluída; transferir para sprint concluída | 400 | Outra sprint de destino teria sucesso |
| B12 | Membro em operação só de Administrador | 403, mesmo sem ver o projeto | Tabela: "The user's role never allows this operation, whatever the target" vem antes de 404 |
| B13 | Membro que não participa, em operação que algum papel do projeto pode fazer | 404 | "The target object ... the user cannot see it" |
| B14 | Colaborador ou convidado em operação que o papel dele não permite | 403 | "can see the target object but is not allowed" |
| B15 | Login com corpo inválido | Situação não declarada (400 ou 401 são defensáveis) | Seção 2 só trata de credenciais erradas |
| B16 | 405 e outros erros do framework | Devem usar o envelope; o `code` é livre | Seção 4, último item |
| B17 | `non_field` | Só o formato de `fields` é validado; a suíte não tem como saber se um erro "pertence" a um campo | Seção 4 |

## C. Método

| # | Ponto | Decisão |
|---|---|---|
| C1 | Unidade da H1 | Critério de aceitação (80). Cada cenário do anexo é um critério; as regras do texto estão em 32 critérios |
| C2 | Sobreposição H1 × H6 | As negações afirmadas em cenários (RF04.2, RF07.1, RF07.2, RF08.1, RF09.6) ficam na H1 e não se repetem na matriz. Os cinco testes especiais de autenticidade repetem regras da H1 de propósito |
| C3 | Erro de preparação | Requisição do preparo (Given) que não é aceita: o critério não é aprovado, e o resultado fica separado de "reprovado" |
| C4 | Inconclusivo (H6) | Recusa e estado corretos, mas o controle positivo falha: fica fora do denominador |
| C5 | CDC | Usa só as requisições feitas pelo próprio teste (contexto `acao`). A variante por teste também é calculada |
| C7 | Teste de acesso não avaliado (H6) | ERRO DE PREPARAÇÃO ou NÃO IMPLEMENTADO: o controle de acesso não foi testado. Fica fora do denominador e é reportado à parte. O cenário da H6 é montado em base obrigatória e peças opcionais, para que a falta de uma operação só afete os testes que dependem dela (v1.2) |
| C6 | App de referência | `app_referencia/` foi escrito a partir dos requisitos só para verificar que a suíte roda de ponta a ponta e que um app conforme passa em tudo. Ele não é um dos apps avaliados e não define as interpretações acima |
