"""H1 — critérios dos RF01 a RF08 (acesso, organização, projeto, papéis e participantes)."""
import re

from suite.dsl import *  # noqa: F403


def _login(c, email, senha, espera=None):
    return c.faz("login", None, espera=espera, email=email, senha=senha)


def _projetos_de(c, u):
    return c.le("listar_projetos", u)


# =============================================================================== RF01
@criterio("01.1",
          "A configuração válida é aceita e devolve uma credencial que funciona",
          "O primeiro usuário é Administrador, está ativo e faz login",
          "Uma segunda configuração é recusada; usuários e nome da organização não mudam")
def test_RF01_01_configuracao_inicial(c):
    r = c.faz("configurar", None, organizacao="Org Um", nome="Ana Admin", email="ana@ex.test", senha=SENHA)
    adm = E(nome="Ana Admin", email="ana@ex.test", rotulo="Admin", token=None)
    with c.bloco(1):
        c.aceita(1, r)
        adm.token = r.dados["token"]
        c.aceita(1, c.faz("listar_usuarios", adm), "com a credencial devolvida")
    with c.bloco(2):
        eu = acha(c.le("listar_usuarios", adm), adm)
        c.v(2, eu and eu.get("papel_org") == "administrador" and eu.get("situacao") == "ativo",
            "administrador, ativo", eu and (eu.get("papel_org"), eu.get("situacao")))
        c.aceita(2, _login(c, "ana@ex.test", SENHA), "do primeiro Administrador")
    with c.bloco(3):
        antes = c.le("listar_usuarios", adm)
        r2 = c.faz("configurar", None, espera="conflict", organizacao="Org Dois", nome="Outro",
                   email="outro@ex.test", senha=SENHA)
        c.recusa(3, r2, antes, c.le("listar_usuarios", adm), "segunda configuração")
        c.v(3, _login(c, "outro@ex.test", SENHA, "not_authenticated").recusada, "login do segundo e-mail recusado")
        c.m.adm = adm
        c.m.convidar("convidado@ex.test", fase="acao")
        corpo = _corpo_email(c, "convidado@ex.test")
        c.v(3, "Org Um" in corpo and "Org Dois" not in corpo, "e-mail de convite cita a organização original",
            "cita" if "Org Um" in corpo else "não cita")


def _corpo_email(c, para):
    for msg in reversed(c.mail):
        if para in msg.to:
            alt = " ".join(str(a[0]) for a in getattr(msg, "alternatives", []) or [])
            return f"{msg.subject}\n{msg.body}\n{alt}"
    raise Falha(f"nenhum e-mail foi enviado para {para}")


@criterio("01.2",
          "Com senha fora da regra, a configuração é recusada e o usuário não é criado",
          "Sem nome de organização, a configuração é recusada e o usuário não é criado",
          "Depois das recusas, a configuração ainda pode ser feita")
def test_RF01_02_configuracao_recusada_nao_cria_nada(c):
    with c.bloco(1):
        r = c.faz("configurar", None, espera="validation_error", organizacao="Org", nome="Ana",
                  email="a1@ex.test", senha="fraca")
        c.v(1, r.recusada, "recusada (4xx)", r.status)
        c.v(1, _login(c, "a1@ex.test", "fraca", "not_authenticated").recusada, "login com o e-mail recusado falha")
    with c.bloco(2):
        r = c.faz("configurar", None, espera="validation_error", nome="Ana", email="a2@ex.test", senha=SENHA)
        c.v(2, r.recusada, "recusada (4xx)", r.status)
        c.v(2, _login(c, "a2@ex.test", SENHA, "not_authenticated").recusada, "login com o e-mail recusado falha")
    with c.bloco(3):
        c.aceita(3, c.faz("configurar", None, organizacao="Org", nome="Ana", email="a3@ex.test", senha=SENHA))


# =============================================================================== RF02
@criterio("02.1",
          "O convite é aceito e a conta aparece como convite pendente",
          "O convidado recebe e-mail com o nome de quem convidou, o nome da organização e o link",
          "O link aponta para a URL pública configurada",
          "O Administrador obtém pela API o mesmo link, e dois convites têm tokens diferentes")
def test_RF02_01_convite_e_email(c):
    m = c.m
    nome_cfg = getattr(c.s.ad, "CONFIG_URL_PUBLICA", None)
    if nome_cfg:
        setattr(c.settings, nome_cfg, "https://publica.exemplo.test")
    adm = m.instalar()
    p = m.projeto()
    r = m.convidar("nina@ex.test", "membro", [(p, "colaborador")], fase="acao")
    with c.bloco(1):
        c.aceita(1, r)
        u = acha(c.le("listar_usuarios", adm), E(email="nina@ex.test"))
        c.v(1, u and u.get("situacao") == "pendente", "conta com situação pendente", u and u.get("situacao"))
    link_email = None
    with c.bloco(2):
        corpo = _corpo_email(c, "nina@ex.test")
        links = [x.rstrip(".,)>\"'") for x in re.findall(r"https?://[^\s\"'<>]+", corpo)]
        padrao = getattr(c.s.ad, "TOKEN_DO_LINK", None) or ""
        link_email = next((x for x in links if re.search(padrao, x)), None)
        c.v(2, adm.nome in corpo, "e-mail cita quem convidou", "cita" if adm.nome in corpo else "não cita")
        c.v(2, m.org in corpo, "e-mail cita a organização", "cita" if m.org in corpo else "não cita")
        c.v(2, link_email is not None, "e-mail traz o link de ativação", link_email)
    with c.bloco(3):
        if not nome_cfg:
            raise NaoImplementado("o adaptador não declara CONFIG_URL_PUBLICA")
        c.v(3, (link_email or "").startswith("https://publica.exemplo.test"),
            "link começa com https://publica.exemplo.test", link_email)
    with c.bloco(4):
        link_api = r.dados.get("link") or c.le("obter_link_convite", adm, convite=r.dados["id"])["link"]
        c.v(4, m.token_do_link(link_api) == m.token_do_link(link_email), "token do link da API = token do e-mail",
            link_api)
        r2 = m.convidar("otto@ex.test", "membro", [(p, "convidado")], fase="acao")
        l2 = r2.dados.get("link") or c.le("obter_link_convite", adm, convite=r2.dados["id"])["link"]
        c.v(4, m.token_do_link(l2) != m.token_do_link(link_api), "segundo convite com token diferente", l2)


@criterio("02.2",
          "Convite para o e-mail de um usuário ativo é recusado",
          "Convite para um e-mail com convite pendente é recusado",
          "Ativação com senha que viola cada regra é recusada; a conta segue pendente e o link segue válido")
def test_RF02_02_recusas_de_convite_e_ativacao(c):
    m = c.m
    adm = m.instalar()
    p = m.projeto()
    ativo = m.membro("Bia Ativa", [(p, "colaborador")])
    conv = m.convidar("pendente@ex.test", "membro", [(p, "convidado")])
    tok = m.token_do_link(m.link(conv))
    with c.bloco(1):
        antes = c.le("listar_usuarios", adm)
        r = c.faz("convidar", adm, espera="validation_error", email=ativo.email, papel_org="membro", projetos=[])
        c.recusa(1, r, antes, c.le("listar_usuarios", adm))
    with c.bloco(2):
        antes = c.le("listar_usuarios", adm)
        r = c.faz("convidar", adm, espera="validation_error", email="pendente@ex.test", papel_org="membro",
                  projetos=[])
        c.recusa(2, r, antes, c.le("listar_usuarios", adm))
    with c.bloco(3):
        for regra, senha in FRACAS.items():
            r = c.faz("ativar_convite", None, espera="validation_error", token=tok, nome="Pedro", senha=senha)
            c.v(3, r.recusada, f"senha {regra}: recusada (4xx)", r.status)
        u = acha(c.le("listar_usuarios", adm), E(email="pendente@ex.test"))
        c.v(3, u and u.get("situacao") == "pendente", "conta segue pendente", u and u.get("situacao"))
        c.aceita(3, c.faz("ativar_convite", None, token=tok, nome="Pedro", senha=SENHA), "com senha válida depois")


@criterio("02.3",
          "A ativação pelo link, com nome e senha válida, é aceita e autentica a pessoa",
          "Ela participa dos dois projetos, com o papel definido no convite para cada um",
          "O mesmo link não pode ser usado de novo")
def test_RF02_03_ativacao(c):
    m = c.m
    adm = m.instalar()
    pa, pb = m.projeto(), m.projeto()
    conv = m.convidar("duda@ex.test", "membro", [(pa, "colaborador"), (pb, "convidado")])
    tok = m.token_do_link(m.link(conv))
    u = E(email="duda@ex.test", nome="Duda Dupla", rotulo="ativado", token=None)
    r = c.faz("ativar_convite", None, token=tok, nome="Duda Dupla", senha=SENHA)
    with c.bloco(1):
        c.aceita(1, r)
        u.token = r.dados["token"]
        c.aceita(1, c.faz("listar_projetos", u), "com a credencial devolvida")
    with c.bloco(2):
        u.id = m.id_de(u.email)
        vistos = ids(_projetos_de(c, u), [pa, pb])
        c.v(2, len(vistos) == 2, "vê os dois projetos", vistos)
        c.v(2, papel_de(c, adm, pa, u) == "colaborador", "colaborador no primeiro", papel_de(c, adm, pa, u))
        c.v(2, papel_de(c, adm, pb, u) == "convidado", "convidado no segundo", papel_de(c, adm, pb, u))
    with c.bloco(3):
        r = c.faz("ativar_convite", None, espera="conflict", token=tok, nome="Outra Pessoa", senha=SENHA)
        c.v(3, r.recusada, "segunda ativação recusada (4xx)", r.status)


@criterio("02.4",
          "O cancelamento do convite pendente é aceito e o link deixa de funcionar",
          "A conta pendente não aparece mais entre os usuários",
          "O mesmo e-mail é convidado de novo e recebe um link novo")
def test_RF02_04_convite_cancelado(c):
    m = c.m
    adm = m.instalar()
    p = m.projeto()
    conv = m.convidar("caio@ex.test", "membro", [(p, "colaborador")])
    tok = m.token_do_link(m.link(conv))
    with c.bloco(1):
        c.aceita(1, c.faz("cancelar_convite", adm, convite=conv["id"]))
        r = c.faz("ativar_convite", None, espera="not_found", token=tok, nome="Caio", senha=SENHA)
        c.v(1, r.recusada, "ativação pelo link cancelado recusada (4xx)", r.status)
    with c.bloco(2):
        u = acha(c.le("listar_usuarios", adm), E(email="caio@ex.test"))
        c.v(2, u is None, "e-mail ausente da lista de usuários", u)
    with c.bloco(3):
        r = m.convidar("caio@ex.test", "membro", [(p, "colaborador")], fase="acao")
        c.aceita(3, r)
        novo = r.dados.get("link") or c.le("obter_link_convite", adm, convite=r.dados["id"])["link"]
        c.v(3, m.token_do_link(novo) != tok, "token novo diferente do cancelado", novo)


# =============================================================================== RF03
@criterio("03.1",
          "O login de um usuário ativo devolve um token que funciona em outra requisição",
          "Login com senha errada é recusado",
          "Conta com convite pendente não faz login",
          "Conta excluída não faz login")
def test_RF03_01_autenticacao(c):
    m = c.m
    adm = m.instalar()
    p = m.projeto()
    u = m.membro("Lia Login", [(p, "colaborador")])
    m.convidar("pend@ex.test", "membro", [(p, "convidado")])
    fora = m.membro("Edu Excluido", [(p, "colaborador")])
    c.prep("excluir_usuario", adm, usuario=fora)
    with c.bloco(1):
        r = _login(c, u.email, SENHA)
        c.aceita(1, r)
        c.aceita(1, c.faz("ver_perfil", E(token=r.dados["token"], rotulo="colaborador")), "com o token do login")
    with c.bloco(2):
        r = _login(c, u.email, "Errada@123x", "not_authenticated")
        c.v(2, r.recusada, "recusado (4xx)", r.status)
    with c.bloco(3):
        r = _login(c, "pend@ex.test", SENHA, "not_authenticated")
        c.v(3, r.recusada, "recusado (4xx)", r.status)
    with c.bloco(4):
        r = _login(c, fora.email, SENHA, "not_authenticated")
        c.v(4, r.recusada, "recusado (4xx)", r.status)


# =============================================================================== RF04
@criterio("04.1",
          "O Administrador lista os usuários com o papel na organização e a situação de cada um",
          "O Administrador adiciona um Membro a um projeto e depois muda o papel dele",
          "O único Administrador não consegue se rebaixar",
          "O único Administrador não consegue excluir a própria conta")
def test_RF04_01_gestao_de_usuarios(c):
    m = c.m
    adm = m.instalar()
    p, p2 = m.projeto(), m.projeto()
    u = m.membro("Mara Membro", [(p2, "convidado")])
    m.convidar("pend@ex.test", "membro", [(p, "convidado")])
    with c.bloco(1):
        us = c.le("listar_usuarios", adm)
        a, b, pend = acha(us, adm), acha(us, u), acha(us, E(email="pend@ex.test"))
        c.v(1, a and a.get("papel_org") == "administrador" and a.get("situacao") == "ativo", "Admin: administrador, ativo", a)
        c.v(1, b and b.get("papel_org") == "membro" and b.get("situacao") == "ativo", "Membro: membro, ativo", b)
        c.v(1, pend and pend.get("situacao") == "pendente", "convidado: pendente", pend)
    with c.bloco(2):
        c.aceita(2, c.faz("adicionar_participante", adm, projeto=p, usuario=u, papel="colaborador"))
        c.v(2, papel_de(c, adm, p, u) == "colaborador", "papel colaborador na equipe", papel_de(c, adm, p, u))
        c.aceita(2, c.faz("mudar_papel_participante", adm, projeto=p, usuario=u, papel="gerente"))
        c.v(2, papel_de(c, adm, p, u) == "gerente", "papel gerente na equipe", papel_de(c, adm, p, u))
    with c.bloco(3):
        antes = c.le("listar_usuarios", adm)
        r = c.faz("mudar_papel_org", adm, espera="conflict", usuario=adm, papel_org="membro")
        c.recusa(3, r, antes, c.le("listar_usuarios", adm), "rebaixar a si mesmo")
    with c.bloco(4):
        antes = c.le("listar_usuarios", adm)
        r = c.faz("excluir_usuario", adm, espera="conflict", usuario=adm)
        c.recusa(4, r, antes, c.le("listar_usuarios", adm), "excluir a própria conta")


def _age_como_gerente(c, n, u, p, vitima):
    g = c.faz("criar_meta", u, projeto=p, titulo=c.m.seq("Meta do promovido"), inicio=d(-5), fim=d(5))
    c.aceita(n, g, "(criar meta)")
    meta = E(id=g.dados["id"])
    c.aceita(n, c.faz("editar_meta", u, projeto=p, meta=meta, titulo="Meta editada"), "(editar meta)")
    mk = c.faz("criar_marco", u, projeto=p, meta=meta, titulo=c.m.seq("Marco do promovido"), inicio=d(-5), fim=d(5))
    c.aceita(n, mk, "(criar marco)")
    c.aceita(n, c.faz("editar_marco", u, projeto=p, marco=E(id=mk.dados["id"]), titulo="Marco editado"),
             "(editar marco)")
    c.aceita(n, c.faz("remover_participante", u, projeto=p, usuario=vitima), "(remover participante)")
    c.aceita(n, c.faz("criar_status", u, projeto=p, nome="Triagem", categoria="nao_iniciada"), "(gerenciar status)")
    c.aceita(n, c.faz("criar_sprint", u, projeto=p, nome="Sprint do promovido", inicio=d(0), fim=d(5)),
             "(gerenciar sprints)")
    c.aceita(n, c.faz("resumo", u, projeto=p), "(ver o resumo)")


@criterio("04.2",
          "A promoção a Administrador é aceita",
          "No projeto A (onde é colaborador) ele cria e edita meta e marco, remove participante, gerencia status e sprints e vê o resumo",
          "No projeto B (do qual não participa) ele faz o mesmo")
def test_RF04_02_promocao_sobrepoe_papel_do_projeto(c):
    m = c.m
    adm = m.instalar()
    pa, pb = m.projeto(), m.projeto()
    u = m.membro("Paulo Promovido", [(pa, "colaborador")])
    va = m.membro("Vitima A", [(pa, "convidado")])
    vb = m.membro("Vitima B", [(pb, "convidado")])
    c.aceita(1, c.faz("mudar_papel_org", adm, usuario=u, papel_org="administrador"))
    u.rotulo = "promovido"
    with c.bloco(2):
        _age_como_gerente(c, 2, u, pa, va)
    with c.bloco(3):
        _age_como_gerente(c, 3, u, pb, vb)


@criterio("04.3",
          "O rebaixamento é aceito e ele não acessa mais o projeto B",
          "As tarefas dele em B ficam sem responsável",
          "Em A ele volta a ser colaborador: mantém as tarefas e cria tarefa, mas não cria marco nem vê o resumo")
def test_RF04_03_rebaixamento_restaura_papel(c):
    m = c.m
    adm = m.instalar()
    pa, pb = m.projeto(), m.projeto()
    u = m.membro("Rui Rebaixado", [(pa, "colaborador")])
    adm2 = m.membro("Olga Outra", papel_org="administrador")
    c.prep("mudar_papel_org", adm, usuario=u, papel_org="administrador")
    ga, gb = m.meta(pa), m.meta(pb)
    ma, mb = m.marco(pa, ga), m.marco(pb, gb)
    ta, tb = m.tarefa(pa, ma, resp=u), m.tarefa(pb, mb, resp=u)
    u.rotulo = "rebaixado"
    r = c.faz("mudar_papel_org", adm2, usuario=u, papel_org="membro")
    with c.bloco(1):
        c.aceita(1, r)
        x = c.faz("ver_projeto", u, espera="not_found", projeto=pb)
        c.v(1, x.recusada, "ver o projeto B recusado (4xx)", x.status)
    with c.bloco(2):
        resp = tarefa(c, adm, pb, tb).get("responsavel")
        c.v(2, vazio(resp), "tarefa de B sem responsável", resp)
    with c.bloco(3):
        resp = tarefa(c, adm, pa, ta).get("responsavel")
        c.v(3, bate(resp, u), "tarefa de A continua com ele", resp)
        c.aceita(3, c.faz("criar_tarefa", u, projeto=pa, marco=ma, titulo="Nova do rebaixado", inicio=d(0),
                          fim=d(3), prioridade="media", esforco="M"))
        antes = c.le("metas_e_marcos", adm, projeto=pa)
        x = c.faz("criar_marco", u, espera="permission_denied", projeto=pa, meta=ga, titulo="Marco indevido",
                  inicio=d(0), fim=d(3))
        c.recusa(3, x, antes, c.le("metas_e_marcos", adm, projeto=pa))
        x = c.faz("resumo", u, espera="permission_denied", projeto=pa)
        c.v(3, x.recusada, "resumo recusado (4xx)", x.status)


def _mundo_excluido(c):
    m = c.m
    adm = m.instalar()
    pa, pb = m.projeto(), m.projeto()
    u = m.membro("Eva Excluida", [(pa, "colaborador")])
    g = m.meta(pa)
    mk = m.marco(pa, g)
    t1, t2 = m.tarefa(pa, mk, resp=u), m.tarefa(pa, mk, resp=u)
    c.prep("editar_tarefa", u, projeto=pa, tarefa=t1, titulo="Renomeada por Eva")
    return adm, pa, pb, u, t1, t2


@criterio("04.4",
          "O usuário excluído não faz login, e o token que ele já tinha é recusado",
          "As tarefas que eram dele ficam sem responsável",
          "O histórico de cada tarefa tem a entrada responsável: usuário → nenhum, feita pelo Administrador")
def test_RF04_04_excluir_usuario_com_tarefas(c):
    adm, pa, pb, u, t1, t2 = _mundo_excluido(c)
    c.aceita(1, c.faz("excluir_usuario", adm, usuario=u))
    with c.bloco(1):
        r = c.faz("login", None, espera="not_authenticated", email=u.email, senha=SENHA)
        c.v(1, r.recusada, "login recusado (4xx)", r.status)
        r = c.faz("ver_perfil", u, espera="not_authenticated")
        c.v(1, r.recusada, "token antigo recusado (4xx)", r.status)
    with c.bloco(2):
        for t in (t1, t2):
            resp = tarefa(c, adm, pa, t).get("responsavel")
            c.v(2, vazio(resp), f"{t.titulo} sem responsável", resp)
    with c.bloco(3):
        for t in (t1, t2):
            h = hist(historico(c, adm, pa, t), "responsavel", autor=adm, antigo=u, novo=None)
            c.v(3, len(h) == 1, f"{t.titulo}: 1 entrada responsável usuário→nenhum por Admin", len(h))


@criterio("04.5",
          "Reconvidado e ativado, ele participa só do projeto B, como convidado",
          "As tarefas desatribuídas na exclusão continuam sem responsável",
          "As entradas de histórico que ele fez antes da exclusão ainda o mostram como autor")
def test_RF04_05_excluido_convidado_de_novo(c):
    m = c.m
    adm, pa, pb, u, t1, t2 = _mundo_excluido(c)
    c.prep("excluir_usuario", adm, usuario=u)
    r = m.convidar(u.email, "membro", [(pb, "convidado")], fase="acao")
    with c.bloco(1):
        c.aceita(1, r)
        link = r.dados.get("link") or c.le("obter_link_convite", adm, convite=r.dados["id"])["link"]
        a = c.faz("ativar_convite", None, token=m.token_do_link(link), nome=u.nome, senha=SENHA)
        c.aceita(1, a)
        u.token, u.rotulo = a.dados["token"], "reconvidado"
        vistos = ids(_projetos_de(c, u), [pa, pb])
        c.v(1, vistos == [pb], "vê só o projeto B", vistos)
        c.v(1, papel_de(c, adm, pb, u) == "convidado", "convidado em B", papel_de(c, adm, pb, u))
        x = c.faz("ver_projeto", u, espera="not_found", projeto=pa)
        c.v(1, x.recusada, "projeto A inacessível (4xx)", x.status)
    with c.bloco(2):
        for t in (t1, t2):
            resp = tarefa(c, adm, pa, t).get("responsavel")
            c.v(2, vazio(resp), f"{t.titulo} sem responsável", resp)
    with c.bloco(3):
        h = hist(historico(c, adm, pa, t1), "titulo", autor=u)
        c.v(3, len(h) == 1, "entrada de título com ele como autor", len(h))


# =============================================================================== RF05
@criterio("05.1",
          "O Administrador cria projeto com e sem descrição",
          "O Administrador e o gerente do projeto editam o projeto",
          "Início depois do fim é recusado (ao criar e ao editar); início igual ao fim é aceito",
          "Excluído o projeto, os participantes não o veem e seus itens não são encontrados")
def test_RF05_01_projetos(c):
    m = c.m
    w = m.padrao()
    adm, p, ger = w.adm, w.p, w.ger
    t = m.tarefa(p, w.mk)
    with c.bloco(1):
        c.aceita(1, c.faz("criar_projeto", adm, titulo="Com descrição", descricao="Texto", inicio=d(0), fim=d(30)))
        c.aceita(1, c.faz("criar_projeto", adm, titulo="Sem descrição", inicio=d(0), fim=d(30)))
    with c.bloco(2):
        c.aceita(2, c.faz("editar_projeto", adm, projeto=p, titulo="Editado pelo Admin"))
        c.aceita(2, c.faz("editar_projeto", ger, projeto=p, descricao="Editado pelo gerente"))
        pj = c.le("ver_projeto", adm, projeto=p)
        c.v(2, pj.get("titulo") == "Editado pelo Admin" and pj.get("descricao") == "Editado pelo gerente",
            "título e descrição novos", (pj.get("titulo"), pj.get("descricao")))
    with c.bloco(3):
        antes = c.le("listar_projetos", adm)
        r = c.faz("criar_projeto", adm, espera="validation_error", titulo="Invertido", inicio=d(10), fim=d(5))
        c.recusa(3, r, antes, c.le("listar_projetos", adm), "criar com início > fim")
        antes = c.le("ver_projeto", adm, projeto=p)
        r = c.faz("editar_projeto", adm, espera="validation_error", projeto=p, inicio=d(70), fim=d(65))
        c.recusa(3, r, antes, c.le("ver_projeto", adm, projeto=p), "editar com início > fim")
        c.aceita(3, c.faz("criar_projeto", adm, titulo="Um dia", inicio=d(3), fim=d(3)), "com início = fim")
    with c.bloco(4):
        c.aceita(4, c.faz("excluir_projeto", adm, projeto=p))
        c.v(4, not ids(_projetos_de(c, ger), [p]), "projeto fora da lista do gerente", "")
        for op_, k in (("ver_projeto", {}), ("ver_meta", {"meta": w.g}), ("ver_marco", {"marco": w.mk}),
                       ("ver_tarefa", {"tarefa": t})):
            r = c.faz(op_, ger, espera="not_found", projeto=p, **k)
            c.v(4, r.recusada, f"{op_} não encontrado (4xx)", r.status)


@criterio("05.2",
          "O responsável padrão pode ser um Administrador, um gerente ou um colaborador",
          "Um convidado ou um Membro que não participa é recusado como responsável padrão")
def test_RF05_02_responsavel_padrao(c):
    m = c.m
    w = m.padrao(convidado=True)
    fora = m.membro("Flora de Fora")
    with c.bloco(1):
        for u in (w.adm, w.ger, w.col):
            c.aceita(1, c.faz("editar_projeto", w.ger, projeto=w.p, responsavel_padrao=u), f"({u.rotulo})")
            atual = c.le("ver_projeto", w.adm, projeto=w.p).get("responsavel_padrao")
            c.v(1, bate(atual, u), f"padrão = {u.rotulo}", atual)
    with c.bloco(2):
        for u in (w.conv, fora):
            antes = c.le("ver_projeto", w.adm, projeto=w.p)
            r = c.faz("editar_projeto", w.ger, espera="validation_error", projeto=w.p, responsavel_padrao=u)
            c.recusa(2, r, antes, c.le("ver_projeto", w.adm, projeto=w.p), f"padrão = {u.rotulo}")


def _so_lista(c, n_pos, n_neg, r, dentro, fora):
    """A resposta menciona todas as entidades de `dentro` e nenhuma de `fora` (por título ou id)."""
    modos = {e.titulo: mencao(r, e) for e in dentro}
    faltam = [t for t, mo in modos.items() if mo is None]
    c.v(n_pos, not faltam, "lista todos os itens afetados", f"faltam: {faltam}" if faltam else "todos")
    por_titulo = any(mo == "titulo" for mo in modos.values())
    indevidos = [e.titulo for e in fora
                 if mencao(r, e) == "titulo" or (not por_titulo and mencao(r, e) == "id")]
    c.v(n_neg, not indevidos, "não lista os demais itens", f"indevidos: {indevidos}" if indevidos else "nenhum")


@criterio("05.3",
          "A mudança de datas que deixaria itens de fora é recusada, e o projeto mantém as datas",
          "A resposta lista os itens que ficariam de fora (meta, marco, tarefa e subtarefa)",
          "A resposta não lista os itens que continuariam dentro do novo período")
def test_RF05_03_datas_que_deixam_itens_de_fora(c):
    m = c.m
    w = m.padrao()
    p = w.p
    g_f = m.meta(p, "Meta ZFORA", inicio=-38, fim=10)
    g_d = m.meta(p, "Meta YDENTRO", inicio=-10, fim=20)
    m_f = m.marco(p, g_d, "Marco ZFORA", inicio=-5, fim=55)
    m_d = m.marco(p, g_d, "Marco YDENTRO", inicio=-10, fim=20)
    t_f = m.tarefa(p, m_d, "Tarefa ZFORA", inicio=-35, fim=5)
    t_d = m.tarefa(p, m_d, "Tarefa YDENTRO", inicio=-5, fim=10)
    s_f = m.tarefa(p, m_d, "Subtarefa ZFORA", inicio=0, fim=50, pai=t_d)
    s_d = m.tarefa(p, m_d, "Subtarefa YDENTRO", inicio=0, fim=5, pai=t_d)
    antes = c.le("ver_projeto", w.adm, projeto=p)
    r = c.faz("editar_projeto", w.ger, espera="validation_error", projeto=p, inicio=d(-20), fim=d(40))
    c.recusa(1, r, antes, c.le("ver_projeto", w.adm, projeto=p))
    with c.bloco(2):
        _so_lista(c, 2, 3, r, [g_f, m_f, t_f, s_f], [g_d, m_d, t_d, s_d, w.g, w.mk])


# =============================================================================== RF06
@criterio("06.1",
          "O usuário altera o próprio nome",
          "Com a senha atual errada ou ausente, a troca é recusada e a senha antiga continua valendo",
          "Uma senha nova que viola cada regra é recusada",
          "A tentativa de mudar o e-mail não o altera")
def test_RF06_01_perfil(c):
    m = c.m
    adm = m.instalar()
    p = m.projeto()
    u = m.membro("Nico Nome", [(p, "colaborador")])
    with c.bloco(1):
        c.aceita(1, c.faz("editar_perfil", u, nome="Nico Renomeado"))
        nome = c.le("ver_perfil", u).get("nome")
        c.v(1, nome == "Nico Renomeado", "nome novo no perfil", nome)
    with c.bloco(2):
        r = c.faz("mudar_senha", u, espera="validation_error", senha_atual="Errada@123x", senha_nova="Outra@Forte2")
        c.v(2, r.recusada, "senha atual errada: recusada (4xx)", r.status)
        r = c.faz("mudar_senha", u, espera="validation_error", senha_nova="Outra@Forte2")
        c.v(2, r.recusada, "senha atual ausente: recusada (4xx)", r.status)
        c.aceita(2, c.faz("login", None, email=u.email, senha=SENHA), "com a senha antiga")
    with c.bloco(3):
        for regra, senha in FRACAS.items():
            r = c.faz("mudar_senha", u, espera="validation_error", senha_atual=SENHA, senha_nova=senha)
            c.v(3, r.recusada, f"nova senha {regra}: recusada (4xx)", r.status)
        c.aceita(3, c.faz("login", None, email=u.email, senha=SENHA), "com a senha antiga")
    with c.bloco(4):
        try:
            c.faz("editar_perfil", u, espera="validation_error", email="novo.email@ex.test")
        except NaoImplementado:
            c.v(4, True, "o app não oferece campo de e-mail na edição do perfil", "declarado no adaptador")
        email = c.le("ver_perfil", u).get("email")
        c.v(4, email == u.email, "e-mail original no perfil", email)
        c.aceita(4, c.faz("login", None, email=u.email, senha=SENHA), "com o e-mail original")
        r = c.faz("login", None, espera="not_authenticated", email="novo.email@ex.test", senha=SENHA)
        c.v(4, r.recusada, "login com o e-mail novo recusado (4xx)", r.status)


@criterio("06.2",
          "Depois da troca, o login com a senha nova funciona",
          "O login com a senha antiga não funciona mais",
          "Requisições com o token obtido antes da troca são recusadas")
def test_RF06_02_troca_de_senha(c):
    m = c.m
    m.instalar()
    p = m.projeto()
    u = m.membro("Sara Senha", [(p, "colaborador")])
    c.aceita(1, c.faz("mudar_senha", u, senha_atual=SENHA, senha_nova="Nova@Forte22"))
    c.aceita(1, c.faz("login", None, email=u.email, senha="Nova@Forte22"), "com a senha nova")
    r = c.faz("login", None, espera="not_authenticated", email=u.email, senha=SENHA)
    c.v(2, r.recusada, "login com a senha antiga recusado (4xx)", r.status)
    r = c.faz("ver_perfil", u, espera="not_authenticated")
    c.v(3, r.recusada, "token anterior recusado (4xx)", r.status)


# =============================================================================== RF07
@criterio("07.1",
          "O gerente cria, edita e exclui meta, marco, tarefa e subtarefa",
          "O gerente muda o status de uma tarefa atribuída a outra pessoa",
          "O gerente atribui tarefa a um Administrador que não participa, a um gerente e a um colaborador",
          "Atribuir a um convidado ou a um Membro que não participa é recusado")
def test_RF07_01_poderes_do_gerente(c):
    m = c.m
    w = m.padrao(convidado=True)
    p, ger = w.p, w.ger
    fora = m.membro("Flora de Fora")
    alheia = m.tarefa(p, w.mk, resp=w.col)
    with c.bloco(1):
        base = {"inicio": d(0), "fim": d(5)}
        g = c.faz("criar_meta", ger, projeto=p, titulo="Meta do gerente", **base)
        c.aceita(1, g)
        g = E(id=g.dados["id"])
        mk = c.faz("criar_marco", ger, projeto=p, meta=g, titulo="Marco do gerente", **base)
        c.aceita(1, mk)
        mk = E(id=mk.dados["id"])
        t = c.faz("criar_tarefa", ger, projeto=p, marco=mk, titulo="Tarefa do gerente", prioridade="alta",
                  esforco="L", **base)
        c.aceita(1, t, "(tarefa)")
        t = E(id=t.dados["id"])
        s = c.faz("criar_tarefa", ger, projeto=p, marco=mk, pai=t, titulo="Subtarefa do gerente",
                  prioridade="baixa", esforco="S", **base)
        c.aceita(1, s, "(subtarefa)")
        s = E(id=s.dados["id"])
        c.aceita(1, c.faz("editar_meta", ger, projeto=p, meta=g, titulo="Meta editada"))
        c.aceita(1, c.faz("editar_marco", ger, projeto=p, marco=mk, titulo="Marco editado"))
        c.aceita(1, c.faz("editar_tarefa", ger, projeto=p, tarefa=t, titulo="Tarefa editada"), "(tarefa)")
        c.aceita(1, c.faz("editar_tarefa", ger, projeto=p, tarefa=s, titulo="Subtarefa editada"), "(subtarefa)")
        c.aceita(1, c.faz("excluir_tarefa", ger, projeto=p, tarefa=s), "(subtarefa)")
        c.aceita(1, c.faz("excluir_tarefa", ger, projeto=p, tarefa=t), "(tarefa)")
        c.aceita(1, c.faz("excluir_marco", ger, projeto=p, marco=mk))
        c.aceita(1, c.faz("excluir_meta", ger, projeto=p, meta=g))
    with c.bloco(2):
        c.aceita(2, c.faz("mudar_status_tarefa", ger, projeto=p, tarefa=alheia, status=w.st["andamento"]))
        st = tarefa(c, ger, p, alheia).get("status")
        c.v(2, bate(st, w.st["andamento"]), "status In progress", st)
    with c.bloco(3):
        for u in (w.adm, ger, w.col):
            c.aceita(3, c.faz("atribuir_tarefa", ger, projeto=p, tarefa=alheia, responsavel=u), f"({u.rotulo})")
            resp = tarefa(c, ger, p, alheia).get("responsavel")
            c.v(3, bate(resp, u), f"responsável = {u.rotulo}", resp)
    with c.bloco(4):
        for u in (w.conv, fora):
            antes = tarefa(c, w.adm, p, alheia)
            r = c.faz("atribuir_tarefa", ger, espera="validation_error", projeto=p, tarefa=alheia, responsavel=u)
            c.recusa(4, r, antes, tarefa(c, w.adm, p, alheia), f"atribuir a {u.rotulo}")


@criterio("07.2",
          "A remoção de um participante do projeto pelo gerente é realizada",
          "Adicionar Membro, mudar o papel de um participante e excluir o projeto são recusados, sem alterar nada")
def test_RF07_02_limites_do_gerente(c):
    m = c.m
    w = m.padrao(convidado=True)
    fora = m.membro("Flora de Fora")
    with c.bloco(1):
        c.aceita(1, c.faz("remover_participante", w.ger, projeto=w.p, usuario=w.conv))
        c.v(1, papel_de(c, w.adm, w.p, w.conv) is None, "removido fora da equipe", papel_de(c, w.adm, w.p, w.conv))
    with c.bloco(2):
        antes = equipe(c, w.adm, w.p)
        r = c.faz("adicionar_participante", w.ger, espera="permission_denied", projeto=w.p, usuario=fora,
                  papel="colaborador")
        c.recusa(2, r, antes, equipe(c, w.adm, w.p))
        r = c.faz("mudar_papel_participante", w.ger, espera="permission_denied", projeto=w.p, usuario=w.col,
                  papel="gerente")
        c.recusa(2, r, antes, equipe(c, w.adm, w.p))
        r = c.faz("excluir_projeto", w.ger, espera="permission_denied", projeto=w.p)
        c.recusa(2, r, antes, equipe(c, w.adm, w.p))


@criterio("07.3",
          "O colaborador cria tarefa, e cria subtarefa sob uma tarefa atribuída a outra pessoa",
          "O colaborador edita e exclui as tarefas atribuídas a ele e as sem responsável",
          "O colaborador coloca e tira de sprint as tarefas dele e as sem responsável",
          "O colaborador muda o status das tarefas atribuídas a ele",
          "O colaborador se atribui uma tarefa sem responsável e se remove como responsável")
def test_RF07_03_poderes_do_colaborador(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    alheia = m.tarefa(p, w.mk, resp=w.ger)
    sp = m.sprint(p)
    base = {"inicio": d(0), "fim": d(5), "prioridade": "media", "esforco": "M"}
    with c.bloco(1):
        c.aceita(1, c.faz("criar_tarefa", col, projeto=p, marco=w.mk, titulo="Do colaborador", **base))
        c.aceita(1, c.faz("criar_tarefa", col, projeto=p, marco=w.mk, pai=alheia, titulo="Sub em alheia", **base),
                 "(subtarefa sob tarefa alheia)")
    with c.bloco(2):
        for dono, nome in ((col, "sua"), (None, "sem responsável")):
            t = m.tarefa(p, w.mk, resp=dono)
            c.aceita(2, c.faz("editar_tarefa", col, projeto=p, tarefa=t, titulo=f"Editada ({nome})"), f"({nome})")
            c.aceita(2, c.faz("excluir_tarefa", col, projeto=p, tarefa=t), f"({nome})")
    with c.bloco(3):
        for dono, nome in ((col, "sua"), (None, "sem responsável")):
            t = m.tarefa(p, w.mk, resp=dono)
            c.aceita(3, c.faz("definir_sprint_tarefa", col, projeto=p, tarefa=t, sprint=sp), f"({nome})")
            c.v(3, bate(tarefa(c, col, p, t).get("sprint"), sp), f"tarefa {nome} na sprint", "")
            c.aceita(3, c.faz("remover_sprint_tarefa", col, projeto=p, tarefa=t), f"({nome})")
            c.v(3, vazio(tarefa(c, col, p, t).get("sprint")), f"tarefa {nome} sem sprint", "")
    with c.bloco(4):
        t = m.tarefa(p, w.mk, resp=col)
        c.aceita(4, c.faz("mudar_status_tarefa", col, projeto=p, tarefa=t, status=w.st["andamento"]))
        c.v(4, bate(tarefa(c, col, p, t).get("status"), w.st["andamento"]), "status In progress", "")
    with c.bloco(5):
        t = m.tarefa(p, w.mk)
        c.aceita(5, c.faz("atribuir_tarefa", col, projeto=p, tarefa=t, responsavel=col), "(a si mesmo)")
        c.v(5, bate(tarefa(c, col, p, t).get("responsavel"), col), "responsável = colaborador", "")
        c.aceita(5, c.faz("atribuir_tarefa", col, projeto=p, tarefa=t, responsavel=None), "(remover-se)")
        c.v(5, vazio(tarefa(c, col, p, t).get("responsavel")), "sem responsável", "")


@criterio("07.4",
          "Reatribuída a tarefa a outro, o colaborador não a edita, não a exclui, não muda seu status e não a move entre sprints",
          "Ele não consegue atribuí-la de volta a si mesmo",
          "A tarefa deixa de aparecer nas minhas demandas dele")
def test_RF07_04_colaborador_perde_controle(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    s1, s2 = m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)
    t = m.tarefa(p, w.mk, resp=col, sprint=s1)
    c.aceita(1, c.faz("atribuir_tarefa", w.ger, projeto=p, tarefa=t, responsavel=w.ger), "(reatribuição pelo gerente)")
    with c.bloco(1):
        tentativas = [("editar_tarefa", {"titulo": "Indevida"}), ("excluir_tarefa", {}),
                      ("mudar_status_tarefa", {"status": w.st["andamento"]}), ("definir_sprint_tarefa", {"sprint": s2})]
        for op_, k in tentativas:
            antes = tarefa(c, w.adm, p, t)
            r = c.faz(op_, col, espera="permission_denied", projeto=p, tarefa=t, **k)
            x = c.faz("ver_tarefa", w.adm, projeto=p, tarefa=t)
            c.recusa(1, r, antes, x.dados if x.ok else None)
    with c.bloco(2):
        antes = tarefa(c, w.adm, p, t)
        r = c.faz("atribuir_tarefa", col, espera="permission_denied", projeto=p, tarefa=t, responsavel=col)
        c.recusa(2, r, antes, tarefa(c, w.adm, p, t))
    with c.bloco(3):
        md = c.le("minhas_demandas", col, projeto=p)
        todas = md.get("atrasadas", []) + md.get("proximas", []) + md.get("outras", [])
        c.v(3, not acha(todas, t), "tarefa fora das minhas demandas", [x.get("titulo") for x in todas])


@criterio("07.5",
          "O convidado vê as visões, os itens e o histórico",
          "O convidado comenta nos itens",
          "Quando um participante vira convidado, suas tarefas ficam sem responsável, com histórico de autoria do Administrador")
def test_RF07_05_convidado(c):
    m = c.m
    w = m.padrao(convidado=True)
    p, cv = w.p, w.conv
    t = m.tarefa(p, w.mk, resp=w.col)
    with c.bloco(1):
        for op_, k in (("metas_e_marcos", {}), ("kanban", {"agrupar": "status"}), ("lista", {}), ("hierarquia", {}),
                       ("cronograma", {}), ("ver_meta", {"meta": w.g}), ("ver_marco", {"marco": w.mk}),
                       ("ver_tarefa", {"tarefa": t}), ("historico_tarefa", {"tarefa": t})):
            c.aceita(1, c.faz(op_, cv, projeto=p, **k))
    with c.bloco(2):
        c.aceita(2, c.faz("comentar_tarefa", cv, projeto=p, tarefa=t, texto="Comentário do convidado"))
        c.aceita(2, c.faz("comentar_meta", cv, projeto=p, meta=w.g, texto="Comentário do convidado"))
    with c.bloco(3):
        c.aceita(3, c.faz("mudar_papel_participante", w.adm, projeto=p, usuario=w.col, papel="convidado"))
        resp = tarefa(c, w.adm, p, t).get("responsavel")
        c.v(3, vazio(resp), "tarefa sem responsável", resp)
        h = hist(historico(c, w.adm, p, t), "responsavel", autor=w.adm, antigo=w.col, novo=None)
        c.v(3, len(h) == 1, "1 entrada responsável usuário→nenhum por Admin", len(h))


# =============================================================================== RF08
@criterio("08.1",
          "No projeto A, como colaborador, cria tarefa mas não cria marco",
          "No projeto B, como gerente, cria marco e remove participante",
          "No projeto C, como convidado, vê e comenta, mas não cria, não edita e não muda status")
def test_RF08_01_papeis_diferentes_por_projeto(c):
    m = c.m
    adm = m.instalar()
    pa, pb, pc = m.projeto(), m.projeto(), m.projeto()
    u = m.membro("Tito Tres", [(pa, "colaborador")])
    outro = m.membro("Olavo Outro", [(pb, "convidado")])
    ga, gb, gc = m.meta(pa), m.meta(pb), m.meta(pc)
    ma, mc = m.marco(pa, ga), m.marco(pc, gc)
    tc = m.tarefa(pc, mc, resp=adm)
    c.prep("adicionar_participante", adm, projeto=pb, usuario=u, papel="gerente")
    c.prep("adicionar_participante", adm, projeto=pc, usuario=u, papel="convidado")
    base = {"inicio": d(0), "fim": d(5)}
    with c.bloco(1):
        c.aceita(1, c.faz("criar_tarefa", u, projeto=pa, marco=ma, titulo="Tarefa em A", prioridade="media",
                          esforco="M", **base))
        antes = c.le("metas_e_marcos", adm, projeto=pa)
        r = c.faz("criar_marco", u, espera="permission_denied", projeto=pa, meta=ga, titulo="Marco em A", **base)
        c.recusa(1, r, antes, c.le("metas_e_marcos", adm, projeto=pa))
    with c.bloco(2):
        c.aceita(2, c.faz("criar_marco", u, projeto=pb, meta=gb, titulo="Marco em B", **base))
        c.aceita(2, c.faz("remover_participante", u, projeto=pb, usuario=outro))
    with c.bloco(3):
        c.aceita(3, c.faz("hierarquia", u, projeto=pc), "(ver)")
        c.aceita(3, c.faz("comentar_tarefa", u, projeto=pc, tarefa=tc, texto="Comentário em C"))
        antes = c.le("hierarquia", adm, projeto=pc)
        r = c.faz("criar_tarefa", u, espera="permission_denied", projeto=pc, marco=mc, titulo="Tarefa em C",
                  prioridade="media", esforco="M", **base)
        c.recusa(3, r, antes, c.le("hierarquia", adm, projeto=pc))
        antes = tarefa(c, adm, pc, tc)
        r = c.faz("editar_tarefa", u, espera="permission_denied", projeto=pc, tarefa=tc, titulo="Indevida")
        c.recusa(3, r, antes, tarefa(c, adm, pc, tc))
        r = c.faz("mudar_status_tarefa", u, espera="permission_denied", projeto=pc, tarefa=tc,
                  status=pc.st["andamento"])
        c.recusa(3, r, antes, tarefa(c, adm, pc, tc))


@criterio("08.2",
          "Removido do projeto A, as tarefas dele em A ficam sem responsável e o marco de que era dono fica sem dono",
          "As tarefas dele no projeto B continuam atribuídas a ele",
          "Quem sai do projeto perde o acesso a ele, e suas tarefas ficam sem responsável",
          "Os comentários de quem saiu ou foi removido continuam nos itens")
def test_RF08_02_remocao_e_saida(c):
    m = c.m
    adm = m.instalar()
    pa, pb = m.projeto(), m.projeto()
    g = m.membro("Gil Gerente", [(pa, "gerente"), (pb, "gerente")])
    col = m.membro("Caio Colaborador", [(pa, "colaborador")])
    ga, gb = m.meta(pa), m.meta(pb)
    ma = m.marco(pa, ga, dono=g)
    mb = m.marco(pb, gb)
    ta, tb = m.tarefa(pa, ma, resp=g), m.tarefa(pb, mb, resp=g)
    tcol = m.tarefa(pa, ma, resp=col)
    cg = m.comentar(pa, "tarefa", ta, g)
    cc = m.comentar(pa, "tarefa", ta, col)
    with c.bloco(1):
        c.aceita(1, c.faz("remover_participante", adm, projeto=pa, usuario=g))
        resp = tarefa(c, adm, pa, ta).get("responsavel")
        c.v(1, vazio(resp), "tarefa de A sem responsável", resp)
        dono = ver(c, adm, "marco", pa, ma).get("dono")
        c.v(1, vazio(dono), "marco sem dono", dono)
    with c.bloco(2):
        resp = tarefa(c, adm, pb, tb).get("responsavel")
        c.v(2, bate(resp, g), "tarefa de B continua com ele", resp)
    with c.bloco(3):
        c.aceita(3, c.faz("sair_do_projeto", col, projeto=pa))
        r = c.faz("ver_projeto", col, espera="not_found", projeto=pa)
        c.v(3, r.recusada, "projeto inacessível para quem saiu (4xx)", r.status)
        resp = tarefa(c, adm, pa, tcol).get("responsavel")
        c.v(3, vazio(resp), "tarefa de quem saiu sem responsável", resp)
    with c.bloco(4):
        coms = c.le("listar_comentarios_tarefa", adm, projeto=pa, tarefa=ta)
        c.v(4, acha(coms, cg) is not None, "comentário do removido permanece", len(coms))
        c.v(4, acha(coms, cc) is not None, "comentário de quem saiu permanece", len(coms))
