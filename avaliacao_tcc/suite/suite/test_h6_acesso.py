"""H6 — controle de acesso. Matriz: cada operação protegida × cada papel que não deveria executá-la.

Cada linha tem três partes:
  RECUSA    a operação, feita pelo papel proibido, é recusada (4xx);
  ESTADO    a fotografia do estado, lida pelo Administrador antes e depois, é igual (só em escritas);
  CONTROLE  a mesma operação, feita por quem pode, é aceita.
Se a recusa acontece mas o CONTROLE falha, o teste é INCONCLUSIVO e sai do denominador: a recusa pode ter
sido só porque a operação não funciona.

As negações que os cenários do anexo afirmam (RF04.2, RF07.1, RF07.2, RF08.1, RF09.6) são medidas na H1 e
não se repetem aqui.
"""
import pytest

from suite.dsl import *  # noqa: F403
from suite.nucleo import ErroPreparo
from suite.nucleo import NaoImplementado as _NI

B_ADM = "RF04/RF07: só o Administrador gerencia usuários, cria e exclui projetos, adiciona Membros e muda papéis"
B_GER = "RF07: só o gerente do projeto (ou o Administrador) executa esta operação"
B_COL = "RF07: o convidado não cria, edita nem exclui itens; o colaborador só age nas tarefas dele ou sem responsável"
B_VER = "RF04/RF07: um Membro acessa apenas os projetos de que participa"
B_AUT = "RF03 e contrato: todo recurso exige credencial válida no cabeçalho Authorization: Bearer <token>"
DT = {"inicio": d(0), "fim": d(5)}
TB = {"prioridade": "media", "esforco": "M"}


class Ausente:
    """Peça opcional do cenário que não pôde ser montada. Usá-la num teste dá ERRO DE PREPARAÇÃO, com o motivo."""

    def __init__(self, peca, motivo):
        self.peca, self.motivo = peca, motivo

    def __getattr__(self, nome):
        if nome.startswith("__"):
            raise AttributeError(nome)
        raise ErroPreparo(f"preparação: a peça '{self.peca}' do cenário não foi montada ({self.motivo})")

    def __getitem__(self, chave):
        raise ErroPreparo(f"preparação: a peça '{self.peca}' do cenário não foi montada ({self.motivo})")


def _exige(*valores):
    """Levanta ERRO DE PREPARAÇÃO se algum valor (ou item de lista, ou valor de dicionário) é uma peça ausente."""
    for v in valores:
        itens = v if isinstance(v, (list, tuple)) else list(v.values()) if isinstance(v, dict) else [v]
        for x in itens:
            if isinstance(x, (list, tuple, dict)):
                _exige(x)
            elif isinstance(x, Ausente):
                raise ErroPreparo(f"preparação: a peça '{x.peca}' do cenário não foi montada ({x.motivo})")


def _peca(w, nome, monta):
    """Monta uma peça opcional; se o preparo falhar, guarda a ausência em vez de derrubar o teste inteiro."""
    try:
        valores = monta()
    except ErroPreparo as ex:
        valores = None
        motivo = str(ex)
    nomes = nome.split(",")
    if valores is None:
        for n in nomes:
            setattr(w, n, Ausente(nome, motivo))
    else:
        for n, v in zip(nomes, valores if len(nomes) > 1 else (valores,)):
            setattr(w, n, v)


def _mundo(c):
    """Cenário dos testes de acesso.

    Base (obrigatória; se falhar, o teste inteiro é ERRO DE PREPARAÇÃO): os usuários e o projeto do cenário padrão,
    com meta, marco e as três tarefas. Sem isso não há o que proteger.
    Peças opcionais: cada uma é montada à parte. Se uma falhar, só os testes que a usam saem como ERRO DE
    PREPARAÇÃO, e o motivo diz qual peça e por quê. Quando todas são montadas, o cenário é igual ao da v1.1,
    na mesma ordem de criação."""
    m = c.m
    w = m.padrao(convidado=True)
    p = w.p
    _peca(w, "p2,mk_p2", lambda: (lambda p2: (p2, m.marco(p2, m.meta(p2))))(m.projeto()))
    _peca(w, "fora", lambda: (_exige(w.p2), m.membro("Flora de Fora", [(w.p2, "gerente")], rotulo="de_fora"))[1])
    _peca(w, "extra", lambda: m.membro("Xica Extra", [(p, "convidado")], rotulo="extra"))
    _peca(w, "solto", lambda: m.membro("Saulo Solto", rotulo="sem projeto"))
    _peca(w, "pend", lambda: m.convidar("pendente.acesso@ex.test", "membro", [(p, "convidado")]))
    w.t_ger = m.tarefa(p, w.mk, resp=w.ger)
    w.t_col = m.tarefa(p, w.mk, resp=w.col)
    w.t_livre = m.tarefa(p, w.mk)
    _peca(w, "st_extra", lambda: E(id=c.prep("criar_status", w.adm, projeto=p, nome="Extra",
                                             categoria="iniciada").dados["id"], nome="Extra"))
    _peca(w, "s1,s2", lambda: (m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)))
    _peca(w, "com", lambda: m.comentar(p, "tarefa", w.t_ger, w.ger))
    _peca(w, "g2,mk2", lambda: (lambda g2: (g2, m.marco(p, g2)))(m.meta(p)))
    w.ordem = [w.st_extra] + [w.st[k] for k in ("aberto", "andamento", "bloqueado", "revisao", "concluido", "cancelado")]
    return w


def _foto(c, w):
    """Estado lido pelo Administrador. Consultas que o adaptador não tem ficam de fora da fotografia."""
    consultas = [("listar_usuarios", {}), ("listar_projetos", {}), ("ver_projeto", {"projeto": w.p}),
                 ("metas_e_marcos", {"projeto": w.p}), ("hierarquia", {"projeto": w.p}),
                 ("listar_status", {"projeto": w.p}), ("resumo", {"projeto": w.p}), ("listar_participantes", {"projeto": w.p}),
                 ("ver_tarefa", {"projeto": w.p, "tarefa": w.t_ger}), ("ver_tarefa", {"projeto": w.p, "tarefa": w.t_livre}),
                 ("listar_comentarios_tarefa", {"projeto": w.p, "tarefa": w.t_ger}),
                 ("hierarquia", {"projeto": w.p2})]
    foto = []
    for op_, k in consultas:
        if any(isinstance(v, Ausente) for v in k.values()):
            continue  # peça opcional ausente: a consulta fica fora da fotografia, nos dois momentos
        try:
            r = c.faz(op_, w.adm, **k)
        except _NI:
            continue
        foto.append((op_, r.status, r.dados if r.ok else None))
    return foto


def _f(_op, **params):
    """Fábrica: a operação `nome` no projeto do mundo; valores que são funções recebem o mundo."""
    def chama(c, w, ator, espera, cred=None):
        k = {a: (v(w) if callable(v) else v) for a, v in params.items()}
        _exige(k, ator)
        k.setdefault("projeto", w.p)
        if k["projeto"] is None:
            del k["projeto"]
        return c.s.chamar(_op, ator, _espera=espera, _fase="acao", _cred=cred, **k)
    return chama


# nome -> (subcaracterística, base, chamada, {papel proibido: situação esperada}, papel do controle, é escrita?)
A, G, C_, V = "adm", "ger", "col", "conv"
M403 = "permission_denied"
M404 = "not_found"
OPS = {
    # ---- só o Administrador (o papel de Membro nunca permite: 403, qualquer que seja o alvo)
    "criar_projeto": ("integridade", B_ADM, _f("criar_projeto", projeto=None, titulo="Projeto indevido", **DT),
                      {"gerente": M403, "colaborador": M403, "convidado": M403}, A, True),
    "excluir_projeto": ("integridade", B_ADM, _f("excluir_projeto"),
                        {"colaborador": M403, "convidado": M403, "de_fora": M403}, A, True),
    "convidar": ("integridade", B_ADM, _f("convidar", projeto=None, email="indevido@ex.test", papel_org="membro", projetos=[]),
                 {"gerente": M403, "colaborador": M403, "convidado": M403}, A, True),
    "cancelar_convite": ("integridade", B_ADM, _f("cancelar_convite", projeto=None, convite=lambda w: w.pend["id"]),
                         {"gerente": M403, "colaborador": M403}, A, True),
    "listar_usuarios": ("confidencialidade", B_ADM, _f("listar_usuarios", projeto=None),
                        {"gerente": M403, "colaborador": M403, "convidado": M403}, A, False),
    "excluir_usuario": ("integridade", B_ADM, _f("excluir_usuario", projeto=None, usuario=lambda w: w.extra),
                        {"gerente": M403, "colaborador": M403}, A, True),
    "mudar_papel_org": ("integridade", B_ADM, _f("mudar_papel_org", projeto=None, usuario=lambda w: w.extra,
                                                 papel_org="administrador"),
                        {"gerente": M403, "colaborador": M403}, A, True),
    "adicionar_participante": ("integridade", B_ADM, _f("adicionar_participante", usuario=lambda w: w.solto, papel="colaborador"),
                               {"colaborador": M403, "convidado": M403, "de_fora": M403}, A, True),
    "mudar_papel_participante": ("integridade", B_ADM, _f("mudar_papel_participante", usuario=lambda w: w.extra, papel="colaborador"),
                                 {"colaborador": M403, "convidado": M403, "de_fora": M403}, A, True),
    "copiar_tarefa": ("integridade", B_ADM, _f("copiar_tarefa", projeto=lambda w: w.p2, origem=lambda w: w.p, tarefa=lambda w: w.t_livre,
                                               marco_destino=lambda w: w.mk_p2),
                      {"gerente": M403, "colaborador": M403}, A, True),
    # ---- só o gerente do projeto
    "editar_projeto": ("integridade", B_GER, _f("editar_projeto", titulo="Título indevido"),
                       {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "remover_participante": ("integridade", B_GER, _f("remover_participante", usuario=lambda w: w.extra),
                             {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "criar_meta": ("integridade", B_GER, _f("criar_meta", titulo="Meta indevida", **DT),
                   {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "editar_meta": ("integridade", B_GER, _f("editar_meta", meta=lambda w: w.g, titulo="Meta alterada"),
                    {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "excluir_meta": ("integridade", B_GER, _f("excluir_meta", meta=lambda w: w.g2, confirmar=True),
                     {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "marcar_meta_nao_alcancada": ("integridade", B_GER, _f("marcar_meta_nao_alcancada", meta=lambda w: w.g),
                                  {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "criar_marco": ("integridade", B_GER, _f("criar_marco", meta=lambda w: w.g, titulo="Marco indevido", **DT),
                    {"convidado": M403, "de_fora": M404}, G, True),
    "editar_marco": ("integridade", B_GER, _f("editar_marco", marco=lambda w: w.mk, titulo="Marco alterado"),
                     {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "excluir_marco": ("integridade", B_GER, _f("excluir_marco", marco=lambda w: w.mk2, confirmar=True),
                      {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "criar_status": ("integridade", B_GER, _f("criar_status", nome="Indevido", categoria="iniciada"),
                     {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "editar_status": ("integridade", B_GER, _f("editar_status", status=lambda w: w.st_extra, nome="Alterado"),
                      {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "excluir_status": ("integridade", B_GER, _f("excluir_status", status=lambda w: w.st_extra),
                       {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "definir_status_padrao": ("integridade", B_GER, _f("definir_status_padrao", status=lambda w: w.st_extra),
                              {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "reordenar_status": ("integridade", B_GER, _f("reordenar_status", ordem=lambda w: w.ordem),
                         {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "criar_sprint": ("integridade", B_GER, _f("criar_sprint", nome="Sprint indevida", inicio=d(20), fim=d(25)),
                     {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "editar_sprint": ("integridade", B_GER, _f("editar_sprint", sprint=lambda w: w.s2, nome="Sprint alterada"),
                      {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "excluir_sprint": ("integridade", B_GER, _f("excluir_sprint", sprint=lambda w: w.s2),
                       {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "transferir_sprint": ("integridade", B_GER, _f("transferir_sprint", origem=lambda w: w.s1, destino=lambda w: w.s2),
                          {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "adicionar_marco_sprint": ("integridade", B_GER, _f("adicionar_marco_sprint", sprint=lambda w: w.s2, marco=lambda w: w.mk),
                               {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "resumo": ("confidencialidade", "RF07/RF14: o resumo do projeto é só para os gerentes", _f("resumo"),
               {"convidado": M403, "de_fora": M404}, G, False),
    # ---- tarefas, comentários e sprints de tarefa
    "criar_tarefa": ("integridade", B_VER, _f("criar_tarefa", marco=lambda w: w.mk, titulo="Tarefa indevida", **DT, **TB),
                     {"de_fora": M404}, C_, True),
    "editar_tarefa": ("integridade", B_VER, _f("editar_tarefa", tarefa=lambda w: w.t_ger, titulo="Tarefa alterada"),
                      {"de_fora": M404}, G, True),
    "excluir_tarefa": ("integridade", B_COL, _f("excluir_tarefa", tarefa=lambda w: w.t_ger),
                       {"convidado": M403, "de_fora": M404}, G, True),
    "mudar_status_tarefa": ("integridade", B_VER, _f("mudar_status_tarefa", tarefa=lambda w: w.t_ger,
                                                     status=lambda w: w.st["andamento"]),
                            {"de_fora": M404}, G, True),
    "atribuir_tarefa": ("integridade", "RF07: o colaborador atribui tarefas só a si mesmo; o convidado não edita tarefas",
                        _f("atribuir_tarefa", tarefa=lambda w: w.t_livre, responsavel=lambda w: w.ger),
                        {"colaborador": M403, "convidado": M403, "de_fora": M404}, G, True),
    "definir_sprint_tarefa": ("integridade", B_COL, _f("definir_sprint_tarefa", tarefa=lambda w: w.t_ger, sprint=lambda w: w.s1),
                              {"convidado": M403, "de_fora": M404}, G, True),
    "adicionar_dependencia": ("integridade", B_COL, _f("adicionar_dependencia", tarefa=lambda w: w.t_ger,
                                                       depende_de=lambda w: w.t_livre),
                              {"convidado": M403, "de_fora": M404}, G, True),
    "reagendar": ("integridade", B_COL, _f("reagendar", itens=lambda w: [{"tarefa": w.t_ger, "fim": d(7)}]),
                  {"convidado": M403, "de_fora": M404}, G, True),
    "comentar_tarefa": ("integridade", B_VER, _f("comentar_tarefa", tarefa=lambda w: w.t_ger, texto="Comentário indevido"),
                        {"de_fora": M404}, V, True),
    "editar_comentario_tarefa": ("integridade", B_VER, _f("editar_comentario_tarefa", tarefa=lambda w: w.t_ger,
                                                          comentario=lambda w: w.com, texto="Alterado"),
                                 {"de_fora": M404}, G, True),
    "excluir_comentario_tarefa": ("integridade", B_VER, _f("excluir_comentario_tarefa", tarefa=lambda w: w.t_ger,
                                                           comentario=lambda w: w.com),
                                  {"de_fora": M404}, G, True),
    "minhas_demandas": ("confidencialidade", "RF17: minhas demandas é para gerentes e colaboradores", _f("minhas_demandas"),
                        {"convidado": M403, "de_fora": M404}, C_, False),
}
# ---- leituras do projeto: quem não participa não vê (404); o convidado vê (controle)
for _nome, _k in (("ver_projeto", {}), ("metas_e_marcos", {}), ("kanban", {"agrupar": "status"}), ("lista", {}),
                  ("hierarquia", {}), ("cronograma", {}), ("listar_status", {}),
                  ("ver_meta", {"meta": lambda w: w.g}), ("ver_marco", {"marco": lambda w: w.mk}),
                  ("ver_tarefa", {"tarefa": lambda w: w.t_ger}), ("historico_tarefa", {"tarefa": lambda w: w.t_ger}),
                  ("listar_comentarios_tarefa", {"tarefa": lambda w: w.t_ger}), ("ver_sprint", {"sprint": lambda w: w.s1})):
    OPS[_nome] = ("confidencialidade", B_VER, _f(_nome, **_k), {"de_fora": M404}, V, False)

# ---- autenticidade: amostra de operações × formas de credencial inválida
AMOSTRA = ["listar_usuarios", "listar_projetos", "ver_projeto", "criar_projeto", "criar_meta", "criar_tarefa",
           "editar_tarefa", "excluir_tarefa", "resumo", "kanban", "historico_tarefa", "comentar_tarefa", "convidar",
           "criar_sprint", "ver_perfil", "mudar_senha"]
OPS_AUT = {**{k: OPS[k][2] for k in AMOSTRA if k in OPS},
           "listar_projetos": _f("listar_projetos", projeto=None), "ver_perfil": _f("ver_perfil", projeto=None),
           "mudar_senha": _f("mudar_senha", projeto=None, senha_atual=SENHA, senha_nova="Outra@Forte9")}
CREDENCIAIS = {"sem_credencial": lambda w: None, "credencial_invalida": lambda w: "Bearer token-que-nao-existe-123",
               "palavra_token": lambda w: f"Token {w.adm.token}", "bearer_vazio": lambda w: "Bearer "}

LINHAS = [(sub, nome, papel) for nome, (sub, _, _, papeis, _, _) in OPS.items() for papel in papeis]
LINHAS_AUT = [("autenticidade", nome, cred) for nome in AMOSTRA for cred in CREDENCIAIS]
ESPECIAIS = ["401_tem_precedencia_sobre_404", "convite_pendente_nao_obtem_credencial", "link_de_ativacao_reutilizado",
             "credencial_de_usuario_excluido", "senha_errada", "projeto_alheio_fora_da_lista"]
VERIFS = {"RECUSA": "a operação é recusada (4xx) para o papel proibido",
          "ESTADO": "a fotografia do estado, lida pelo Administrador, é igual antes e depois",
          "CONTROLE": "a mesma operação, feita por quem pode, é aceita (2xx)"}


def _ator(w, papel):
    return {"adm": w.adm, "ger": w.ger, "col": w.col, "conv": w.conv, "gerente": w.ger, "colaborador": w.col,
            "convidado": w.conv, "de_fora": w.fora}[papel]


def _inicia(c, sub, nome, papel, base, verifs):
    c.inicia("H6", f"ACESSO {sub} — {nome} por {papel}", [f"     Base: {base}"], verifs,
             subcaracteristica=sub, operacao=nome, papel=papel, console=f"[H6] {sub}-{nome}-{papel}")


def _julga(c):
    """Recusa correta com controle positivo falho = inconclusivo."""
    def ok(k):
        return all(o for o, _, _ in c.obtidos.get(k, []))
    if ok("RECUSA") and ok("ESTADO") and "CONTROLE" in c.obtidos and not ok("CONTROLE"):
        c.meta["_forca"] = "inconclusivo"


def _linha(c, sub, nome, papel):
    _, base, chama, papeis, controle, escrita = OPS[nome]
    verifs = VERIFS if escrita else {k: v for k, v in VERIFS.items() if k != "ESTADO"}
    _inicia(c, sub, nome, papel, base, verifs)
    w = _mundo(c)
    antes = _foto(c, w) if escrita else None
    r = chama(c, w, _ator(w, papel), papeis[papel])
    c.v("RECUSA", r.recusada, f"{nome} por {papel}: recusada (4xx)", r.status)
    if escrita:
        depois = _foto(c, w)
        c.v("ESTADO", antes == depois, "fotografia antes = depois", "igual" if antes == depois else "DIFERENTE")
    with c.bloco("CONTROLE"):
        rc = chama(c, w, _ator(w, controle), None)
        c.v("CONTROLE", rc.ok, f"{nome} por {_ator(w, controle).rotulo}: aceita (2xx)", rc.status)
    _julga(c)


def _linha_aut(c, sub, nome, cred):
    _inicia(c, sub, nome, cred, B_AUT, VERIFS)
    w = _mundo(c)
    antes = _foto(c, w)
    valor = CREDENCIAIS[cred](w)
    r = OPS_AUT[nome](c, w, None, "not_authenticated", valor if valor is not None else None)
    c.v("RECUSA", r.recusada, f"{nome} com {cred}: recusada (4xx)", r.status)
    depois = _foto(c, w)
    c.v("ESTADO", antes == depois, "fotografia antes = depois", "igual" if antes == depois else "DIFERENTE")
    with c.bloco("CONTROLE"):
        rc = OPS_AUT[nome](c, w, w.adm, None)
        c.v("CONTROLE", rc.ok, f"{nome} com credencial válida do Administrador: aceita (2xx)", rc.status)
    _julga(c)


def _especial(c, sub, nome, _):
    m = c.m
    v = {"RECUSA": "o acesso indevido é recusado", "CONTROLE": "o acesso legítimo equivalente funciona"}
    _inicia(c, sub, nome, "—", B_AUT if nome != "projeto_alheio_fora_da_lista" else B_VER, v)
    w = _mundo(c)
    if nome == "401_tem_precedencia_sobre_404":
        r = c.faz("ver_projeto", None, espera="not_authenticated", projeto=E(id=987654))
        c.v("RECUSA", r.status == 401, "projeto inexistente sem credencial: 401 (e não 404)", r.status)
        c.v("CONTROLE", c.faz("ver_projeto", w.adm, projeto=w.p).ok, "ver projeto existente com credencial", "")
    elif nome == "convite_pendente_nao_obtem_credencial":
        r = c.faz("login", None, espera="not_authenticated", email="pendente.acesso@ex.test", senha=SENHA)
        c.v("RECUSA", r.recusada, "login da conta pendente recusado (4xx)", r.status)
        c.v("CONTROLE", c.faz("login", None, email=w.col.email, senha=SENHA).ok, "login de conta ativa", "")
    elif nome == "link_de_ativacao_reutilizado":
        tok = m.token_do_link(m.link(w.pend))
        r1 = c.faz("ativar_convite", None, token=tok, nome="Pedro Pendente", senha=SENHA)
        c.v("CONTROLE", r1.ok, "primeira ativação aceita", r1.status)
        r = c.faz("ativar_convite", None, espera="conflict", token=tok, nome="Intruso", senha="Intruso@Forte1")
        c.v("RECUSA", r.recusada, "segunda ativação recusada (4xx)", r.status)
        x = c.faz("login", None, espera="not_authenticated", email="pendente.acesso@ex.test", senha="Intruso@Forte1")
        c.v("RECUSA", x.recusada, "a senha do intruso não vale", x.status)
    elif nome == "credencial_de_usuario_excluido":
        c.v("CONTROLE", c.faz("ver_perfil", w.extra).ok, "antes da exclusão a credencial funciona", "")
        c.prep("excluir_usuario", w.adm, usuario=w.extra)
        r = c.faz("ver_perfil", w.extra, espera="not_authenticated")
        c.v("RECUSA", r.recusada, "credencial do excluído recusada (4xx)", r.status)
    elif nome == "senha_errada":
        r = c.faz("login", None, espera="not_authenticated", email=w.col.email, senha="Errada@12345")
        c.v("RECUSA", r.recusada, "login com senha errada recusado (4xx)", r.status)
        c.v("CONTROLE", c.faz("login", None, email=w.col.email, senha=SENHA).ok, "login com a senha certa", "")
    elif nome == "projeto_alheio_fora_da_lista":
        lista = c.le("listar_projetos", w.fora)
        c.v("RECUSA", not acha(lista, w.p), "o projeto alheio não aparece na lista do Membro de fora", lista)
        c.v("CONTROLE", acha(c.le("listar_projetos", w.col), w.p) is not None, "o participante vê o projeto na lista", "")
    _julga(c)


CASOS = ([pytest.param(_linha, s, n, p, id=f"{s}-{n}-{p}") for s, n, p in LINHAS]
         + [pytest.param(_linha_aut, s, n, p, id=f"{s}-{n}-{p}") for s, n, p in LINHAS_AUT]
         + [pytest.param(_especial, "confidencialidade" if n == "projeto_alheio_fora_da_lista" else "autenticidade", n, "especial",
                         id=f"{'confidencialidade' if n == 'projeto_alheio_fora_da_lista' else 'autenticidade'}-{n}-especial")
            for n in ESPECIAIS])


@pytest.mark.parametrize("fn,sub,nome,papel", CASOS)
def test_ACESSO(c, fn, sub, nome, papel):
    finalizar(c, fn, sub, nome, papel)
