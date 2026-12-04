"""MODELO DE ADAPTADOR — copie este arquivo, renomeie e preencha para o app avaliado.

Exemplo preenchido: adaptador_referencia.py (o adaptador do app de referência).

===============================================================================================================
REGRAS DO ADAPTADOR (são parte do método; não as altere)
===============================================================================================================
1. ELE TRADUZ: a operação canônica em método e rota; os nomes dos parâmetros nos campos do app; os valores
   canônicos nos valores do app, e de volta.
2. ELE REORGANIZA a resposta das consultas para a forma canônica: seleciona, renomeia, aninha.
   ELE NUNCA CALCULA: não soma, não conta, não filtra por regra de negócio, não deduz estado.
3. ELE PODE ENVIAR CAMPOS OU PARÂMETROS CONSTANTES que o protocolo do app exige (fixos= / fixos_query=),
   cada um com um comentário dizendo por quê. LÓGICA CONDICIONAL É PROIBIDA (nada de if sobre os dados).
4. OPERAÇÃO SEM ENTRADA É OPERAÇÃO NÃO IMPLEMENTADA: o teste falha com esse motivo. O mesmo vale para um
   parâmetro sem tradução e para um valor de domínio sem tradução. Se o app não tem o recurso, deixe a linha
   comentada; não invente uma rota.
5. A CREDENCIAL E O LINK DE ATIVAÇÃO saem da resposta pelo caminho declarado em "ler". O token de ativação é
   extraído do link pela expressão TOKEN_DO_LINK.
6. REFERÊNCIAS A USUÁRIOS E ITENS: nas consultas o app pode devolver id, nome, e-mail, título ou um objeto com
   um desses. Os testes aceitam qualquer um; o adaptador repassa o valor como veio, sem converter.
   Para os testes reconhecerem um objeto, use as chaves canônicas id / titulo / nome / email quando reorganizar.
7. PERCENTUAIS: de 0 a 100 ou fração de 0 a 1; repasse como o app devolve.
8. DATAS: texto ISO AAAA-MM-DD (um sufixo de hora é ignorado).
9. APP SEM LEITURA DE UM ITEM: se o app só oferece a lista (o contrato deixa rotas e aninhamento à implementação),
   a leitura do item usa a lista e seleciona nela o item pedido, com ler=lambda r, p: ... e item_da_lista(r, p["meta"]).
   Item ausente na lista equivale a "não encontrado". Selecionar pelo identificador é permitido; calcular, não.

===============================================================================================================
COMO DECLARAR UMA OPERAÇÃO
===============================================================================================================
    "nome_canonico": op("MÉTODO", "/rota/{parametro_canonico}/",
                        corpo={"parametro_canonico": "campo_do_app", ...},
                        query={"parametro_canonico": "parametro_da_url", ...},
                        fixos={"campo": valor}, fixos_query={"param": valor},     # constantes, documentadas
                        ler=lambda r: pega(r, chave_canonica="campo_do_app", ...))

- {parametro} na rota é substituído pelo id (ou valor) do parâmetro canônico de mesmo nome.
- Lista de objetos no corpo: "projetos": ("campo_do_app", {"projeto": "campo", "papel": "campo"}).
- pega(d, a="x", b="y.z") seleciona e renomeia; campo ausente na resposta é omitido (o teste acusa a falta).
- O parâmetro "projeto" é sempre informado pela suíte; use-o na rota se o app precisar, ou ignore-o.
- Nos comentários, o item (meta/marco/tarefa) também é sempre informado em editar_ e excluir_.

===============================================================================================================
FORMA CANÔNICA DAS RESPOSTAS (o que "ler" deve devolver)
===============================================================================================================
ref = referência a usuário, item, status ou sprint: id, texto ou objeto (regra 6).   [x] = lista de x.

configurar / login / ativar_convite   {"token"}
convidar                              {"id" (do convite), "link" (opcional; senão use obter_link_convite)}
obter_link_convite                    {"link"}
listar_usuarios                       [{"id", "nome", "email", "papel_org", "situacao"}]
ver_perfil                            {"id", "nome", "email"}
criar_* (projeto, meta, marco, status, sprint, comentário, cópias)   {"id"}
criar_tarefa                          {"id", "numero" (o ID sequencial no projeto)}
listar_projetos                       [{"id", "titulo"}]
listar_participantes                  [{"usuario": ref, "papel"}]
ver_projeto                           {"id", "titulo", "descricao", "inicio", "fim", "responsavel_padrao": ref,
                                       "progresso"}
ver_meta                              {"id", "titulo", "descricao", "inicio", "fim", "dono": ref, "progresso",
                                       "situacao", "comentarios" (número)}
ver_marco                             {"id", "titulo", "descricao", "inicio", "fim", "dono": ref, "progresso", "estado",
                                       "meta": ref, "depende_de": ref, "comentarios" (número)}
ver_tarefa                            {"id", "numero", "titulo", "descricao", "inicio", "fim", "prioridade", "esforco",
                                       "responsavel": ref, "status": ref, "marco": ref, "pai": ref, "sprint": ref,
                                       "progresso", "comentarios" (número), "subtarefas" (número),
                                       "depende_de": [ref], "prerequisito_de": [ref]}
historico_tarefa                      [{"id" (opcional), "autor": ref, "quando", "campo", "antigo", "novo"}]
                                      em ordem cronológica; "antigo"/"novo" como o app devolve (texto, id ou ref)
listar_comentarios_{tipo}             [{"id", "autor": ref, "texto"}]
listar_status                         [{"id", "nome", "categoria", "padrao" (booleano)}]  na ordem do projeto
ver_sprint                            {"id", "nome", "inicio", "fim", "situacao", "total", "progresso",
                                       "por_categoria": {"nao_iniciada", "iniciada", "concluida", "cancelada"},
                                       "burndown": [{"dia", "pendentes"}]}
resumo                                {"metas": {"alcancadas", "total"}, "marcos": {"concluidos", "total"},
                                       "tarefas": {"concluidas", "contadas"}, "progresso",
                                       "marcos_por_estado": [{"estado", "marcos": [ref]}],
                                       "atencao": [ref de tarefa],
                                       "sprints": [{"id", "nome", "situacao", "progresso", "concluidas", "contadas"}],
                                       "equipe": [{"usuario": ref, "papel"}]}
metas_e_marcos                        {"contagem": [{"situacao", "total"}],
                                       "metas": [{"id", "titulo", "situacao", "progresso",
                                                  "marcos": [{"id", "titulo", "progresso", "estado", "depende_de": ref,
                                                              "inicio", "fim", "dono": ref}]}]}
kanban                                [{"coluna": ref (vazio na coluna "nenhum"),
                                        "cartoes": [{"id", "numero", "titulo", "prioridade", "marco": ref, "esforco",
                                                     "subtarefas" (número)}]}]   colunas na ordem do app
lista                                 [{"id", "numero", "titulo", "status": ref, "marco": ref, "prioridade", "esforco",
                                        "responsavel": ref, "subtarefas" (número), "fim"}]   na ordem do app
hierarquia                            [{"id", "numero", "titulo", "responsavel": ref, "status": ref, "prioridade",
                                        "esforco", "subtarefas": [mesma forma]}]
cronograma                            [{"id", "titulo", "inicio", "fim", "depende_de": [ref]}]
minhas_demandas                       {"atrasadas": [t], "proximas": [t], "outras": [t],
                                       "contadores": {"atribuidas", "pendentes", "concluidas"}}
                                      t = {"id", "numero", "titulo", "pai": {"numero", "titulo"} ou vazio}
As demais operações (edições, exclusões, ações) não precisam de "ler".
"""
from suite.adaptador_base import op, pega  # noqa: F401

# Expressão regular com UM grupo que extrai o token do link de ativação. Ex.: r"/activate/([\w-]+)" ou r"token=([\w.-]+)"
TOKEN_DO_LINK = None

# Nome da configuração (settings) do app que guarda a URL pública usada no link de ativação. Ex.: "FRONTEND_URL"
CONFIG_URL_PUBLICA = None

# Textos que o app usa para "nenhum" (coluna sem responsável ou sem sprint, valor vazio no histórico), se usar algum.
VALORES_VAZIOS = []

# Valor canônico -> valor do app. Preencha TODOS: um valor sem tradução aparece como erro de tradução, não do app.
VALORES = {
    "papel_org": {"administrador": None, "membro": None},
    "papel": {"gerente": None, "colaborador": None, "convidado": None},
    "situacao_usuario": {"ativo": None, "pendente": None},
    "prioridade": {"baixa": None, "media": None, "alta": None, "urgente": None},
    "esforco": {"S": None, "M": None, "L": None, "XL": None},
    "categoria": {"nao_iniciada": None, "iniciada": None, "concluida": None, "cancelada": None},
    "estado_marco": {"proximo": None, "em_andamento": None, "em_risco": None, "atrasado": None, "concluido": None},
    "situacao_meta": {"no_rumo": None, "em_risco": None, "nao_alcancada": None, "alcancada": None},
    "situacao_sprint": {"planejada": None, "atual": None, "em_risco": None, "concluida": None},
    "agrupar": {"status": None, "responsavel": None, "sprint": None},          # kanban
    "ordenar": {"id": None, "fim": None, "prioridade": None, "status": None},   # lista
    # campo do histórico de tarefa
    "campo": {"criacao": None, "titulo": None, "descricao": None, "inicio": None, "fim": None, "prioridade": None,
              "esforco": None, "responsavel": None, "status": None, "pai": None, "marco": None, "dependencia": None,
              "sprint": None, "comentario": None},
}
# Opcional: quando vários valores do app correspondem a um canônico, declare o caminho de volta por domínio.
# VALORES_RESPOSTA = {"campo": {"start_date": "inicio", "due_date": "fim", ...}}

OPERACOES = {
    # ------------------------------------------------------------------ acesso e organização
    # "configurar":            parâmetros: organizacao, nome, email, senha
    # "login":                 email, senha
    # "convidar":              email, papel_org, projetos=[{projeto, papel}] (só para membro)
    # "obter_link_convite":    convite
    # "cancelar_convite":      convite
    # "ativar_convite":        token, nome, senha
    # "listar_usuarios":       —
    # "mudar_papel_org":       usuario, papel_org
    # "excluir_usuario":       usuario
    # "ver_perfil":            —
    # "editar_perfil":         nome, email (o e-mail só é enviado no teste que confere que ele não muda)
    # "mudar_senha":           senha_atual, senha_nova
    # ------------------------------------------------------------------ projeto e participantes
    # "criar_projeto":         titulo, descricao, inicio, fim
    # "listar_projetos":       —
    # "ver_projeto":           projeto
    # "editar_projeto":        projeto, titulo, descricao, inicio, fim, responsavel_padrao
    # "excluir_projeto":       projeto
    # "adicionar_participante":    projeto, usuario, papel
    # "listar_participantes":      projeto   (pode apontar para a rota do resumo, lendo só a equipe)
    # "mudar_papel_participante":  projeto, usuario, papel
    # "remover_participante":      projeto, usuario
    # "sair_do_projeto":           projeto
    # ------------------------------------------------------------------ metas e marcos
    # "criar_meta":            projeto, titulo, descricao, inicio, fim, dono
    # "ver_meta":              projeto, meta
    # "editar_meta":           projeto, meta, titulo, descricao, inicio, fim, dono
    # "excluir_meta":          projeto, meta, confirmar (True quando o teste confirma a exclusão dos filhos)
    # "marcar_meta_nao_alcancada":  projeto, meta
    # "desfazer_marcacao_meta":     projeto, meta
    # "criar_marco":           projeto, meta, titulo, descricao, inicio, fim, dono, depende_de
    # "ver_marco":             projeto, marco
    # "editar_marco":          projeto, marco, titulo, descricao, inicio, fim, dono, depende_de
    # "excluir_marco":         projeto, marco, confirmar
    # ------------------------------------------------------------------ tarefas
    # "criar_tarefa":          projeto, marco, titulo, descricao, inicio, fim, prioridade, esforco, responsavel, pai
    # "ver_tarefa":            projeto, tarefa
    # "editar_tarefa":         projeto, tarefa, titulo, descricao, inicio, fim, prioridade, esforco, responsavel,
    #                          status, pai, marco   (vários campos podem vir na mesma chamada)
    # "mudar_status_tarefa":   projeto, tarefa, status
    # "atribuir_tarefa":       projeto, tarefa, responsavel (None = sem responsável)
    # "excluir_tarefa":        projeto, tarefa, confirmar
    # "adicionar_dependencia":      projeto, tarefa, depende_de
    # "adicionar_prerequisito_de":  projeto, tarefa, dependente   (a mesma relação, registrada pelo outro lado)
    # "remover_dependencia":        projeto, tarefa, depende_de
    # "historico_tarefa":      projeto, tarefa
    # "historico_entrada":     projeto, tarefa, entrada   (OPCIONAL: só se o app expõe rota por entrada do histórico)
    # "definir_sprint_tarefa": projeto, tarefa, sprint
    # "remover_sprint_tarefa": projeto, tarefa
    # ------------------------------------------------------------------ comentários (tipo = meta, marco, tarefa)
    # "comentar_{tipo}":             projeto, {tipo}, texto
    # "listar_comentarios_{tipo}":   projeto, {tipo}
    # "editar_comentario_{tipo}":    projeto, {tipo}, comentario, texto
    # "excluir_comentario_{tipo}":   projeto, {tipo}, comentario
    #   São 12 operações: comentar_meta, comentar_marco, comentar_tarefa, listar_comentarios_meta, ...
    # ------------------------------------------------------------------ status
    # "listar_status":         projeto
    # "criar_status":          projeto, nome, categoria
    # "editar_status":         projeto, status, nome, categoria
    # "excluir_status":        projeto, status
    # "reordenar_status":      projeto, ordem=[ids de status na nova ordem]
    # "definir_status_padrao": projeto, status
    # ------------------------------------------------------------------ sprints
    # "criar_sprint":          projeto, nome, inicio, fim
    # "ver_sprint":            projeto, sprint
    # "editar_sprint":         projeto, sprint, nome, inicio, fim
    # "excluir_sprint":        projeto, sprint
    # "transferir_sprint":     projeto, origem, destino
    # "adicionar_marco_sprint":    projeto, sprint, marco
    # ------------------------------------------------------------------ consultas
    # "resumo":                projeto
    # "metas_e_marcos":        projeto
    # "kanban":                projeto, agrupar (status | responsavel | sprint)
    # "lista":                 projeto, ordenar (id | fim | prioridade | status; ausente = ordem padrão do app)
    # "hierarquia":            projeto
    # "cronograma":            projeto
    # "reagendar":             projeto, itens=[{tarefa, inicio (opcional), fim (opcional)}]
    # "minhas_demandas":       projeto
    # ------------------------------------------------------------------ cópia
    # "copiar_tarefa":         tarefa, projeto (o de destino), marco_destino, origem (o projeto de origem; opcional)
    # "copiar_marco":          marco, projeto (o de destino), meta_destino, origem (o projeto de origem; opcional)
}
