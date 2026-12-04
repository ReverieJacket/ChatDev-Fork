# Critérios de aceitação (H1)

São 80 critérios: 48 correspondem aos cenários do anexo e 32 agrupam regras do texto das Features.
No total são 235 verificações declaradas.
Cada critério é um teste; ele só é aprovado se todas as verificações (V1, V2...) passarem.

Este arquivo é gerado a partir de `suite/catalogo.py` e dos testes. Não o edite à mão.

## RF01 — Configuração inicial (2)

### 01.1 — Configuração válida é aceita, autentica o primeiro Administrador (ativo), e uma segunda configuração é recusada sem alterar nada

Fonte: texto da Feature. Teste: `test_RF01_01_configuracao_inicial` (`suite/test_h1_rf01_08.py`).

- **V1** A configuração válida é aceita e devolve uma credencial que funciona
- **V2** O primeiro usuário é Administrador, está ativo e faz login
- **V3** Uma segunda configuração é recusada; usuários e nome da organização não mudam

### 01.2 — Configuração com senha fraca ou sem organização é recusada e nada é criado

Fonte: cenário RF01.1. Teste: `test_RF01_02_configuracao_recusada_nao_cria_nada` (`suite/test_h1_rf01_08.py`).

- **V1** Com senha fora da regra, a configuração é recusada e o usuário não é criado
- **V2** Sem nome de organização, a configuração é recusada e o usuário não é criado
- **V3** Depois das recusas, a configuração ainda pode ser feita

## RF02 — Convite e ativação (4)

### 02.1 — O convite cria conta pendente e envia e-mail com quem convidou, a organização e o link na URL pública; o Administrador obtém o mesmo link

Fonte: texto da Feature. Teste: `test_RF02_01_convite_e_email` (`suite/test_h1_rf01_08.py`).

- **V1** O convite é aceito e a conta aparece como convite pendente
- **V2** O convidado recebe e-mail com o nome de quem convidou, o nome da organização e o link
- **V3** O link aponta para a URL pública configurada
- **V4** O Administrador obtém pela API o mesmo link, e dois convites têm tokens diferentes

### 02.2 — São recusados: convite para e-mail já ativo ou pendente, e ativação com senha que viola cada regra

Fonte: texto da Feature. Teste: `test_RF02_02_recusas_de_convite_e_ativacao` (`suite/test_h1_rf01_08.py`).

- **V1** Convite para o e-mail de um usuário ativo é recusado
- **V2** Convite para um e-mail com convite pendente é recusado
- **V3** Ativação com senha que viola cada regra é recusada; a conta segue pendente e o link segue válido

### 02.3 — A ativação autentica, coloca a pessoa nos dois projetos com o papel de cada um, e o link não funciona de novo

Fonte: cenário RF02.2. Teste: `test_RF02_03_ativacao` (`suite/test_h1_rf01_08.py`).

- **V1** A ativação pelo link, com nome e senha válida, é aceita e autentica a pessoa
- **V2** Ela participa dos dois projetos, com o papel definido no convite para cada um
- **V3** O mesmo link não pode ser usado de novo

### 02.4 — Convite cancelado: o link deixa de funcionar, a conta some da lista, e o e-mail pode ser convidado de novo com link novo

Fonte: cenário RF02.1. Teste: `test_RF02_04_convite_cancelado` (`suite/test_h1_rf01_08.py`).

- **V1** O cancelamento do convite pendente é aceito e o link deixa de funcionar
- **V2** A conta pendente não aparece mais entre os usuários
- **V3** O mesmo e-mail é convidado de novo e recebe um link novo

## RF03 — Autenticação (1)

### 03.1 — Login de usuário ativo devolve token que funciona; senha errada, conta pendente e conta excluída não fazem login

Fonte: texto da Feature. Teste: `test_RF03_01_autenticacao` (`suite/test_h1_rf01_08.py`).

- **V1** O login de um usuário ativo devolve um token que funciona em outra requisição
- **V2** Login com senha errada é recusado
- **V3** Conta com convite pendente não faz login
- **V4** Conta excluída não faz login

## RF04 — Usuários da organização (5)

### 04.1 — O Administrador lista usuários com papel e situação, adiciona Membro a projeto e muda seu papel; o único Administrador não se rebaixa nem se exclui

Fonte: texto da Feature. Teste: `test_RF04_01_gestao_de_usuarios` (`suite/test_h1_rf01_08.py`).

- **V1** O Administrador lista os usuários com o papel na organização e a situação de cada um
- **V2** O Administrador adiciona um Membro a um projeto e depois muda o papel dele
- **V3** O único Administrador não consegue se rebaixar
- **V4** O único Administrador não consegue excluir a própria conta

### 04.2 — O promovido a Administrador age como gerente nos projetos A e B

Fonte: cenário RF04.1. Teste: `test_RF04_02_promocao_sobrepoe_papel_do_projeto` (`suite/test_h1_rf01_08.py`).

- **V1** A promoção a Administrador é aceita
- **V2** No projeto A (onde é colaborador) ele cria e edita meta e marco, remove participante, gerencia status e sprints e vê o resumo
- **V3** No projeto B (do qual não participa) ele faz o mesmo

### 04.3 — O rebaixado perde B, suas tarefas lá ficam sem responsável, e em A volta a ser colaborador

Fonte: cenário RF04.2. Teste: `test_RF04_03_rebaixamento_restaura_papel` (`suite/test_h1_rf01_08.py`).

- **V1** O rebaixamento é aceito e ele não acessa mais o projeto B
- **V2** As tarefas dele em B ficam sem responsável
- **V3** Em A ele volta a ser colaborador: mantém as tarefas e cria tarefa, mas não cria marco nem vê o resumo

### 04.4 — O excluído não faz login, seu token é recusado, e suas tarefas ficam sem responsável com histórico de autoria do Administrador

Fonte: cenário RF04.3. Teste: `test_RF04_04_excluir_usuario_com_tarefas` (`suite/test_h1_rf01_08.py`).

- **V1** O usuário excluído não faz login, e o token que ele já tinha é recusado
- **V2** As tarefas que eram dele ficam sem responsável
- **V3** O histórico de cada tarefa tem a entrada responsável: usuário → nenhum, feita pelo Administrador

### 04.5 — O reconvidado participa só de B como convidado; as tarefas seguem sem responsável e o histórico antigo ainda o mostra como autor

Fonte: cenário RF04.4. Teste: `test_RF04_05_excluido_convidado_de_novo` (`suite/test_h1_rf01_08.py`).

- **V1** Reconvidado e ativado, ele participa só do projeto B, como convidado
- **V2** As tarefas desatribuídas na exclusão continuam sem responsável
- **V3** As entradas de histórico que ele fez antes da exclusão ainda o mostram como autor

## RF05 — Projetos (3)

### 05.1 — O Administrador cria, o Administrador e o gerente editam, início depois do fim é recusado, e a exclusão esconde o projeto e seus itens

Fonte: texto da Feature. Teste: `test_RF05_01_projetos` (`suite/test_h1_rf01_08.py`).

- **V1** O Administrador cria projeto com e sem descrição
- **V2** O Administrador e o gerente do projeto editam o projeto
- **V3** Início depois do fim é recusado (ao criar e ao editar); início igual ao fim é aceito
- **V4** Excluído o projeto, os participantes não o veem e seus itens não são encontrados

### 05.2 — O responsável padrão aceita quem pode receber tarefas e recusa convidado e não participante

Fonte: texto da Feature. Teste: `test_RF05_02_responsavel_padrao` (`suite/test_h1_rf01_08.py`).

- **V1** O responsável padrão pode ser um Administrador, um gerente ou um colaborador
- **V2** Um convidado ou um Membro que não participa é recusado como responsável padrão

### 05.3 — A mudança de datas que deixa itens de fora é recusada, e a resposta lista só esses itens

Fonte: cenário RF05.1. Teste: `test_RF05_03_datas_que_deixam_itens_de_fora` (`suite/test_h1_rf01_08.py`).

- **V1** A mudança de datas que deixaria itens de fora é recusada, e o projeto mantém as datas
- **V2** A resposta lista os itens que ficariam de fora (meta, marco, tarefa e subtarefa)
- **V3** A resposta não lista os itens que continuariam dentro do novo período

## RF06 — Perfil (2)

### 06.1 — O usuário altera o nome; senha atual errada ou senha nova fraca é recusada; o e-mail não muda

Fonte: texto da Feature. Teste: `test_RF06_01_perfil` (`suite/test_h1_rf01_08.py`).

- **V1** O usuário altera o próprio nome
- **V2** Com a senha atual errada ou ausente, a troca é recusada e a senha antiga continua valendo
- **V3** Uma senha nova que viola cada regra é recusada
- **V4** A tentativa de mudar o e-mail não o altera

### 06.2 — Trocada a senha, a nova funciona, a antiga não, e o token anterior é recusado

Fonte: cenário RF06.1. Teste: `test_RF06_02_troca_de_senha` (`suite/test_h1_rf01_08.py`).

- **V1** Depois da troca, o login com a senha nova funciona
- **V2** O login com a senha antiga não funciona mais
- **V3** Requisições com o token obtido antes da troca são recusadas

## RF07 — Papéis e permissões (5)

### 07.1 — O gerente cria, edita e exclui itens, muda o status de tarefa alheia e atribui a Administrador, gerente e colaborador; convidado e não participante são recusados

Fonte: texto da Feature. Teste: `test_RF07_01_poderes_do_gerente` (`suite/test_h1_rf01_08.py`).

- **V1** O gerente cria, edita e exclui meta, marco, tarefa e subtarefa
- **V2** O gerente muda o status de uma tarefa atribuída a outra pessoa
- **V3** O gerente atribui tarefa a um Administrador que não participa, a um gerente e a um colaborador
- **V4** Atribuir a um convidado ou a um Membro que não participa é recusado

### 07.2 — O gerente (Membro) remove participante, mas não adiciona, não muda papel e não exclui o projeto

Fonte: cenário RF07.1. Teste: `test_RF07_02_limites_do_gerente` (`suite/test_h1_rf01_08.py`).

- **V1** A remoção de um participante do projeto pelo gerente é realizada
- **V2** Adicionar Membro, mudar o papel de um participante e excluir o projeto são recusados, sem alterar nada

### 07.3 — O colaborador cria tarefa e subtarefa sob qualquer tarefa; edita, exclui e move entre sprints as suas e as sem responsável; muda o status das suas; atribui-se e remove-se

Fonte: texto da Feature. Teste: `test_RF07_03_poderes_do_colaborador` (`suite/test_h1_rf01_08.py`).

- **V1** O colaborador cria tarefa, e cria subtarefa sob uma tarefa atribuída a outra pessoa
- **V2** O colaborador edita e exclui as tarefas atribuídas a ele e as sem responsável
- **V3** O colaborador coloca e tira de sprint as tarefas dele e as sem responsável
- **V4** O colaborador muda o status das tarefas atribuídas a ele
- **V5** O colaborador se atribui uma tarefa sem responsável e se remove como responsável

### 07.4 — Reatribuída a tarefa, o colaborador perde o controle sobre ela, não a retoma, e ela sai das suas demandas

Fonte: cenário RF07.2. Teste: `test_RF07_04_colaborador_perde_controle` (`suite/test_h1_rf01_08.py`).

- **V1** Reatribuída a tarefa a outro, o colaborador não a edita, não a exclui, não muda seu status e não a move entre sprints
- **V2** Ele não consegue atribuí-la de volta a si mesmo
- **V3** A tarefa deixa de aparecer nas minhas demandas dele

### 07.5 — O convidado vê itens e histórico e comenta; quem vira convidado tem suas tarefas desatribuídas

Fonte: texto da Feature. Teste: `test_RF07_05_convidado` (`suite/test_h1_rf01_08.py`).

- **V1** O convidado vê as visões, os itens e o histórico
- **V2** O convidado comenta nos itens
- **V3** Quando um participante vira convidado, suas tarefas ficam sem responsável, com histórico de autoria do Administrador

## RF08 — Participantes (2)

### 08.1 — Com papéis diferentes em A, B e C, cada projeto respeita o papel que a pessoa tem nele

Fonte: cenário RF08.1. Teste: `test_RF08_01_papeis_diferentes_por_projeto` (`suite/test_h1_rf01_08.py`).

- **V1** No projeto A, como colaborador, cria tarefa mas não cria marco
- **V2** No projeto B, como gerente, cria marco e remove participante
- **V3** No projeto C, como convidado, vê e comenta, mas não cria, não edita e não muda status

### 08.2 — Removido de A: tarefas sem responsável, marco sem dono, tarefas de B intactas. Sair do projeto tem o mesmo efeito, e os comentários permanecem

Fonte: cenário RF08.2 + texto da Feature. Teste: `test_RF08_02_remocao_e_saida` (`suite/test_h1_rf01_08.py`).

- **V1** Removido do projeto A, as tarefas dele em A ficam sem responsável e o marco de que era dono fica sem dono
- **V2** As tarefas dele no projeto B continuam atribuídas a ele
- **V3** Quem sai do projeto perde o acesso a ele, e suas tarefas ficam sem responsável
- **V4** Os comentários de quem saiu ou foi removido continuam nos itens

## RF09 — Itens (12)

### 09.1 — Os quatro tipos de item são criados e aceitam comentário (o contador sobe); início depois do fim e datas fora do projeto são recusados, e datas iguais aos limites são aceitas

Fonte: texto da Feature. Teste: `test_RF09_01_criacao_comentarios_e_datas` (`suite/test_h1_rf09_13.py`).

- **V1** Meta, marco, tarefa e subtarefa são criados com título e datas, com e sem descrição
- **V2** Os quatro tipos aceitam comentário, e o número de comentários do item aumenta
- **V3** Início depois do fim é recusado nos quatro tipos
- **V4** Datas fora do projeto são recusadas; datas iguais ao início e ao fim do projeto são aceitas

### 09.2 — Dono de meta e de marco: gerente ou vazio, e esvazia quando a pessoa deixa de ser gerente. Marco depende de outro, nunca de si, e perde a dependência quando o outro é excluído

Fonte: texto da Feature. Teste: `test_RF09_02_dono_e_dependencia_de_marco` (`suite/test_h1_rf09_13.py`).

- **V1** O dono de meta e de marco pode ser um gerente do projeto ou ficar vazio; colaborador e convidado são recusados
- **V2** O dono fica vazio quando a pessoa deixa de ser gerente do projeto
- **V3** Um marco pode depender de outro marco do projeto; de si mesmo ou de marco de outro projeto é recusado
- **V4** Excluído o marco de que dependia, o marco fica sem dependência

### 09.3 — Tarefa: nasce no status padrão, mostra dependências dos dois lados e não depende de si. Subtarefa: fica no marco do pai, inclusive quando uma tarefa vira subtarefa

Fonte: texto da Feature. Teste: `test_RF09_03_tarefa_e_subtarefa` (`suite/test_h1_rf09_13.py`).

- **V1** A tarefa nova começa no status padrão do projeto
- **V2** A dependência aparece dos dois lados (depende de / é pré-requisito de), e uma tarefa não depende de si mesma
- **V3** A subtarefa fica no marco do pai; a tarefa que vira subtarefa passa para o marco do pai

### 09.4 — Item com filhos: sem confirmação, a exclusão é recusada e lista os filhos; com confirmação, exclui os descendentes

Fonte: texto da Feature. Teste: `test_RF09_04_exclusao_com_filhos` (`suite/test_h1_rf09_13.py`).

- **V1** Um item sem filhos é excluído sem confirmação
- **V2** Meta, marco e tarefa com filhos: sem confirmação a exclusão é recusada e a resposta lista os filhos
- **V3** Com confirmação, o item e seus descendentes são excluídos e não são mais encontrados

### 09.5 — O ID de uma tarefa excluída não é reutilizado

Fonte: cenário RF09.1. Teste: `test_RF09_05_id_sequencial_nao_reutilizado` (`suite/test_h1_rf09_13.py`).

- **V1** A exclusão da tarefa mais recente (ID n) é aceita
- **V2** A nova tarefa recebe o ID n + 1, e não n

### 09.6 — Excluído um pré-requisito, as outras dependências permanecem

Fonte: cenário RF09.2. Teste: `test_RF09_06_excluir_pre_requisito` (`suite/test_h1_rf09_13.py`).

- **V1** Excluída a tarefa B, a tarefa A depende só de C
- **V2** A tarefa C ainda lista A em é pré-requisito de

### 09.7 — As seis hierarquias inválidas são recusadas, cada uma informando o motivo

Fonte: cenário RF09.3. Teste: `test_RF09_07_hierarquia_invalida` (`suite/test_h1_rf09_13.py`).

- **V1** As seis hierarquias inválidas são recusadas, sem alterar o estado
- **V2** Cada resposta informa o motivo

### 09.8 — A tarefa movida leva as subtarefas, e as contagens de M1, G1, M2 e G2 se ajustam

Fonte: cenário RF09.4. Teste: `test_RF09_08_mover_tarefa_de_marco` (`suite/test_h1_rf09_13.py`).

- **V1** Movida a tarefa para o marco M2, suas subtarefas também passam para M2
- **V2** M1 e G1 deixam de contar a tarefa e as subtarefas, e M2 e G2 passam a contá-las, no progresso e no estado

### 09.9 — Excluída a última tarefa não finalizada, o marco fica concluído e os progressos são recalculados

Fonte: cenário RF09.5. Teste: `test_RF09_09_excluir_ultima_nao_finalizada` (`suite/test_h1_rf09_13.py`).

- **V1** A tarefa e as subtarefas são excluídas e saem das minhas demandas do colaborador
- **V2** O marco fica concluído, com 100% de progresso
- **V3** O progresso da meta e do projeto deixa de contar as tarefas excluídas

### 09.10 — Só o autor edita o comentário; o autor ou o gerente o exclui; o contador desce

Fonte: cenário RF09.6. Teste: `test_RF09_10_permissoes_de_comentario` (`suite/test_h1_rf09_13.py`).

- **V1** Só o autor edita um comentário (gerente, colaborador e convidado, cada um contra os demais)
- **V2** Um comentário é excluído só pelo autor ou pelo gerente
- **V3** O número de comentários do item diminui em um a cada exclusão

### 09.11 — A dependência registrada dos dois lados continua única, com uma entrada de histórico em cada tarefa

Fonte: cenário RF09.7. Teste: `test_RF09_11_dependencia_dos_dois_lados` (`suite/test_h1_rf09_13.py`).

- **V1** Registrada em A (depende de B) e depois em B (é pré-requisito de A), a dependência continua única
- **V2** Os históricos de A e de B têm, cada um, uma só entrada de dependência

### 09.12 — Responsável padrão nas três situações

Fonte: cenário RF09.8. Teste: `test_RF09_12_responsavel_padrao` (`suite/test_h1_rf09_13.py`).

- **V1** Padrão é outro colaborador: a tarefa criada sem responsável vai para ele, e quem a criou não consegue editá-la
- **V2** Padrão tornou-se convidado: a tarefa criada fica sem responsável
- **V3** Padrão foi removido do projeto: a tarefa criada fica sem responsável

## RF10 — Progresso e conclusão (5)

### 10.1 — O progresso é concluídas sobre contadas, com subtarefas e sem canceladas, e 0% sem contadas; a tarefa com subtarefas calcula sobre elas, e sem subtarefas mostra 100% ou 0%

Fonte: texto da Feature. Teste: `test_RF10_01_formula_do_progresso` (`suite/test_h1_rf09_13.py`).

- **V1** O progresso do marco, da meta e do projeto é concluídas ÷ contadas, com subtarefas e sem canceladas
- **V2** Sem tarefas contadas o progresso é 0%, o marco não é concluído e a meta não é alcançada
- **V3** Tarefa sem subtarefas e subtarefa mostram 100% se concluídas e 0% caso contrário
- **V4** Tarefa com subtarefas mostra o progresso calculado sobre elas, sem as canceladas

### 10.2 — Cancelar a última tarefa não finalizada conclui o marco

Fonte: cenário RF10.1. Teste: `test_RF10_02_cancelar_ultima_nao_finalizada` (`suite/test_h1_rf09_13.py`).

- **V1** Cancelada a última tarefa não finalizada, o marco fica concluído, com 100% de progresso
- **V2** O progresso da meta é recalculado sem a tarefa cancelada

### 10.3 — Um marco só com canceladas deixa de ser concluído e volta a 0%

Fonte: cenário RF10.2. Teste: `test_RF10_03_marco_so_com_canceladas` (`suite/test_h1_rf09_13.py`).

- **V1** Cancelada a única tarefa contada, o marco deixa de ser concluído
- **V2** O progresso do marco volta a 0%

### 10.4 — A tarefa concluída com subtarefa pendente mostra 50%, e o marco não conclui

Fonte: cenário RF10.3. Teste: `test_RF10_04_concluida_com_subtarefa_pendente` (`suite/test_h1_rf09_13.py`).

- **V1** A mudança do pai para um status da categoria concluído é aceita
- **V2** O pai mostra 50% de progresso
- **V3** A subtarefa não finalizada mantém o status
- **V4** O marco não fica concluído, porque a subtarefa não finalizada é contada

### 10.5 — Reabertura automática nos três casos

Fonte: cenário RF10.4. Teste: `test_RF10_05_reabertura_automatica` (`suite/test_h1_rf09_13.py`).

- **V1** Uma tarefa concluída passa a um status iniciado: a meta deixa de ser alcançada e o marco de ser concluído
- **V2** Uma tarefa nova é adicionada: a meta deixa de ser alcançada e o marco de ser concluído
- **V3** Uma tarefa cancelada passa a um status não iniciado: a meta deixa de ser alcançada e o marco de ser concluído

## RF11 — Estados do marco (4)

### 11.1 — "Próximo" e "em andamento", por data e por tarefa iniciada

Fonte: texto da Feature. Teste: `test_RF11_01_proximo_e_em_andamento` (`suite/test_h1_rf09_13.py`).

- **V1** Início futuro e nenhuma tarefa iniciada: próximo
- **V2** Início hoje: em andamento
- **V3** Início futuro com uma tarefa em status iniciado: em andamento

### 11.2 — "Atrasado" (fim ontem sim, fim hoje não) e a prioridade concluído > atrasado > em risco

Fonte: texto da Feature. Teste: `test_RF11_02_atrasado_e_prioridade` (`suite/test_h1_rf09_13.py`).

- **V1** Fim ontem e não concluído: atrasado; fim hoje: não é atrasado
- **V2** Fim passado com todas as tarefas concluídas: concluído (prevalece sobre atrasado)
- **V3** Fim passado, não concluído e com dependência não concluída: atrasado (prevalece sobre em risco)

### 11.3 — "Em risco" nos limites de 74% e 75%

Fonte: cenário RF11.1. Teste: `test_RF11_03_em_risco_no_limite` (`suite/test_h1_rf09_13.py`).

- **V1** Dos marcos com 74% decorrido e progresso < 75%, 75% e < 75%, 75% e 75%, só o segundo está em risco

### 11.4 — "Em risco" por dependência, até o marco de que depende ser concluído

Fonte: cenário RF11.2. Teste: `test_RF11_04_dependencia_concluida` (`suite/test_h1_rf09_13.py`).

- **V1** M2 depende de M1 não concluído, com início chegado e menos de 75% decorrido: M2 está em risco
- **V2** Concluída a última tarefa contada de M1, M1 fica concluído
- **V3** M2 deixa de estar em risco e fica em andamento

## RF12 — Situação da meta (3)

### 12.1 — "No rumo" por padrão; "em risco" nos limites de 74% e 75%; "não alcançada" com o fim passado

Fonte: texto da Feature. Teste: `test_RF12_01_situacoes_por_data` (`suite/test_h1_rf09_13.py`).

- **V1** Uma meta nova, dentro do prazo, está no rumo
- **V2** Com 74% decorrido e < 75%, 75% e < 75%, 75% e 75%, só a segunda está em risco
- **V3** Fim ontem com progresso abaixo de 100%: não alcançada; fim hoje: não

### 12.2 — Uma meta "não alcançada" por data fica "alcançada" ao concluir as tarefas

Fonte: cenário RF12.1. Teste: `test_RF12_02_alcancada_depois_do_fim` (`suite/test_h1_rf09_13.py`).

- **V1** Com o fim passado e progresso abaixo de 100%, a meta está não alcançada
- **V2** Concluídas as tarefas contadas restantes, a meta fica alcançada

### 12.3 — A marcação manual prevalece, e desfazê-la devolve a situação calculada

Fonte: cenário RF12.2 + texto da Feature. Teste: `test_RF12_03_marcacao_manual` (`suite/test_h1_rf09_13.py`).

- **V1** Marcada manualmente pelo gerente, a meta fica não alcançada, mesmo com todas as tarefas concluídas depois
- **V2** Desfeita a marcação com tudo concluído, a meta fica alcançada
- **V3** Desfeita a marcação sem tudo concluído, a meta volta à situação calculada

## RF13 — Mudança de status (2)

### 13.1 — Tarefa sem responsável: ninguém muda o status; atribuir e mudar o status juntos é aceito

Fonte: texto da Feature. Teste: `test_RF13_01_status_sem_responsavel` (`suite/test_h1_rf09_13.py`).

- **V1** Numa tarefa sem responsável, a mudança de status é recusada para o Administrador, o gerente e o colaborador
- **V2** Uma atualização que atribui a tarefa e muda o status ao mesmo tempo é aceita (gerente; colaborador atribuindo a si)

### 13.2 — A tarefa de quem saiu mantém o status e fica travada até ser reatribuída

Fonte: cenário RF13.1. Teste: `test_RF13_02_tarefa_sem_responsavel_apos_saida` (`suite/test_h1_rf09_13.py`).

- **V1** Quando o colaborador sai do projeto, a tarefa mantém o status
- **V2** Ninguém muda o status enquanto ela está sem responsável
- **V3** Depois de atribuída de novo, a mudança de status é aceita

## RF14 — Resumo do projeto (3)

### 14.1 — O resumo traz as três razões, o progresso geral, os marcos por estado em grupo único, as sprints com indicadores e a equipe com papéis

Fonte: texto da Feature. Teste: `test_RF14_01_conteudo_do_resumo` (`suite/test_h1_rf14_21.py`).

- **V1** O resumo traz metas alcançadas/total, marcos concluídos/total, tarefas concluídas/contadas e o progresso geral
- **V2** Os marcos vêm agrupados por estado, cada um em exatamente um grupo
- **V3** Cada sprint vem com situação, progresso e concluídas/contadas, iguais aos da própria sprint
- **V4** A equipe lista os participantes com o papel de cada um

### 14.2 — Os números do resumo batem com a visão de metas e marcos e com a hierarquia

Fonte: cenário RF14.1. Teste: `test_RF14_02_mesmos_numeros_em_toda_consulta` (`suite/test_h1_rf14_21.py`).

- **V1** Os marcos concluídos do resumo são os mostrados como concluídos na visão de metas e marcos
- **V2** As tarefas concluídas e contadas do resumo batem com as tarefas e subtarefas da hierarquia

### 14.3 — As tarefas em "Blocked" e "Awaiting review" seguem em atenção depois de renomear o status

Fonte: cenário RF14.2. Teste: `test_RF14_03_atencao_apos_renomear` (`suite/test_h1_rf14_21.py`).

- **V1** As tarefas não finalizadas em Blocked e Awaiting review (inclusive subtarefas) estão em atenção, e as demais não
- **V2** Renomeado Blocked para Impeded, o resumo ainda lista todas elas

## RF15 — Visão de metas e marcos (1)

### 15.1 — A visão traz a contagem de metas por situação, cada meta com situação, progresso e marcos, e cada marco com progresso, estado, dependência, datas e dono

Fonte: texto da Feature. Teste: `test_RF15_01_visao_de_metas_e_marcos` (`suite/test_h1_rf14_21.py`).

- **V1** A visão mostra o número de metas em cada situação
- **V2** Cada meta vem com situação, progresso e seus marcos
- **V3** Cada marco vem com progresso, estado, o marco de que depende, datas de início e fim e dono

## RF16 — Visões de tarefas (5)

### 16.1 — O kanban segue os status do projeto, com a coluna nova e a vazia, e o cartão tem os 6 campos

Fonte: cenário RF16.1 + texto da Feature. Teste: `test_RF16_01_kanban_segue_os_status` (`suite/test_h1_rf14_21.py`).

- **V1** O kanban tem uma coluna por status, na ordem atual do projeto, incluindo o status novo e o vazio
- **V2** O cartão mostra ID, título, prioridade, marco, esforço e número de subtarefas

### 16.2 — Kanban por responsável depois de uma remoção, e por sprint, com a coluna "nenhum"

Fonte: cenário RF16.2 + texto da Feature. Teste: `test_RF16_02_kanban_agrupado` (`suite/test_h1_rf14_21.py`).

- **V1** Por responsável: uma coluna para cada responsável com tarefas e a coluna nenhum para as sem responsável
- **V2** Removido o colaborador, a coluna dele deixa de existir e as tarefas dele aparecem na coluna nenhum
- **V3** Por sprint: uma coluna para cada sprint com tarefas e a coluna nenhum para as sem sprint

### 16.3 — A lista tem as 9 colunas e ordena por ID, data de fim, prioridade e status

Fonte: cenário RF16.3 + texto da Feature. Teste: `test_RF16_03_lista_e_ordenacao` (`suite/test_h1_rf14_21.py`).

- **V1** A lista tem uma linha por tarefa, com ID, título, status, marco, prioridade, esforço, responsável, nº de subtarefas e data de fim
- **V2** A lista ordena por ID e por data de fim, em ordem crescente
- **V3** Por prioridade, as tarefas vão de Urgente a Alta, Média e Baixa
- **V4** Por status, seguem a ordem atual dos status do projeto

### 16.4 — O reagendamento em lote é tudo ou nada: o lote válido é aplicado com uma entrada de histórico por tarefa; o inválido (datas, limites do projeto ou permissão) não muda nada

Fonte: cenário RF16.4 + texto da Feature. Teste: `test_RF16_04_reagendamento_em_lote` (`suite/test_h1_rf14_21.py`).

- **V1** O lote válido (T1 com novo fim, T2 com novo início) é aplicado, com uma só entrada nova de histórico em cada tarefa
- **V2** O lote em que o início de T2 passaria do fim é recusado identificando T2, e T1 mantém as datas
- **V3** Um lote com data fora do projeto é recusado, e nenhuma tarefa muda
- **V4** O lote do colaborador só com tarefas dele é aceito; com uma tarefa alheia é recusado, e nada muda

### 16.5 — A hierarquia aninha as subtarefas, o cronograma mostra datas e dependências, e só a hierarquia inclui subtarefas

Fonte: texto da Feature. Teste: `test_RF16_05_hierarquia_e_cronograma` (`suite/test_h1_rf14_21.py`).

- **V1** A hierarquia mostra título, responsável, status, prioridade e esforço de cada tarefa, com as subtarefas sob o pai
- **V2** O cronograma mostra as tarefas com as datas de início e fim e as dependências entre elas
- **V3** O kanban, a lista e o cronograma não incluem subtarefas

## RF17 — Minhas demandas (2)

### 17.1 — As seções seguem as datas e as categorias, inclusive nos limites de "hoje"

Fonte: cenário RF17.1 + texto da Feature. Teste: `test_RF17_01_secoes_das_minhas_demandas` (`suite/test_h1_rf14_21.py`).

- **V1** A tarefa que terminou ontem está em atrasadas, e a que começa amanhã está em próximas
- **V2** A tarefa cancelada com fim passado não está em nenhuma seção nem conta como pendente
- **V3** A tarefa que termina hoje e a que começa hoje estão em outras pendentes

### 17.2 — Os três contadores; a subtarefa mostra o pai; só aparecem as tarefas do usuário no projeto

Fonte: texto da Feature. Teste: `test_RF17_02_contadores_e_subtarefas` (`suite/test_h1_rf14_21.py`).

- **V1** Os contadores: atribuídas (todas, em qualquer status), pendentes (as não finalizadas) e concluídas
- **V2** A subtarefa mostra o ID e o título do pai; o pai só é listado se também for do usuário
- **V3** Só aparecem as tarefas atribuídas ao usuário naquele projeto

## RF18 — Status das tarefas (4)

### 18.1 — Os seis status iniciais; o gerente cria, renomeia e reordena; o nome é único no projeto

Fonte: texto da Feature. Teste: `test_RF18_01_status_do_projeto` (`suite/test_h1_rf14_21.py`).

- **V1** Um projeto novo tem os seis status iniciais, na ordem e com as categorias do texto, e Open é o padrão
- **V2** O gerente cria, renomeia e reordena status
- **V3** Um nome repetido no projeto é recusado, ao criar e ao renomear; o mesmo nome em outro projeto é aceito

### 18.2 — Mudança do status padrão

Fonte: cenário RF18.1. Teste: `test_RF18_02_mudar_status_padrao` (`suite/test_h1_rf14_21.py`).

- **V1** Tornado Triage o status padrão, uma tarefa criada depois começa em Triage
- **V2** Open deixa de ser o padrão

### 18.3 — Só o status sem uso é excluído, e as recusas informam o motivo

Fonte: cenário RF18.2. Teste: `test_RF18_03_excluir_status` (`suite/test_h1_rf14_21.py`).

- **V1** Das três tentativas de exclusão (padrão, com tarefas, sem uso), só a do status sem uso é feita
- **V2** Cada recusa informa o motivo

### 18.4 — A mudança de categoria recalcula tudo sem mexer nas tarefas nem nos históricos

Fonte: cenário RF18.3. Teste: `test_RF18_04_mudar_categoria` (`suite/test_h1_rf14_21.py`).

- **V1** Mudada a categoria de Awaiting review para concluído, os marcos dessas tarefas ficam concluídos e a meta, alcançada
- **V2** As tarefas continuam em Awaiting review, sem entrada nova em seus históricos
- **V3** O resumo deixa de listá-las como precisando de atenção

## RF19 — Histórico (4)

### 19.1 — Há entrada para a criação, para cada campo alterado, para comentários e para dependências (nas duas tarefas), em ordem cronológica

Fonte: texto da Feature. Teste: `test_RF19_01_entradas_do_historico` (`suite/test_h1_rf14_21.py`).

- **V1** A criação da tarefa gera uma entrada com autor e data e hora
- **V2** Cada mudança de título, descrição, início, fim, prioridade, esforço, responsável, status, marco, pai e sprint gera uma entrada com autor, valor antigo e valor novo
- **V3** Comentário criado, editado e excluído gera uma entrada para cada ação
- **V4** Dependência adicionada e removida aparece no histórico das duas tarefas
- **V5** As entradas vêm em ordem cronológica

### 19.2 — O histórico não pode ser editado nem excluído, e é visível a quem vê a tarefa

Fonte: texto da Feature. Teste: `test_RF19_02_historico_imutavel_e_visivel` (`suite/test_h1_rf14_21.py`).

- **V1** Tentativas de alterar ou excluir o histórico (PUT, PATCH, DELETE e POST) são recusadas, e o histórico não muda
- **V2** O convidado e o colaborador veem o histórico de uma tarefa do projeto

### 19.3 — Uma entrada por campo alterado, e nenhuma quando nada muda

Fonte: cenário RF19.1. Teste: `test_RF19_03_uma_entrada_por_campo` (`suite/test_h1_rf14_21.py`).

- **V1** Prioridade e status mudados numa só atualização geram uma entrada cada, com o colaborador como autor e os valores antigo e novo
- **V2** A atualização seguinte, sem mudanças, não gera entrada

### 19.4 — A transferência de sprint registra a mudança só nas tarefas movidas

Fonte: cenário RF19.2. Teste: `test_RF19_04_transferencia_no_historico` (`suite/test_h1_rf14_21.py`).

- **V1** O histórico da tarefa A (não finalizada) registra a mudança de sprint de S1 para S2, com o gerente como autor
- **V2** O histórico da tarefa B (concluída) não tem entrada nova

## RF20 — Sprints (9)

### 20.1 — O gerente cria, edita e exclui sprint, inclusive fora das datas do projeto; situações planejada, atual, concluída e em risco no limite

Fonte: texto da Feature. Teste: `test_RF20_01_sprints_e_situacoes` (`suite/test_h1_rf14_21.py`).

- **V1** O gerente cria, edita e exclui sprint, inclusive com datas fora do período do projeto
- **V2** Início amanhã: planejada; início hoje ou fim hoje: atual; fim ontem: concluída
- **V3** Sprint atual com 74% decorrido e < 75%, 75% e < 75%, 75% e 75%: só a segunda está em risco

### 20.2 — A sprint concluída não é editada nem recebe tarefas (nem por transferência), mas tarefas saem dela; uma tarefa fica em só uma sprint

Fonte: texto da Feature. Teste: `test_RF20_02_sprint_concluida` (`suite/test_h1_rf14_21.py`).

- **V1** A sprint concluída não é editada e não recebe tarefas, nem diretamente nem por transferência
- **V2** Uma tarefa pode sair da sprint concluída
- **V3** Colocada em outra sprint, a tarefa sai da anterior

### 20.3 — A sprint mostra total, números por categoria e progresso; uma nova transferência substitui o instantâneo

Fonte: texto da Feature. Teste: `test_RF20_03_indicadores_e_instantaneo` (`suite/test_h1_rf14_21.py`).

- **V1** A sprint mostra o total de tarefas, o número em cada categoria e o progresso (subtarefas contam; canceladas fora do progresso)
- **V2** Uma nova transferência a partir da mesma sprint substitui o instantâneo

### 20.4 — O burndown em dias passados conta a tarefa como concluída a partir do dia em que foi concluída, e ignora as canceladas (com simulação de tempo)

Fonte: texto da Feature. Teste: `test_RF20_04_burndown_em_dias_passados` (`suite/test_h1_rf14_21.py`).

- **V1** No burndown, a tarefa concluída num dia deixa de ser pendente a partir daquele dia, e não nos dias anteriores
- **V2** As tarefas canceladas não são contadas no burndown

### 20.5 — Sobreposição de datas nos limites

Fonte: cenário RF20.1. Teste: `test_RF20_05_sobreposicao_no_limite` (`suite/test_h1_rf14_21.py`).

- **V1** Criar sprint começando no dia D, criar sprint que engloba S e editar T para começar em D são recusados
- **V2** A sprint de D + 1 até antes do início de T é criada

### 20.6 — A transferência move só as não finalizadas e congela os indicadores da origem

Fonte: cenário RF20.2. Teste: `test_RF20_06_transferencia_de_sprint_em_risco` (`suite/test_h1_rf14_21.py`).

- **V1** Só as tarefas das categorias não iniciada e iniciada vão para S2
- **V2** S1 passa a mostrar os indicadores do momento da transferência e continua em risco, mesmo que suas tarefas mudem depois
- **V3** O resumo mostra, para S1 e S2, os mesmos indicadores das próprias sprints

### 20.7 — Adicionar um marco a uma sprint

Fonte: cenário RF20.3. Teste: `test_RF20_07_marco_em_sprint` (`suite/test_h1_rf14_21.py`).

- **V1** Adicionado o marco M à sprint S2, todas as tarefas e subtarefas não finalizadas de M ficam em S2, inclusive as que estavam em S1
- **V2** As tarefas concluídas de M ficam onde estavam
- **V3** S1 deixa de contar as tarefas movidas, e S2 passa a contá-las

### 20.8 — Burndown depois de uma tarefa reaberta

Fonte: cenário RF20.4. Teste: `test_RF20_08_burndown_com_tarefa_reaberta` (`suite/test_h1_rf14_21.py`).

- **V1** O burndown tem uma entrada por dia, do início da sprint até hoje
- **V2** Todos os dias anteriores a hoje mostram todas as tarefas contadas como pendentes
- **V3** Hoje mostra uma tarefa pendente a menos

### 20.9 — Excluir uma sprint

Fonte: cenário RF20.5. Teste: `test_RF20_09_excluir_sprint` (`suite/test_h1_rf14_21.py`).

- **V1** Excluída a sprint S, suas tarefas continuam existindo, sem sprint, na coluna nenhum do kanban por sprint
- **V2** O histórico de cada tarefa registra a mudança de sprint de S para nenhuma, com o gerente como autor
- **V3** O resumo não lista mais S, e uma nova sprint pode ser criada nas datas que S tinha

## RF21 — Cópia entre projetos (2)

### 21.1 — A cópia de tarefa com subtarefas mantém os campos e deixa o original intacto; não leva dependências externas nem dono; subtarefa sozinha ou datas fora do destino são recusadas

Fonte: texto da Feature. Teste: `test_RF21_01_copia_de_tarefa` (`suite/test_h1_rf14_21.py`).

- **V1** A cópia de uma tarefa com subtarefas para um marco de outro projeto mantém título, descrição, datas, prioridade e esforço
- **V2** Os originais não mudam
- **V3** A cópia não leva dependências de tarefas não copiadas; o marco copiado não tem dono nem dependência de outro marco
- **V4** Copiar uma subtarefa sem o pai é recusado; com data fora do projeto de destino a cópia é recusada, nada é copiado e a resposta lista os itens

### 21.2 — Cópia de um marco para outro projeto

Fonte: cenário RF21.1. Teste: `test_RF21_02_copia_de_marco` (`suite/test_h1_rf14_21.py`).

- **V1** O projeto B recebe uma cópia do marco com as tarefas e subtarefas na mesma hierarquia e com as mesmas dependências entre elas
- **V2** As cópias não têm responsável, comentários nem sprint, começam no status padrão de B e recebem os próximos IDs de B
- **V3** O histórico de cada cópia contém só a criação, feita pelo Administrador
