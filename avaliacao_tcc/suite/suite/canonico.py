"""Vocabulário canônico da suíte: valores de domínio, operações e o tipo de cada operação.

O tipo de cada operação é definido AQUI (pela suíte), nunca pelo adaptador. Ele decide qual código de
sucesso o contrato exige (regra C2 do validador).
"""

DOMINIOS = {
    "papel_org": ["administrador", "membro"],
    "papel": ["gerente", "colaborador", "convidado"],
    "situacao_usuario": ["ativo", "pendente"],
    "prioridade": ["baixa", "media", "alta", "urgente"],
    "esforco": ["S", "M", "L", "XL"],
    "categoria": ["nao_iniciada", "iniciada", "concluida", "cancelada"],
    "estado_marco": ["proximo", "em_andamento", "em_risco", "atrasado", "concluido"],
    "situacao_meta": ["no_rumo", "em_risco", "nao_alcancada", "alcancada"],
    "situacao_sprint": ["planejada", "atual", "em_risco", "concluida"],
    "agrupar": ["status", "responsavel", "sprint"],
    "ordenar": ["id", "fim", "prioridade", "status"],
    "campo": ["criacao", "titulo", "descricao", "inicio", "fim", "prioridade", "esforco", "responsavel",
              "status", "pai", "marco", "dependencia", "sprint", "comentario"],
}

# Parâmetros de requisição cujo valor é traduzido pelo domínio de mesmo significado.
PARAM_DOMINIO = {"papel_org": "papel_org", "papel": "papel", "prioridade": "prioridade", "esforco": "esforco",
                 "categoria": "categoria", "agrupar": "agrupar", "ordenar": "ordenar"}

# Tipos de operação -> códigos de sucesso aceitos pelo contrato (seção 3 das API Conventions).
#   criacao      201 com corpo            leitura / atualizacao   200 com corpo
#   exclusao     204 vazio                acao                    200 com corpo ou 204 vazio
#   acao_cria    200/201 com corpo ou 204 vazio (o texto não diz se a ação cria um "novo objeto")
SUCESSO = {"criacao": {201}, "leitura": {200}, "atualizacao": {200}, "exclusao": {204},
           "acao": {200, 204}, "acao_cria": {200, 201, 204}}

_T = {"prioridade": "prioridade", "esforco": "esforco"}
_U = {"papel_org": "papel_org", "situacao": "situacao_usuario"}

# operação -> (tipo, {chave da resposta canônica: domínio})
OPS = {
    # acesso e organização
    "configurar": ("acao_cria", {}), "login": ("acao_cria", {}), "ativar_convite": ("acao_cria", {}),
    "convidar": ("criacao", {}), "obter_link_convite": ("leitura", {}), "cancelar_convite": ("acao", {}),
    "listar_usuarios": ("leitura", _U), "mudar_papel_org": ("atualizacao", {}), "excluir_usuario": ("exclusao", {}),
    "ver_perfil": ("leitura", {}), "editar_perfil": ("atualizacao", {}), "mudar_senha": ("acao", {}),
    # projeto e participantes
    "criar_projeto": ("criacao", {}), "listar_projetos": ("leitura", {}), "ver_projeto": ("leitura", {}),
    "editar_projeto": ("atualizacao", {}), "excluir_projeto": ("exclusao", {}),
    "adicionar_participante": ("acao_cria", {}), "mudar_papel_participante": ("atualizacao", {}),
    "remover_participante": ("acao", {}), "listar_participantes": ("leitura", {"papel": "papel"}), "sair_do_projeto": ("acao", {}),
    # metas e marcos
    "criar_meta": ("criacao", {}), "ver_meta": ("leitura", {"situacao": "situacao_meta"}),
    "editar_meta": ("atualizacao", {}), "excluir_meta": ("exclusao", {}),
    "marcar_meta_nao_alcancada": ("acao", {}), "desfazer_marcacao_meta": ("acao", {}),
    "criar_marco": ("criacao", {}), "ver_marco": ("leitura", {"estado": "estado_marco"}),
    "editar_marco": ("atualizacao", {}), "excluir_marco": ("exclusao", {}),
    # tarefas
    "criar_tarefa": ("criacao", {}), "ver_tarefa": ("leitura", _T), "editar_tarefa": ("atualizacao", {}),
    "mudar_status_tarefa": ("atualizacao", {}), "atribuir_tarefa": ("atualizacao", {}),
    "excluir_tarefa": ("exclusao", {}), "adicionar_dependencia": ("acao_cria", {}),
    "adicionar_prerequisito_de": ("acao_cria", {}), "remover_dependencia": ("acao", {}),
    "historico_tarefa": ("leitura", {"campo": "campo"}), "historico_entrada": ("leitura", {}),
    "definir_sprint_tarefa": ("atualizacao", {}), "remover_sprint_tarefa": ("acao", {}),
    # status
    "listar_status": ("leitura", {"categoria": "categoria"}), "criar_status": ("criacao", {}),
    "editar_status": ("atualizacao", {}), "excluir_status": ("exclusao", {}),
    "reordenar_status": ("acao", {}), "definir_status_padrao": ("acao", {}),
    # sprints
    "criar_sprint": ("criacao", {}), "ver_sprint": ("leitura", {"situacao": "situacao_sprint"}),
    "editar_sprint": ("atualizacao", {}), "excluir_sprint": ("exclusao", {}),
    "transferir_sprint": ("acao", {}), "adicionar_marco_sprint": ("acao", {}),
    # consultas
    "resumo": ("leitura", {"estado": "estado_marco", "situacao": "situacao_sprint", "papel": "papel"}),
    "metas_e_marcos": ("leitura", {"situacao": "situacao_meta", "estado": "estado_marco"}),
    "kanban": ("leitura", _T), "lista": ("leitura", _T), "hierarquia": ("leitura", _T),
    "cronograma": ("leitura", {}), "reagendar": ("acao", {}), "minhas_demandas": ("leitura", {}),
    # cópia
    "copiar_tarefa": ("criacao", {}), "copiar_marco": ("criacao", {}),
}
# Parâmetros de contexto: a suíte sempre os informa, e o adaptador pode ou não usá-los na rota.
CONTEXTO = {}
for _tipo in ("meta", "marco", "tarefa"):
    CONTEXTO[f"editar_comentario_{_tipo}"] = {_tipo}
    CONTEXTO[f"excluir_comentario_{_tipo}"] = {_tipo}
    OPS[f"comentar_{_tipo}"] = ("criacao", {})
    OPS[f"listar_comentarios_{_tipo}"] = ("leitura", {})
    OPS[f"editar_comentario_{_tipo}"] = ("atualizacao", {})
    OPS[f"excluir_comentario_{_tipo}"] = ("exclusao", {})
# Cópia: o projeto de origem também é informado (parâmetro "origem"); o adaptador o usa na rota se o app precisar.
CONTEXTO["copiar_tarefa"] = {"origem"}
CONTEXTO["copiar_marco"] = {"origem"}

# Situações de erro do contrato (seção 4) -> (status, code)
SITUACOES = {"not_authenticated": 401, "permission_denied": 403, "not_found": 404, "validation_error": 400,
             "conflict": 409}
