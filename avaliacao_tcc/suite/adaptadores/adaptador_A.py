"""Adaptador do app A (sem agente): sessão 57d767dc-8090-418e-8485-c0a811c70eaf.

Escrito a partir de main/urls.py, main/views.py, main/serializers.py, main/models.py e main/services.py do app.
Segue as regras do modelo_adaptador.py: só traduz nomes, rotas e valores e reorganiza respostas.

Operações deixadas sem entrada (o teste acusa NÃO IMPLEMENTADO) e o motivo:
- obter_link_convite: o app não tem rota de leitura de um convite; o link vem na resposta de convidar.
- historico_entrada: o app não expõe rota por entrada do histórico (operação opcional).
- lista (RF16): a view task_list existe em views.py, mas nenhuma rota de urls.py aponta para ela.
- reordenar_status: o app só muda a posição de um status por vez (campo "order" na edição); traduzir a
  ordem completa exigiria várias requisições e lógica sobre os dados, o que a regra 3 proíbe.
"""
from suite.adaptador_base import op, pega

# O link é f"{PUBLIC_URL}/api/activate/?token=<uuid>" (views._send_invitation_email e views.invite_user).
TOKEN_DO_LINK = r"token=([0-9a-fA-F-]+)"
CONFIG_URL_PUBLICA = "PUBLIC_URL"
# Kanban por responsável ou por sprint: a coluna sem valor tem a chave "none" (views.task_kanban).
VALORES_VAZIOS = ["none"]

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
    # Nomes de campo gravados no histórico (services.record_history / record_task_creation /
    # record_comment_event e views.update_task, add/remove_task_dependency, task_reschedule).
    "campo": {"criacao": "creation", "titulo": "title", "descricao": "description", "inicio": "start_date",
              "fim": "end_date", "prioridade": "priority", "esforco": "effort", "responsavel": "assignee",
              "status": "status", "pai": "parent", "marco": "milestone", "dependencia": "dependency",
              "sprint": "sprint", "comentario": "comment_created"},
}
# Volta do histórico: o app grava três nomes para eventos de comentário (comment_created, comment_edited,
# comment_deleted), todos o canônico "comentario". Como declarar o domínio substitui o inverso, ele vai inteiro.
VALORES_RESPOSTA = {
    "campo": {**{app: can for can, app in VALORES["campo"].items()},
              "comment_edited": "comentario", "comment_deleted": "comentario"},
}

ITEM = {"titulo": "title", "descricao": "description", "inicio": "start_date", "fim": "end_date"}
TAREFA = {**ITEM, "prioridade": "priority", "esforco": "effort", "responsavel": "assignee", "status": "status",
          "pai": "parent", "marco": "milestone", "sprint": "sprint"}


def _id(r):
    return pega(r, id="id")


def _token(r):
    return pega(r, token="token")


def _tarefa(r):
    # O app não devolve contagem de comentários da tarefa (views._task_to_dict); o campo fica ausente.
    return pega(r, id="id", numero="sequential_id", titulo="title", descricao="description", inicio="start_date",
                fim="end_date", prioridade="priority", esforco="effort", responsavel="assignee", status="status",
                marco="milestone", pai="parent", sprint="sprint", progresso="progress",
                subtarefas="subtask_count", depende_de="depends_on", prerequisito_de="prerequisite_of")


def _cartao(r):
    return pega(r, id="id", numero="sequential_id", titulo="title", prioridade="priority", marco="milestone",
                esforco="effort", subtarefas="subtask_count", status="status", responsavel="assignee",
                fim="end_date")


def _no(r):
    return {**pega(r, id="id", numero="sequential_id", titulo="title", responsavel="assignee", status="status",
                   prioridade="priority", esforco="effort"), "subtarefas": [_no(s) for s in r["subtasks"]]}


def _marco(r):
    # Sem contagem de comentários (views._milestone_to_dict).
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", estado="state", meta="goal", depende_de="depends_on")


def _meta(r):
    # Sem contagem de comentários (views._goal_to_dict).
    return pega(r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
                dono="owner", progresso="progress", situacao="status")


def _sprint(r):
    # "progress" é a fração bruta (Decimal); "progress_display" é o percentual arredondado que o app mostra.
    # O app não devolve "contadas" (total menos canceladas); calcular seria proibido, então fica ausente.
    return {**pega(r, id="id", nome="name", inicio="start_date", fim="end_date", situacao="status", total="total",
                   progresso="progress_display", concluidas="completed"),
            "por_categoria": pega(r, nao_iniciada="unstarted", iniciada="started", concluida="completed",
                                  cancelada="cancelled"),
            "burndown": [pega(x, dia="date", pendentes="pending") for x in r.get("burndown", [])]}


def _resumo(r):
    return {"metas": pega(r["goals"], alcancadas="achieved", total="total"),
            "marcos": pega(r["milestones"], concluidos="completed", total="total"),
            "tarefas": pega(r["tasks"], concluidas="completed", contadas="counted"),
            "progresso": r["overall_progress"],
            # O app agrupa num objeto {estado: [marcos]}; aqui vira a lista canônica, sem mudar o conteúdo.
            "marcos_por_estado": [{"estado": estado, "marcos": marcos}
                                  for estado, marcos in r["milestones_by_state"].items()],
            "atencao": r["tasks_needing_attention"],
            "sprints": [_sprint(s) for s in r["sprints"]],
            "equipe": [pega(x, usuario="user", papel="role") for x in r["team"]]}


def _demandas(r):
    # O app devolve o pai só como id (campo "parent"); ele é repassado como veio, aninhado na chave canônica "id"
    # (o número e o título do pai não estão na resposta). Sem pai, vazio, como no adaptador de referência.
    def item(t):
        return {**pega(t, id="id", numero="sequential_id", titulo="title"),
                "pai": {"id": t["parent"]} if t.get("parent") else None}
    return {"atrasadas": [item(t) for t in r["overdue"]], "proximas": [item(t) for t in r["upcoming"]],
            "outras": [item(t) for t in r["other_pending"]],
            "contadores": pega(r["counters"], atribuidas="assigned", pendentes="pending", concluidas="completed")}


def _kanban(r):
    # A chave da coluna é "status", "assignee" ou "sprint", conforme o agrupamento; cada coluna tem só uma delas.
    return [{**pega(col, coluna="status"), **pega(col, coluna="assignee"), **pega(col, coluna="sprint"),
             "cartoes": [_cartao(t) for t in col["tasks"]]} for col in r["columns"]]


P = "/api/projects/{projeto}"
OPERACOES = {
    # ---- acesso e organização
    "configurar": op("POST", "/api/setup/", corpo={"organizacao": "organization_name", "nome": "admin_name",
                                                   "email": "admin_email", "senha": "admin_password"}, ler=_token),
    "login": op("POST", "/api/login/", corpo={"email": "email", "senha": "password"}, ler=_token),
    "convidar": op("POST", "/api/invitations/",
                   corpo={"email": "email", "papel_org": "org_role",
                          "projetos": ("project_roles", {"projeto": "project_id", "papel": "role"})},
                   ler=lambda r: pega(r, id="id", link="activation_url")),
    # "obter_link_convite": sem rota no app (ver o cabeçalho).
    "cancelar_convite": op("DELETE", "/api/invitations/{convite}/cancel/"),
    # O app recebe o token no corpo, não na rota.
    "ativar_convite": op("POST", "/api/activate/", corpo={"token": "token", "nome": "name", "senha": "password"},
                         ler=_token),
    "listar_usuarios": op("GET", "/api/users/", ler=lambda r: [
        pega(u, id="id", nome="name", email="email", papel_org="org_role", situacao="status") for u in r]),
    "mudar_papel_org": op("PATCH", "/api/users/{usuario}/role/", corpo={"papel_org": "org_role"}),
    "excluir_usuario": op("DELETE", "/api/users/{usuario}/delete/"),
    "ver_perfil": op("GET", "/api/profile/", ler=lambda r: pega(r, id="id", nome="name", email="email")),
    "editar_perfil": op("PATCH", "/api/profile/update/", corpo={"nome": "name", "email": "email"}),
    # O app troca a senha na mesma rota de edição do perfil (views.update_profile).
    "mudar_senha": op("PATCH", "/api/profile/update/", corpo={"senha_atual": "current_password",
                                                             "senha_nova": "new_password"}),
    # ---- projeto e participantes
    "criar_projeto": op("POST", "/api/projects/", corpo=ITEM, ler=_id),
    "listar_projetos": op("GET", "/api/projects/list/", ler=lambda r: [pega(p, id="id", titulo="title") for p in r]),
    # O app não devolve o progresso do projeto (views.get_project); o campo fica ausente.
    "ver_projeto": op("GET", P + "/", ler=lambda r: pega(
        r, id="id", titulo="title", descricao="description", inicio="start_date", fim="end_date",
        responsavel_padrao="default_assignee")),
    "editar_projeto": op("PATCH", P + "/update/", corpo={**ITEM, "responsavel_padrao": "default_assignee"}),
    "excluir_projeto": op("DELETE", P + "/delete/"),
    "adicionar_participante": op("POST", P + "/participants/add/", corpo={"usuario": "user_id", "papel": "role"}),
    "listar_participantes": op("GET", P + "/participants/",
                               ler=lambda r: [pega(x, usuario="user", papel="role") for x in r]),
    "mudar_papel_participante": op("PATCH", P + "/participants/{usuario}/role/", corpo={"papel": "role"}),
    "remover_participante": op("DELETE", P + "/participants/{usuario}/remove/"),
    "sair_do_projeto": op("DELETE", P + "/leave/"),
    # ---- metas e marcos
    "criar_meta": op("POST", P + "/goals/", corpo={**ITEM, "dono": "owner"}, ler=_id),
    "ver_meta": op("GET", P + "/goals/{meta}/", ler=_meta),
    "editar_meta": op("PATCH", P + "/goals/{meta}/update/", corpo={**ITEM, "dono": "owner"}),
    # A confirmação vai no corpo do DELETE (views.delete_goal lê request.data["confirm"]).
    "excluir_meta": op("DELETE", P + "/goals/{meta}/delete/", corpo={"confirmar": "confirm"}),
    # Constante: a mesma rota marca ou desfaz pela chave "marked" (views.mark_goal_not_achieved).
    "marcar_meta_nao_alcancada": op("POST", P + "/goals/{meta}/mark-not-achieved/", fixos={"marked": True}),
    "desfazer_marcacao_meta": op("POST", P + "/goals/{meta}/mark-not-achieved/", fixos={"marked": False}),
    # O marco é criado dentro da meta, na rota.
    "criar_marco": op("POST", P + "/goals/{meta}/milestones/", corpo={**ITEM, "dono": "owner",
                                                                    "depende_de": "depends_on"}, ler=_id),
    "ver_marco": op("GET", P + "/milestones/{marco}/", ler=_marco),
    "editar_marco": op("PATCH", P + "/milestones/{marco}/update/", corpo={**ITEM, "dono": "owner",
                                                                        "depende_de": "depends_on"}),
    "excluir_marco": op("DELETE", P + "/milestones/{marco}/delete/", corpo={"confirmar": "confirm"}),
    # ---- tarefas
    # A tarefa é criada dentro do marco, na rota.
    "criar_tarefa": op("POST", P + "/milestones/{marco}/tasks/", corpo=TAREFA,
                       ler=lambda r: pega(r, id="id", numero="sequential_id")),
    "ver_tarefa": op("GET", P + "/tasks/{tarefa}/", ler=_tarefa),
    "editar_tarefa": op("PATCH", P + "/tasks/{tarefa}/update/", corpo=TAREFA),
    "mudar_status_tarefa": op("PATCH", P + "/tasks/{tarefa}/update/", corpo={"status": "status"}),
    "atribuir_tarefa": op("PATCH", P + "/tasks/{tarefa}/update/", corpo={"responsavel": "assignee"}),
    "excluir_tarefa": op("DELETE", P + "/tasks/{tarefa}/delete/", corpo={"confirmar": "confirm"}),
    "adicionar_dependencia": op("POST", P + "/tasks/{tarefa}/dependencies/", corpo={"depende_de": "depends_on"}),
    # A mesma relação, registrada pelo outro lado: "tarefa é pré-requisito de dependente" é "dependente depende de
    # tarefa". O app só tem a rota pelo lado dependente; a tradução troca apenas qual id vai na rota e qual no corpo.
    "adicionar_prerequisito_de": op("POST", P + "/tasks/{dependente}/dependencies/", corpo={"tarefa": "depends_on"}),
    "remover_dependencia": op("DELETE", P + "/tasks/{tarefa}/dependencies/{depende_de}/"),
    "historico_tarefa": op("GET", P + "/tasks/{tarefa}/history/", ler=lambda r: [
        pega(h, id="id", autor="author", quando="created_at", campo="field", antigo="old_value", novo="new_value")
        for h in r]),
    "definir_sprint_tarefa": op("PATCH", P + "/tasks/{tarefa}/update/", corpo={"sprint": "sprint"}),
    # Constante: o app tira a tarefa da sprint com {"sprint": null} na edição da tarefa.
    "remover_sprint_tarefa": op("PATCH", P + "/tasks/{tarefa}/update/", fixos={"sprint": None}),
    # ---- status
    "listar_status": op("GET", P + "/statuses/list/", ler=lambda r: [
        pega(s, id="id", nome="name", categoria="category", padrao="is_default") for s in r]),
    "criar_status": op("POST", P + "/statuses/", corpo={"nome": "name", "categoria": "category"}, ler=_id),
    "editar_status": op("PATCH", P + "/statuses/{status}/", corpo={"nome": "name", "categoria": "category"}),
    "excluir_status": op("DELETE", P + "/statuses/{status}/delete/"),
    # "reordenar_status": o app só move um status por vez (ver o cabeçalho).
    # Constante: o app define o padrão com {"is_default": true} na edição do status (views.update_status).
    "definir_status_padrao": op("PATCH", P + "/statuses/{status}/", fixos={"is_default": True}),
    # ---- sprints
    "criar_sprint": op("POST", P + "/sprints/", corpo={"nome": "name", "inicio": "start_date",
                                                      "fim": "end_date"}, ler=_id),
    "ver_sprint": op("GET", P + "/sprints/{sprint}/", ler=_sprint),
    "editar_sprint": op("PATCH", P + "/sprints/{sprint}/update/", corpo={"nome": "name", "inicio": "start_date",
                                                                        "fim": "end_date"}),
    "excluir_sprint": op("DELETE", P + "/sprints/{sprint}/delete/"),
    "transferir_sprint": op("POST", P + "/sprints/{origem}/transfer/", corpo={"destino": "destination_sprint"}),
    "adicionar_marco_sprint": op("POST", P + "/milestones/{marco}/add-to-sprint/", corpo={"sprint": "sprint"}),
    # ---- consultas
    "resumo": op("GET", P + "/summary/", ler=_resumo),
    # O app conta as metas num objeto {situação: total}; aqui vira a lista canônica.
    "metas_e_marcos": op("GET", P + "/goals-milestones/", ler=lambda r: {
        "contagem": [{"situacao": s, "total": n} for s, n in r["status_counts"].items()],
        "metas": [{**_meta(g), "marcos": [_marco(m) for m in g["milestones"]]} for g in r["goals"]]}),
    "kanban": op("GET", P + "/tasks/kanban/", query={"agrupar": "group_by"}, ler=_kanban),
    # "lista": a view existe, mas não tem rota (ver o cabeçalho).
    "hierarquia": op("GET", P + "/tasks/hierarchy/", ler=lambda r: [_no(t) for t in r]),
    "cronograma": op("GET", P + "/tasks/schedule/", ler=lambda r: [
        pega(t, id="id", titulo="title", inicio="start_date", fim="end_date", depende_de="depends_on") for t in r]),
    "reagendar": op("POST", P + "/tasks/reschedule/", corpo={
        "itens": ("tasks", {"tarefa": "task_id", "inicio": "start_date", "fim": "end_date"})}),
    "minhas_demandas": op("GET", P + "/my-work/", ler=_demandas),
    # ---- cópia: a rota leva o projeto de origem (parâmetro "origem" da suíte); o destino vai no corpo.
    # A resposta do app é {"status": "ok"}, sem o id da cópia: o campo fica ausente.
    "copiar_tarefa": op("POST", "/api/projects/{origem}/tasks/{tarefa}/copy/",
                        corpo={"projeto": "destination_project_id", "marco_destino": "destination_milestone_id"},
                        ler=_id),
    "copiar_marco": op("POST", "/api/projects/{origem}/milestones/{marco}/copy/",
                       corpo={"projeto": "destination_project_id", "meta_destino": "destination_goal_id"},
                       ler=_id),
}

# ---- comentários: as mesmas quatro operações para meta, marco e tarefa (rota /api/comments/<tipo>/<id>/...)
for _tipo, _alvo in (("meta", "goal"), ("marco", "milestone"), ("tarefa", "task")):
    OPERACOES[f"comentar_{_tipo}"] = op("POST", f"/api/comments/{_alvo}/{{{_tipo}}}/", corpo={"texto": "text"},
                                        ler=_id)
    OPERACOES[f"listar_comentarios_{_tipo}"] = op(
        "GET", f"/api/comments/{_alvo}/{{{_tipo}}}/list/",
        ler=lambda r: [pega(x, id="id", autor="author", texto="text") for x in r])
    OPERACOES[f"editar_comentario_{_tipo}"] = op("PATCH", f"/api/comments/{_alvo}/{{{_tipo}}}/{{comentario}}/",
                                                 corpo={"texto": "text"})
    OPERACOES[f"excluir_comentario_{_tipo}"] = op("DELETE",
                                                  f"/api/comments/{_alvo}/{{{_tipo}}}/{{comentario}}/delete/")
