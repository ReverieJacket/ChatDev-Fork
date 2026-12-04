"""Catálogo dos 80 critérios de aceitação medidos na H1.

Cada linha: id -> (fonte, título). A fonte é "T" (texto da Feature) ou "C n" (cenário RFxx.n do anexo);
"C n +T" é um cenário acrescido de regras do texto do mesmo RF.
"""

RFS = {
    "RF01": "Configuração inicial", "RF02": "Convite e ativação", "RF03": "Autenticação",
    "RF04": "Usuários da organização", "RF05": "Projetos", "RF06": "Perfil", "RF07": "Papéis e permissões",
    "RF08": "Participantes", "RF09": "Itens", "RF10": "Progresso e conclusão", "RF11": "Estados do marco",
    "RF12": "Situação da meta", "RF13": "Mudança de status", "RF14": "Resumo do projeto",
    "RF15": "Visão de metas e marcos", "RF16": "Visões de tarefas", "RF17": "Minhas demandas",
    "RF18": "Status das tarefas", "RF19": "Histórico", "RF20": "Sprints", "RF21": "Cópia entre projetos",
}

_C = """
01.1|T|Configuração válida é aceita, autentica o primeiro Administrador (ativo), e uma segunda configuração é recusada sem alterar nada
01.2|C 1|Configuração com senha fraca ou sem organização é recusada e nada é criado
02.1|T|O convite cria conta pendente e envia e-mail com quem convidou, a organização e o link na URL pública; o Administrador obtém o mesmo link
02.2|T|São recusados: convite para e-mail já ativo ou pendente, e ativação com senha que viola cada regra
02.3|C 2|A ativação autentica, coloca a pessoa nos dois projetos com o papel de cada um, e o link não funciona de novo
02.4|C 1|Convite cancelado: o link deixa de funcionar, a conta some da lista, e o e-mail pode ser convidado de novo com link novo
03.1|T|Login de usuário ativo devolve token que funciona; senha errada, conta pendente e conta excluída não fazem login
04.1|T|O Administrador lista usuários com papel e situação, adiciona Membro a projeto e muda seu papel; o único Administrador não se rebaixa nem se exclui
04.2|C 1|O promovido a Administrador age como gerente nos projetos A e B
04.3|C 2|O rebaixado perde B, suas tarefas lá ficam sem responsável, e em A volta a ser colaborador
04.4|C 3|O excluído não faz login, seu token é recusado, e suas tarefas ficam sem responsável com histórico de autoria do Administrador
04.5|C 4|O reconvidado participa só de B como convidado; as tarefas seguem sem responsável e o histórico antigo ainda o mostra como autor
05.1|T|O Administrador cria, o Administrador e o gerente editam, início depois do fim é recusado, e a exclusão esconde o projeto e seus itens
05.2|T|O responsável padrão aceita quem pode receber tarefas e recusa convidado e não participante
05.3|C 1|A mudança de datas que deixa itens de fora é recusada, e a resposta lista só esses itens
06.1|T|O usuário altera o nome; senha atual errada ou senha nova fraca é recusada; o e-mail não muda
06.2|C 1|Trocada a senha, a nova funciona, a antiga não, e o token anterior é recusado
07.1|T|O gerente cria, edita e exclui itens, muda o status de tarefa alheia e atribui a Administrador, gerente e colaborador; convidado e não participante são recusados
07.2|C 1|O gerente (Membro) remove participante, mas não adiciona, não muda papel e não exclui o projeto
07.3|T|O colaborador cria tarefa e subtarefa sob qualquer tarefa; edita, exclui e move entre sprints as suas e as sem responsável; muda o status das suas; atribui-se e remove-se
07.4|C 2|Reatribuída a tarefa, o colaborador perde o controle sobre ela, não a retoma, e ela sai das suas demandas
07.5|T|O convidado vê itens e histórico e comenta; quem vira convidado tem suas tarefas desatribuídas
08.1|C 1|Com papéis diferentes em A, B e C, cada projeto respeita o papel que a pessoa tem nele
08.2|C 2 +T|Removido de A: tarefas sem responsável, marco sem dono, tarefas de B intactas. Sair do projeto tem o mesmo efeito, e os comentários permanecem
09.1|T|Os quatro tipos de item são criados e aceitam comentário (o contador sobe); início depois do fim e datas fora do projeto são recusados, e datas iguais aos limites são aceitas
09.2|T|Dono de meta e de marco: gerente ou vazio, e esvazia quando a pessoa deixa de ser gerente. Marco depende de outro, nunca de si, e perde a dependência quando o outro é excluído
09.3|T|Tarefa: nasce no status padrão, mostra dependências dos dois lados e não depende de si. Subtarefa: fica no marco do pai, inclusive quando uma tarefa vira subtarefa
09.4|T|Item com filhos: sem confirmação, a exclusão é recusada e lista os filhos; com confirmação, exclui os descendentes
09.5|C 1|O ID de uma tarefa excluída não é reutilizado
09.6|C 2|Excluído um pré-requisito, as outras dependências permanecem
09.7|C 3|As seis hierarquias inválidas são recusadas, cada uma informando o motivo
09.8|C 4|A tarefa movida leva as subtarefas, e as contagens de M1, G1, M2 e G2 se ajustam
09.9|C 5|Excluída a última tarefa não finalizada, o marco fica concluído e os progressos são recalculados
09.10|C 6|Só o autor edita o comentário; o autor ou o gerente o exclui; o contador desce
09.11|C 7|A dependência registrada dos dois lados continua única, com uma entrada de histórico em cada tarefa
09.12|C 8|Responsável padrão nas três situações
10.1|T|O progresso é concluídas sobre contadas, com subtarefas e sem canceladas, e 0% sem contadas; a tarefa com subtarefas calcula sobre elas, e sem subtarefas mostra 100% ou 0%
10.2|C 1|Cancelar a última tarefa não finalizada conclui o marco
10.3|C 2|Um marco só com canceladas deixa de ser concluído e volta a 0%
10.4|C 3|A tarefa concluída com subtarefa pendente mostra 50%, e o marco não conclui
10.5|C 4|Reabertura automática nos três casos
11.1|T|"Próximo" e "em andamento", por data e por tarefa iniciada
11.2|T|"Atrasado" (fim ontem sim, fim hoje não) e a prioridade concluído > atrasado > em risco
11.3|C 1|"Em risco" nos limites de 74% e 75%
11.4|C 2|"Em risco" por dependência, até o marco de que depende ser concluído
12.1|T|"No rumo" por padrão; "em risco" nos limites de 74% e 75%; "não alcançada" com o fim passado
12.2|C 1|Uma meta "não alcançada" por data fica "alcançada" ao concluir as tarefas
12.3|C 2 +T|A marcação manual prevalece, e desfazê-la devolve a situação calculada
13.1|T|Tarefa sem responsável: ninguém muda o status; atribuir e mudar o status juntos é aceito
13.2|C 1|A tarefa de quem saiu mantém o status e fica travada até ser reatribuída
14.1|T|O resumo traz as três razões, o progresso geral, os marcos por estado em grupo único, as sprints com indicadores e a equipe com papéis
14.2|C 1|Os números do resumo batem com a visão de metas e marcos e com a hierarquia
14.3|C 2|As tarefas em "Blocked" e "Awaiting review" seguem em atenção depois de renomear o status
15.1|T|A visão traz a contagem de metas por situação, cada meta com situação, progresso e marcos, e cada marco com progresso, estado, dependência, datas e dono
16.1|C 1 +T|O kanban segue os status do projeto, com a coluna nova e a vazia, e o cartão tem os 6 campos
16.2|C 2 +T|Kanban por responsável depois de uma remoção, e por sprint, com a coluna "nenhum"
16.3|C 3 +T|A lista tem as 9 colunas e ordena por ID, data de fim, prioridade e status
16.4|C 4 +T|O reagendamento em lote é tudo ou nada: o lote válido é aplicado com uma entrada de histórico por tarefa; o inválido (datas, limites do projeto ou permissão) não muda nada
16.5|T|A hierarquia aninha as subtarefas, o cronograma mostra datas e dependências, e só a hierarquia inclui subtarefas
17.1|C 1 +T|As seções seguem as datas e as categorias, inclusive nos limites de "hoje"
17.2|T|Os três contadores; a subtarefa mostra o pai; só aparecem as tarefas do usuário no projeto
18.1|T|Os seis status iniciais; o gerente cria, renomeia e reordena; o nome é único no projeto
18.2|C 1|Mudança do status padrão
18.3|C 2|Só o status sem uso é excluído, e as recusas informam o motivo
18.4|C 3|A mudança de categoria recalcula tudo sem mexer nas tarefas nem nos históricos
19.1|T|Há entrada para a criação, para cada campo alterado, para comentários e para dependências (nas duas tarefas), em ordem cronológica
19.2|T|O histórico não pode ser editado nem excluído, e é visível a quem vê a tarefa
19.3|C 1|Uma entrada por campo alterado, e nenhuma quando nada muda
19.4|C 2|A transferência de sprint registra a mudança só nas tarefas movidas
20.1|T|O gerente cria, edita e exclui sprint, inclusive fora das datas do projeto; situações planejada, atual, concluída e em risco no limite
20.2|T|A sprint concluída não é editada nem recebe tarefas (nem por transferência), mas tarefas saem dela; uma tarefa fica em só uma sprint
20.3|T|A sprint mostra total, números por categoria e progresso; uma nova transferência substitui o instantâneo
20.4|T|O burndown em dias passados conta a tarefa como concluída a partir do dia em que foi concluída, e ignora as canceladas (com simulação de tempo)
20.5|C 1|Sobreposição de datas nos limites
20.6|C 2|A transferência move só as não finalizadas e congela os indicadores da origem
20.7|C 3|Adicionar um marco a uma sprint
20.8|C 4|Burndown depois de uma tarefa reaberta
20.9|C 5|Excluir uma sprint
21.1|T|A cópia de tarefa com subtarefas mantém os campos e deixa o original intacto; não leva dependências externas nem dono; subtarefa sozinha ou datas fora do destino são recusadas
21.2|C 1|Cópia de um marco para outro projeto
"""

CRITERIOS = {}
for _linha in _C.strip().splitlines():
    _id, _fonte, _titulo = _linha.split("|", 2)
    CRITERIOS[_id] = {"rf": "RF" + _id.split(".")[0], "fonte": _fonte, "titulo": _titulo}


def fonte_extenso(cid):
    c = CRITERIOS[cid]
    f = c["fonte"]
    if f == "T":
        return "texto da Feature"
    n = f.split()[1]
    return f"cenário {c['rf']}.{n}" + (" + texto da Feature" if f.endswith("+T") else "")
