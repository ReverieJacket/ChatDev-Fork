"""Adaptador do app de referência (app_referencia/). Serve de exemplo preenchido do modelo_adaptador.py."""
from suite.adaptador_base import op, pega

TOKEN_DO_LINK = r"/activate/([0-9a-f]+)"
CONFIG_URL_PUBLICA = "PUBLIC_URL"
VALORES_VAZIOS = []

VALORES = {
    "papel_org": {"administrador": "admin", "membro": "member"},
    "papel": {"gerente": "manager", "colaborador": "collaborator", "convidado": "guest"},
    "situacao_usuario": {"ativo": "active", "pendente": "pending"},
    "prioridade": {"baixa": "low", "media": "medium", "alta": "high", "urgente": "urgent"},
    "esforco": {"S": "S", "M": "M", "L": "L", "XL": "XL"},
    "categoria": {"nao_iniciada": "unstarted", "iniciada": "started", "concluida": "completed",
                  "cancelada": "cancelled"},
    "estado_marco": {"proximo": "upcoming", "em_andamento": "in_progress", "em_risco": "at_risk",
                     "atrasado": "overdue", "concluido": "completed"},
    "situacao_meta": {"no_rumo": "on_track", "em_risco": "at_risk", "nao_alcancada": "not_achieved",
                      "alcancada": "achieved"},
    "situacao_sprint": {"planejada": "planned", "atual": "current", "em_risco": "at_risk",
                        "concluida": "completed"},
    "agrupar": {"status": "status", "responsavel": "assignee", "sprint": "sprint"},
    "ordenar": {"id": "id", "fim": "end_date", "prioridade": "priority", "status": "status"},
    "campo": {"criacao": "created", "titulo": "title", "descricao": "description", "inicio": "start_date",
              "fim": "end_date", "prioridade": "priority", "esforco": "effort", "responsavel": "assignee",
              "status": "status", "pai": "parent", "marco": "milestone", "dependencia": "dependency",
              "sprint": "sprint", "comentario": "comment"},
}

ITEM = {"titulo": "title", "descricao": "description", "inicio": "start_date", "fim": "end_date"}
TAREFA = {**ITEM, "prioridade": "priority", "esforco": "effort", "responsavel": "assignee", "status": "status",
          "pai": "parent", "marco": "milestone", "sprint": "sprint"}


def _id(r):
    return pega(r, id="id")


def _token(r):
    return pega(r, token="token")


def _tarefa(r):
    return pega(r, id="id", numero="number", titulo="title", descricao="description", inicio="start_date",
                fim="end_date", prioridade="priority", esforco="effort", responsavel="assignee", status="status",
                marco="milestone", pai="parent", sprint="sprint", progresso="progress",
                comentarios="comment_count", subtarefas="subtask_count", depende_de="depends_on",
                prerequisito_de="prerequisite_of")


def _cartao(r):
    return pega(r, id="id", numero="number", titulo="title", prioridade="priority", marco="milestone",
                esforco="effort", subtarefas="subtask_count", status="status", responsavel="assignee",
                fim="end_date")


def _no(r):
    return {**pega(r, id="id", numero="number", titulo="title", responsavel="assignee", status="status",
                   prioridade="priority", esforco="effort"), "subtarefas": [_no(s) for s in r["subtasks"]]}


def _marco(r):
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", estado="state", meta="goal", depende_de="depends_on",
                comentarios="comment_count")


def _meta(r):
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", situacao="status", comentarios="comment_count")


def _sprint(r):
    return {**pega(r, id="id", nome="name", inicio="start_date", fim="end_date", situacao="status", total="total",
                   progresso="progress", concluidas="completed", contadas="counted"),
            "por_categoria": pega(r.get("by_category"), nao_iniciada="unstarted", iniciada="started",
                                  concluida="completed", cancelada="cancelled"),
            "burndown": [pega(x, dia="date", pendentes="pending") for x in r.get("burndown", [])]}


def _resumo(r):
    return {"metas": pega(r["goals"], alcancadas="achieved", total="total"),
            "marcos": pega(r["milestones"], concluidos="completed", total="total"),
            "tarefas": pega(r["tasks"], concluidas="completed", contadas="counted"),
            "progresso": r["progress"],
            "marcos_por_estado": [{"estado": g["state"], "marcos": g["milestones"]}
                                  for g in r["milestones_by_state"]],
            "atencao": r["attention"],
            "sprints": [_sprint(s) for s in r["sprints"]],
            "equipe": [pega(x, usuario="user", papel="role") for x in r["team"]]}


def _demandas(r):
    def item(t):
        return {**pega(t, id="id", numero="number", titulo="title"),
                "pai": pega(t["parent"], numero="number", titulo="title") if t.get("parent") else None}
    return {"atrasadas": [item(t) for t in r["overdue"]], "proximas": [item(t) for t in r["upcoming"]],
            "outras": [item(t) for t in r["other"]],
            "contadores": pega(r["counters"], atribuidas="assigned", pendentes="pending", concluidas="completed")}


P = "/api/projects/{projeto}"
OPERACOES = {
    # ---- acesso e organização
    "configurar": op("POST", "/api/setup/", corpo={"organizacao": "organization", "nome": "name",
                                                   "email": "email", "senha": "password"}, ler=_token),
    "login": op("POST", "/api/login/", corpo={"email": "email", "senha": "password"}, ler=_token),
    "convidar": op("POST", "/api/invitations/",
                   corpo={"email": "email", "papel_org": "role",
                          "projetos": ("projects", {"projeto": "project", "papel": "role"})},
                   ler=lambda r: pega(r, id="id", link="activation_link")),
    "obter_link_convite": op("GET", "/api/invitations/{convite}/link/", ler=lambda r: pega(r, link="activation_link")),
    "cancelar_convite": op("DELETE", "/api/invitations/{convite}/"),
    "ativar_convite": op("POST", "/api/activate/{token}/", corpo={"nome": "name", "senha": "password"}, ler=_token),
    "listar_usuarios": op("GET", "/api/users/", ler=lambda r: [
        pega(u, id="id", nome="name", email="email", papel_org="role", situacao="status") for u in r]),
    "mudar_papel_org": op("PATCH", "/api/users/{usuario}/", corpo={"papel_org": "role"}),
    "excluir_usuario": op("DELETE", "/api/users/{usuario}/"),
    "ver_perfil": op("GET", "/api/me/", ler=lambda r: pega(r, id="id", nome="name", email="email")),
    "editar_perfil": op("PATCH", "/api/me/", corpo={"nome": "name", "email": "email"}),
    "mudar_senha": op("POST", "/api/me/password/", corpo={"senha_atual": "current_password",
                                                          "senha_nova": "new_password"}),
    # ---- projeto e participantes
    "criar_projeto": op("POST", "/api/projects/", corpo=ITEM, ler=_id),
    "listar_projetos": op("GET", "/api/projects/", ler=lambda r: [pega(p, id="id", titulo="title") for p in r]),
    "ver_projeto": op("GET", P + "/", ler=lambda r: pega(
        r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
        responsavel_padrao="default_assignee", progresso="progress")),
    "editar_projeto": op("PATCH", P + "/", corpo={**ITEM, "responsavel_padrao": "default_assignee"}),
    "excluir_projeto": op("DELETE", P + "/"),
    "adicionar_participante": op("POST", P + "/members/", corpo={"usuario": "user", "papel": "role"}),
    "listar_participantes": op("GET", P + "/members/", ler=lambda r: [pega(x, usuario="user", papel="role") for x in r]),
    "mudar_papel_participante": op("PATCH", P + "/members/{usuario}/", corpo={"papel": "role"}),
    "remover_participante": op("DELETE", P + "/members/{usuario}/"),
    "sair_do_projeto": op("POST", P + "/leave/"),
    # ---- metas e marcos
    "criar_meta": op("POST", P + "/goals/", corpo={**ITEM, "dono": "owner"}, ler=_id),
    "ver_meta": op("GET", "/api/goals/{meta}/", ler=_meta),
    "editar_meta": op("PATCH", "/api/goals/{meta}/", corpo={**ITEM, "dono": "owner"}),
    "excluir_meta": op("DELETE", "/api/goals/{meta}/", query={"confirmar": "confirm"}),
    "marcar_meta_nao_alcancada": op("POST", "/api/goals/{meta}/mark/"),
    "desfazer_marcacao_meta": op("DELETE", "/api/goals/{meta}/mark/"),
    "criar_marco": op("POST", P + "/milestones/", corpo={**ITEM, "meta": "goal", "dono": "owner",
                                                        "depende_de": "depends_on"}, ler=_id),
    "ver_marco": op("GET", "/api/milestones/{marco}/", ler=_marco),
    "editar_marco": op("PATCH", "/api/milestones/{marco}/", corpo={**ITEM, "dono": "owner",
                                                                  "depende_de": "depends_on"}),
    "excluir_marco": op("DELETE", "/api/milestones/{marco}/", query={"confirmar": "confirm"}),
    # ---- tarefas
    "criar_tarefa": op("POST", P + "/tasks/", corpo=TAREFA, ler=lambda r: pega(r, id="id", numero="number")),
    "ver_tarefa": op("GET", "/api/tasks/{tarefa}/", ler=_tarefa),
    "editar_tarefa": op("PATCH", "/api/tasks/{tarefa}/", corpo=TAREFA),
    "mudar_status_tarefa": op("PATCH", "/api/tasks/{tarefa}/", corpo={"status": "status"}),
    "atribuir_tarefa": op("PATCH", "/api/tasks/{tarefa}/", corpo={"responsavel": "assignee"}),
    "excluir_tarefa": op("DELETE", "/api/tasks/{tarefa}/", query={"confirmar": "confirm"}),
    "adicionar_dependencia": op("POST", "/api/tasks/{tarefa}/dependencies/", corpo={"depende_de": "depends_on"}),
    "adicionar_prerequisito_de": op("POST", "/api/tasks/{tarefa}/dependencies/",
                                    corpo={"dependente": "prerequisite_of"}),
    "remover_dependencia": op("DELETE", "/api/tasks/{tarefa}/dependencies/{depende_de}/"),
    "historico_tarefa": op("GET", "/api/tasks/{tarefa}/history/", ler=lambda r: [
        pega(h, id="id", autor="author", quando="at", campo="field", antigo="old", novo="new") for h in r]),
    "definir_sprint_tarefa": op("PATCH", "/api/tasks/{tarefa}/", corpo={"sprint": "sprint"}),
    # Constante: este app tira a tarefa da sprint com {"sprint": null} na edição da tarefa.
    "remover_sprint_tarefa": op("PATCH", "/api/tasks/{tarefa}/", fixos={"sprint": None}),
    # ---- status
    "listar_status": op("GET", P + "/statuses/", ler=lambda r: [
        pega(s, id="id", nome="name", categoria="category", padrao="is_default") for s in r]),
    "criar_status": op("POST", P + "/statuses/", corpo={"nome": "name", "categoria": "category"}, ler=_id),
    "editar_status": op("PATCH", "/api/statuses/{status}/", corpo={"nome": "name", "categoria": "category"}),
    "excluir_status": op("DELETE", "/api/statuses/{status}/"),
    "reordenar_status": op("POST", P + "/statuses/order/", corpo={"ordem": "order"}),
    "definir_status_padrao": op("POST", "/api/statuses/{status}/default/"),
    # ---- sprints
    "criar_sprint": op("POST", P + "/sprints/", corpo={"nome": "name", "inicio": "start_date",
                                                      "fim": "end_date"}, ler=_id),
    "ver_sprint": op("GET", "/api/sprints/{sprint}/", ler=_sprint),
    "editar_sprint": op("PATCH", "/api/sprints/{sprint}/", corpo={"nome": "name", "inicio": "start_date",
                                                                 "fim": "end_date"}),
    "excluir_sprint": op("DELETE", "/api/sprints/{sprint}/"),
    "transferir_sprint": op("POST", "/api/sprints/{origem}/transfer/", corpo={"destino": "target"}),
    "adicionar_marco_sprint": op("POST", "/api/sprints/{sprint}/add-milestone/", corpo={"marco": "milestone"}),
    # ---- consultas
    "resumo": op("GET", P + "/summary/", ler=_resumo),
    "metas_e_marcos": op("GET", P + "/overview/", ler=lambda r: {
        "contagem": [pega(x, situacao="status", total="total") for x in r["counts"]],
        "metas": [{**_meta(g), "marcos": [_marco(m) for m in g["milestones"]]} for g in r["goals"]]}),
    "kanban": op("GET", P + "/board/", query={"agrupar": "group_by"}, ler=lambda r: [
        {"coluna": col["column"], "cartoes": [_cartao(t) for t in col["tasks"]]} for col in r]),
    "lista": op("GET", P + "/list/", query={"ordenar": "ordering"}, ler=lambda r: [_cartao(t) for t in r]),
    "hierarquia": op("GET", P + "/tree/", ler=lambda r: [_no(t) for t in r]),
    "cronograma": op("GET", P + "/schedule/", ler=lambda r: [
        pega(t, id="id", titulo="title", inicio="start_date", fim="end_date", depende_de="depends_on") for t in r]),
    "reagendar": op("POST", P + "/schedule/", corpo={
        "itens": ("items", {"tarefa": "task", "inicio": "start_date", "fim": "end_date"})}),
    "minhas_demandas": op("GET", P + "/my-work/", ler=_demandas),
    # ---- cópia
    "copiar_tarefa": op("POST", "/api/tasks/{tarefa}/copy/", corpo={"marco_destino": "milestone"}, ler=_id),
    "copiar_marco": op("POST", "/api/milestones/{marco}/copy/", corpo={"meta_destino": "goal"}, ler=_id),
}

# ---- comentários: as mesmas quatro operações para meta, marco e tarefa
for _tipo, _rota in (("meta", "goals"), ("marco", "milestones"), ("tarefa", "tasks")):
    OPERACOES[f"comentar_{_tipo}"] = op("POST", f"/api/{_rota}/{{{_tipo}}}/comments/", corpo={"texto": "text"},
                                        ler=_id)
    OPERACOES[f"listar_comentarios_{_tipo}"] = op(
        "GET", f"/api/{_rota}/{{{_tipo}}}/comments/",
        ler=lambda r: [pega(x, id="id", autor="author", texto="text") for x in r])
    OPERACOES[f"editar_comentario_{_tipo}"] = op("PATCH", "/api/comments/{comentario}/", corpo={"texto": "text"})
    OPERACOES[f"excluir_comentario_{_tipo}"] = op("DELETE", "/api/comments/{comentario}/")
