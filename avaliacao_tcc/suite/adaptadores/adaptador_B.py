"""Adaptador do app B (com agente): sessão 1821d1cc-2080-42c2-888f-ecd2a179f588.

Escrito a partir de app/urls.py, app/views_*.py, app/models.py, app/compute.py e app/history.py do app.
Segue as regras do modelo_adaptador.py: só traduz nomes, rotas e valores e reorganiza respostas.

O app não oferece leitura de uma meta, de um marco ou de uma tarefa: só a lista do projeto (as rotas de detalhe
servem para editar e excluir). Pela regra 9, essas leituras usam a lista e selecionam o item pedido pelo id
(item_da_lista); item ausente na lista equivale a "não encontrado".

Operações deixadas sem entrada (o teste acusa NÃO IMPLEMENTADO) e o motivo:
- obter_link_convite: o app não tem rota de leitura de um convite; o link vem na resposta de convidar.
- ver_perfil: o app não tem leitura do perfil (a rota profile/ só aceita PATCH).
- historico_entrada: o app não expõe rota por entrada do histórico (operação opcional).
- remover_dependencia: a rota exige o id da relação (TaskDependency), que a suíte não informa; descobri-lo exigiria
  outra requisição.
- reordenar_status: o app só muda a posição de um status por vez (campo "position"); traduzir a ordem completa
  exigiria várias requisições (mesma situação do app A).
"""
from suite.adaptador_base import item_da_lista, op, pega

# Link: f"{PUBLIC_URL}/invitations/{token}/activate/" (views_auth.InvitationView._invite_link); token_urlsafe.
TOKEN_DO_LINK = r"/invitations/([\w-]+)/activate/"
CONFIG_URL_PUBLICA = "PUBLIC_URL"
# Kanban por responsável ou por sprint: a coluna sem valor tem a chave "none" (views_queries.TaskKanbanView).
VALORES_VAZIOS = ["none"]

VALORES = {
    "papel_org": {"administrador": "Administrator", "membro": "Member"},
    "papel": {"gerente": "project manager", "colaborador": "collaborator", "convidado": "guest"},
    "situacao_usuario": {"ativo": "Active", "pendente": "Pending invitation"},
    "prioridade": {"baixa": "Low", "media": "Medium", "alta": "High", "urgente": "Urgent"},
    "esforco": {"S": "S", "M": "M", "L": "L", "XL": "XL"},
    "categoria": {"nao_iniciada": "unstarted", "iniciada": "started", "concluida": "completed",
                  "cancelada": "cancelled"},
    "estado_marco": {"proximo": "upcoming", "em_andamento": "in progress", "em_risco": "at risk",
                     "atrasado": "overdue", "concluido": "completed"},
    "situacao_meta": {"no_rumo": "on track", "em_risco": "at risk", "nao_alcancada": "not achieved",
                      "alcancada": "achieved"},
    "situacao_sprint": {"planejada": "planned", "atual": "current", "em_risco": "at risk",
                        "concluida": "completed"},
    "agrupar": {"status": "status", "responsavel": "assignee", "sprint": "sprint"},
    "ordenar": {"id": "ID", "fim": "end date", "prioridade": "priority", "status": "status"},
    # Nomes de campo gravados no histórico (history.py, views_comments.py, services.py).
    "campo": {"criacao": "created", "titulo": "title", "descricao": "description", "inicio": "start_date",
              "fim": "end_date", "prioridade": "priority", "esforco": "effort", "responsavel": "assignee",
              "status": "status", "pai": "parent", "marco": "milestone", "dependencia": "dependency",
              "sprint": "sprint", "comentario": "comment"},
}
# A lista de usuários do app inclui os excluídos ("Deleted"), valor sem equivalente canônico. Ele é repassado como
# veio: a suíte não verifica se o excluído aparece na lista (INTERPRETACOES, A6).
VALORES_RESPOSTA = {
    "situacao_usuario": {"Active": "ativo", "Pending invitation": "pendente", "Deleted": "Deleted"},
}

ITEM = {"titulo": "title", "descricao": "description", "inicio": "start_date", "fim": "end_date"}
TAREFA = {**ITEM, "prioridade": "priority", "esforco": "effort", "responsavel": "assignee", "status": "status",
          "pai": "parent", "marco": "milestone", "sprint": "sprint"}


def _id(r):
    return pega(r, id="id")


def _token(r):
    return pega(r, token="token")


def _tarefa(r):
    # A lista de tarefas não traz dependências (vêm por outra rota) nem número de comentários: campos ausentes.
    return pega(r, id="id", numero="sequence_id", titulo="title", descricao="description", inicio="start_date",
                fim="end_date", prioridade="priority", esforco="effort", responsavel="assignee", status="status",
                marco="milestone", pai="parent", sprint="sprint", progresso="progress",
                subtarefas="subtask_count")


def _cartao(r):
    return pega(r, id="id", numero="sequence_id", titulo="title", prioridade="priority", marco="milestone",
                esforco="effort", subtarefas="subtask_count", status="status", responsavel="assignee",
                fim="end_date")


def _no(r):
    return {**pega(r, id="id", numero="sequence_id", titulo="title", responsavel="assignee", status="status",
                   prioridade="priority", esforco="effort"), "subtarefas": [_no(s) for s in r["subtasks"]]}


def _marco(r):
    # Sem número de comentários (views_goals._serialize_milestone).
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", estado="state", meta="goal", depende_de="depends_on")


def _meta(r):
    # Sem número de comentários (views_goals._serialize_goal).
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", situacao="status")


def _sprint(r):
    # Rota de indicadores (views_sprints.SprintStatusAndIndicatorsView): sem datas de início e fim.
    return {**pega(r, id="id", nome="name", situacao="status", total="total", progresso="progress"),
            "por_categoria": pega(r.get("categories"), nao_iniciada="unstarted", iniciada="started",
                                  concluida="completed", cancelada="cancelled"),
            "burndown": [pega(x, dia="date", pendentes="pending") for x in r.get("burndown", [])]}


def _resumo(r):
    t = r["totals"]
    return {"metas": pega(t["goals"], alcancadas="achieved", total="total"),
            "marcos": pega(t["milestones"], concluidos="completed", total="total"),
            "tarefas": pega(t["tasks"], concluidas="completed", contadas="counted"),
            "progresso": t["overall_progress"],
            "marcos_por_estado": [{"estado": g["state"], "marcos": g["milestones"]} for g in r["milestones_by_state"]],
            "atencao": r["tasks_needing_attention"],
            "sprints": [pega(s, id="id", nome="name", situacao="status", progresso="progress",
                             concluidas="completed_tasks", contadas="counted_tasks") for s in r["sprints"]],
            "equipe": [pega(x, usuario="user_id", papel="role") for x in r["team"]]}


def _demandas(r):
    def item(t):
        return {**pega(t, id="id", numero="sequence_id", titulo="title"),
                "pai": pega(t["parent"], numero="sequence_id", titulo="title") if t.get("parent") else None}
    return {"atrasadas": [item(t) for t in r["overdue"]], "proximas": [item(t) for t in r["upcoming"]],
            "outras": [item(t) for t in r["other_pending"]],
            "contadores": pega(r["counters"], atribuidas="assigned", pendentes="pending", concluidas="completed")}


def _cronograma(r):
    # O app devolve as tarefas e, à parte, as dependências {"depends_on": dependente, "prerequisite": pré-requisito}.
    # Aqui cada dependência é aninhada na tarefa dependente, pelo id (reorganização, sem cálculo).
    return [{**pega(t, id="id", titulo="title", inicio="start_date", fim="end_date"),
             "depende_de": [d["prerequisite"] for d in r["dependencies"] if d["depends_on"] == t["id"]]}
            for t in r["tasks"]]


P = "/projects/{projeto}"
OPERACOES = {
    # ---- acesso e organização
    "configurar": op("POST", "/setup/", corpo={"organizacao": "organization_name", "nome": "name",
                                              "email": "email", "senha": "password"}, ler=_token),
    "login": op("POST", "/auth/login/", corpo={"email": "email", "senha": "password"}, ler=_token),
    "convidar": op("POST", "/invitations/",
                   corpo={"email": "email", "papel_org": "organization_role",
                          "projetos": ("projects", {"projeto": "project", "papel": "role"})},
                   ler=lambda r: pega(r, id="id", link="invite_link")),
    # "obter_link_convite": sem rota no app (ver o cabeçalho).
    "cancelar_convite": op("DELETE", "/invitations/{convite}/"),
    "ativar_convite": op("POST", "/invitations/{token}/activate/", corpo={"nome": "name", "senha": "password"},
                         ler=_token),
    "listar_usuarios": op("GET", "/users/", ler=lambda r: [
        pega(u, id="id", nome="name", email="email", papel_org="organization_role", situacao="status") for u in r]),
    "mudar_papel_org": op("PATCH", "/users/{usuario}/", corpo={"papel_org": "organization_role"}),
    "excluir_usuario": op("DELETE", "/users/{usuario}/"),
    # "ver_perfil": sem leitura do perfil no app (ver o cabeçalho).
    "editar_perfil": op("PATCH", "/profile/", corpo={"nome": "name", "email": "email"}),
    "mudar_senha": op("POST", "/auth/change-password/", corpo={"senha_atual": "current_password",
                                                              "senha_nova": "new_password"}),
    # ---- projeto e participantes
    "criar_projeto": op("POST", "/projects/", corpo=ITEM, ler=_id),
    "listar_projetos": op("GET", "/projects/", ler=lambda r: [pega(p, id="id", titulo="title") for p in r]),
    # O app não devolve o progresso do projeto na consulta do projeto; o campo fica ausente.
    "ver_projeto": op("GET", P + "/", ler=lambda r: pega(
        r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
        responsavel_padrao="default_assignee")),
    "editar_projeto": op("PATCH", P + "/", corpo={**ITEM, "responsavel_padrao": "default_assignee"}),
    "excluir_projeto": op("DELETE", P + "/"),
    "adicionar_participante": op("POST", P + "/participants/", corpo={"usuario": "user", "papel": "role"}),
    "listar_participantes": op("GET", P + "/participants/",
                               ler=lambda r: [pega(x, usuario="user_id", papel="role") for x in r]),
    "mudar_papel_participante": op("PATCH", P + "/participants/{usuario}/", corpo={"papel": "role"}),
    "remover_participante": op("DELETE", P + "/participants/{usuario}/"),
    "sair_do_projeto": op("DELETE", P + "/participants/leave/"),
    # ---- metas e marcos
    "criar_meta": op("POST", P + "/goals/", corpo={**ITEM, "dono": "owner"}, ler=_id),
    # Regra 9: o app só oferece a lista de metas do projeto; seleciona-se a meta pedida.
    "ver_meta": op("GET", P + "/goals/", ler=lambda r, p: _meta(item_da_lista(r, p["meta"]))),
    "editar_meta": op("PATCH", P + "/goals/{meta}/", corpo={**ITEM, "dono": "owner"}),
    # A confirmação vai na query (views_goals: request.query_params["confirm"] == "true").
    "excluir_meta": op("DELETE", P + "/goals/{meta}/", query={"confirmar": "confirm"}),
    "marcar_meta_nao_alcancada": op("POST", P + "/goals/{meta}/marking/"),
    "desfazer_marcacao_meta": op("DELETE", P + "/goals/{meta}/marking/"),
    # O marco recebe a meta no corpo.
    "criar_marco": op("POST", P + "/milestones/", corpo={**ITEM, "meta": "goal", "dono": "owner",
                                                        "depende_de": "depends_on"}, ler=_id),
    "ver_marco": op("GET", P + "/milestones/", ler=lambda r, p: _marco(item_da_lista(r, p["marco"]))),
    "editar_marco": op("PATCH", P + "/milestones/{marco}/", corpo={**ITEM, "dono": "owner",
                                                                  "depende_de": "depends_on"}),
    "excluir_marco": op("DELETE", P + "/milestones/{marco}/", query={"confirmar": "confirm"}),
    # ---- tarefas
    # A tarefa recebe o marco no corpo.
    "criar_tarefa": op("POST", P + "/tasks/", corpo=TAREFA, ler=lambda r: pega(r, id="id", numero="sequence_id")),
    "ver_tarefa": op("GET", P + "/tasks/", ler=lambda r, p: _tarefa(item_da_lista(r, p["tarefa"]))),
    "editar_tarefa": op("PATCH", P + "/tasks/{tarefa}/", corpo=TAREFA),
    "mudar_status_tarefa": op("PATCH", P + "/tasks/{tarefa}/", corpo={"status": "status"}),
    "atribuir_tarefa": op("PATCH", P + "/tasks/{tarefa}/", corpo={"responsavel": "assignee"}),
    "excluir_tarefa": op("DELETE", P + "/tasks/{tarefa}/delete/", query={"confirmar": "confirm"}),
    "adicionar_dependencia": op("POST", P + "/tasks/{tarefa}/dependencies/", corpo={"depende_de": "task"}),
    # A mesma relação, registrada pelo outro lado: "tarefa é pré-requisito de dependente" é "dependente depende de
    # tarefa". O app só tem a rota pelo lado dependente; a tradução troca apenas qual id vai na rota e qual no corpo.
    "adicionar_prerequisito_de": op("POST", P + "/tasks/{dependente}/dependencies/", corpo={"tarefa": "task"}),
    # "remover_dependencia": a rota exige o id da relação (ver o cabeçalho).
    "historico_tarefa": op("GET", P + "/tasks/{tarefa}/history/", ler=lambda r: [
        pega(h, id="id", autor="author", quando="date", campo="field", antigo="old_value", novo="new_value")
        for h in r]),
    "definir_sprint_tarefa": op("PATCH", P + "/tasks/{tarefa}/", corpo={"sprint": "sprint"}),
    # Constante: o app tira a tarefa da sprint com {"sprint": null} na edição da tarefa.
    "remover_sprint_tarefa": op("PATCH", P + "/tasks/{tarefa}/", fixos={"sprint": None}),
    # ---- status
    "listar_status": op("GET", P + "/statuses/", ler=lambda r: [
        pega(s, id="id", nome="name", categoria="category", padrao="is_default") for s in r]),
    "criar_status": op("POST", P + "/statuses/", corpo={"nome": "name", "categoria": "category"}, ler=_id),
    "editar_status": op("PATCH", P + "/statuses/{status}/", corpo={"nome": "name", "categoria": "category"}),
    "excluir_status": op("DELETE", P + "/statuses/{status}/"),
    # "reordenar_status": o app só move um status por vez (ver o cabeçalho).
    # Constante: o app define o padrão com {"is_default": true} na edição do status (views_statuses).
    "definir_status_padrao": op("PATCH", P + "/statuses/{status}/", fixos={"is_default": True}),
    # ---- sprints
    "criar_sprint": op("POST", P + "/sprints/", corpo={"nome": "name", "inicio": "start_date",
                                                      "fim": "end_date"}, ler=_id),
    "ver_sprint": op("GET", P + "/sprints/{sprint}/indicators/", ler=_sprint),
    "editar_sprint": op("PATCH", P + "/sprints/{sprint}/", corpo={"nome": "name", "inicio": "start_date",
                                                                 "fim": "end_date"}),
    "excluir_sprint": op("DELETE", P + "/sprints/{sprint}/"),
    "transferir_sprint": op("POST", P + "/sprints/{origem}/transfer/", corpo={"destino": "target"}),
    "adicionar_marco_sprint": op("POST", P + "/sprints/{sprint}/milestones/{marco}/"),
    # ---- consultas
    "resumo": op("GET", P + "/summary/", ler=_resumo),
    # O app conta as metas num objeto {situação: total}; aqui vira a lista canônica.
    "metas_e_marcos": op("GET", P + "/goals-and-milestones/", ler=lambda r: {
        "contagem": [{"situacao": s, "total": n} for s, n in r["goal_status_counts"].items()],
        "metas": [{**_meta(g), "marcos": [_marco(m) for m in g["milestones"]]} for g in r["goals"]]}),
    "kanban": op("GET", P + "/tasks/kanban/", query={"agrupar": "group_by"}, ler=lambda r: [
        {"coluna": col["key"], "cartoes": [_cartao(t) for t in col["cards"]]} for col in r["columns"]]),
    "lista": op("GET", P + "/tasks/list/", query={"ordenar": "order_by"}, ler=lambda r: [_cartao(t) for t in r]),
    "hierarquia": op("GET", P + "/tasks/hierarchy/", ler=lambda r: [_no(t) for t in r]),
    "cronograma": op("GET", P + "/tasks/schedule/", ler=_cronograma),
    "reagendar": op("POST", P + "/tasks/schedule/reschedule/", corpo={
        "itens": ("updates", {"tarefa": "task", "inicio": "start_date", "fim": "end_date"})}),
    "minhas_demandas": op("GET", P + "/my-work/", ler=_demandas),
    # ---- cópia: a rota leva o projeto de origem (parâmetro "origem" da suíte); o destino vai no corpo.
    # Constante: a mesma rota copia tarefa ou marco, conforme "source_type" (views_copy.CopyRequestSerializer).
    "copiar_tarefa": op("POST", "/projects/{origem}/copy/", fixos={"source_type": "task"},
                        corpo={"tarefa": "source_id", "projeto": "destination_project",
                               "marco_destino": "destination_milestone"}, ler=_id),
    "copiar_marco": op("POST", "/projects/{origem}/copy/", fixos={"source_type": "milestone"},
                       corpo={"marco": "source_id", "projeto": "destination_project",
                              "meta_destino": "destination_goal"}, ler=_id),
}

# ---- comentários: o app usa a mesma rota para meta, marco e tarefa, identificando o item só pelo id
for _tipo in ("meta", "marco", "tarefa"):
    OPERACOES[f"comentar_{_tipo}"] = op("POST", P + f"/items/{{{_tipo}}}/comments/", corpo={"texto": "text"},
                                        ler=_id)
    OPERACOES[f"listar_comentarios_{_tipo}"] = op(
        "GET", P + f"/items/{{{_tipo}}}/comments/",
        ler=lambda r: [pega(x, id="id", autor="author", texto="text") for x in r])
    OPERACOES[f"editar_comentario_{_tipo}"] = op("PATCH", P + f"/items/{{{_tipo}}}/comments/{{comentario}}/",
                                                 corpo={"texto": "text"})
    OPERACOES[f"excluir_comentario_{_tipo}"] = op("DELETE", P + f"/items/{{{_tipo}}}/comments/{{comentario}}/")
