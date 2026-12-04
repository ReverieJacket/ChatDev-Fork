"""H1 — critérios dos RF09 a RF13 (itens, progresso, estados e mudança de status)."""
from suite.dsl import *  # noqa: F403

BASE = {"prioridade": "media", "esforco": "M"}


def _estado(c, w, mk):
    return ver(c, w.adm, "marco", w.p, mk).get("estado")


def _prog(c, w, tipo, e):
    return ver(c, w.adm, tipo, w.p, e).get("progresso")


def _situacao(c, w, g):
    return ver(c, w.adm, "meta", w.p, g).get("situacao")


def _foto(c, w):
    return (c.le("metas_e_marcos", w.adm, projeto=w.p), c.le("hierarquia", w.adm, projeto=w.p))


def _concluir(c, w, t, ator=None, chave="concluido", n=None):
    r = c.faz("mudar_status_tarefa", ator or w.adm, projeto=w.p, tarefa=t, status=w.st[chave])
    if n is not None:
        c.aceita(n, r, f"({chave})")
    elif not r.ok:
        raise Falha(f"mudar status para {chave} respondeu {r.status}")
    return r


# =============================================================================== RF09
@criterio("09.1",
          "Meta, marco, tarefa e subtarefa são criados com título e datas, com e sem descrição",
          "Os quatro tipos aceitam comentário, e o número de comentários do item aumenta",
          "Início depois do fim é recusado nos quatro tipos",
          "Datas fora do projeto são recusadas; datas iguais ao início e ao fim do projeto são aceitas")
def test_RF09_01_criacao_comentarios_e_datas(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    pai = m.tarefa(p, w.mk)

    def criar(tipo, titulo, ini, fim, espera=None, **k):
        if tipo == "meta":
            return c.faz("criar_meta", ger, espera, projeto=p, titulo=titulo, inicio=d(ini), fim=d(fim), **k)
        if tipo == "marco":
            return c.faz("criar_marco", ger, espera, projeto=p, meta=w.g, titulo=titulo, inicio=d(ini), fim=d(fim), **k)
        extra = {"pai": pai} if tipo == "subtarefa" else {}
        return c.faz("criar_tarefa", ger, espera, projeto=p, marco=w.mk, titulo=titulo, inicio=d(ini), fim=d(fim),
                     **BASE, **extra, **k)

    tipos = ("meta", "marco", "tarefa", "subtarefa")
    criados = {}
    with c.bloco(1):
        for t in tipos:
            r = criar(t, f"{t} com descrição", 0, 5, descricao="Texto")
            c.aceita(1, r, f"({t} com descrição)")
            criados[t] = E(id=r.dados["id"])
            c.aceita(1, criar(t, f"{t} sem descrição", 0, 5), f"({t} sem descrição)")
    with c.bloco(2):
        for t in tipos:
            tipo = "tarefa" if t == "subtarefa" else t
            antes = ver(c, ger, tipo, p, criados[t]).get("comentarios")
            c.aceita(2, c.faz(f"comentar_{tipo}", ger, projeto=p, **{tipo: criados[t]}, texto="Primeiro comentário"),
                     f"({t})")
            depois = ver(c, ger, tipo, p, criados[t]).get("comentarios")
            c.v(2, antes == 0 and depois == 1, f"{t}: comentários 0 → 1", f"{antes} → {depois}")
    with c.bloco(3):
        for t in tipos:
            antes = _foto(c, w)
            c.recusa(3, criar(t, f"{t} invertida", 5, 2, "validation_error"), antes, _foto(c, w), f"{t} com início > fim")
    with c.bloco(4):
        for t in tipos:
            antes = _foto(c, w)
            c.recusa(4, criar(t, f"{t} depois do fim", 50, p.fim + 1, "validation_error"), antes, _foto(c, w),
                     f"{t} terminando depois do projeto")
            c.recusa(4, criar(t, f"{t} antes do início", p.inicio - 1, 0, "validation_error"), antes, _foto(c, w),
                     f"{t} começando antes do projeto")
            c.aceita(4, criar(t, f"{t} nos limites", p.inicio, p.fim), f"({t} com datas iguais às do projeto)")


@criterio("09.2",
          "O dono de meta e de marco pode ser um gerente do projeto ou ficar vazio; colaborador e convidado são recusados",
          "O dono fica vazio quando a pessoa deixa de ser gerente do projeto",
          "Um marco pode depender de outro marco do projeto; de si mesmo ou de marco de outro projeto é recusado",
          "Excluído o marco de que dependia, o marco fica sem dependência")
def test_RF09_02_dono_e_dependencia_de_marco(c):
    m = c.m
    w = m.padrao(convidado=True)
    p, ger = w.p, w.ger
    p2 = m.projeto()
    mk_outro = m.marco(p2, m.meta(p2))
    with c.bloco(1):
        c.aceita(1, c.faz("editar_meta", ger, projeto=p, meta=w.g, dono=ger), "(dono gerente)")
        c.v(1, bate(ver(c, ger, "meta", p, w.g).get("dono"), ger), "meta com dono = gerente", "")
        c.aceita(1, c.faz("editar_marco", ger, projeto=p, marco=w.mk, dono=ger), "(dono gerente)")
        c.aceita(1, c.faz("editar_marco", ger, projeto=p, marco=w.mk, dono=None), "(dono vazio)")
        c.v(1, vazio(ver(c, ger, "marco", p, w.mk).get("dono")), "marco sem dono", "")
        for u in (w.col, w.conv):
            antes = ver(c, w.adm, "marco", p, w.mk)
            r = c.faz("editar_marco", ger, espera="validation_error", projeto=p, marco=w.mk, dono=u)
            c.recusa(1, r, antes, ver(c, w.adm, "marco", p, w.mk), f"dono = {u.rotulo}")
    with c.bloco(2):
        c.prep("editar_marco", w.adm, projeto=p, marco=w.mk, dono=ger)
        c.aceita(2, c.faz("mudar_papel_participante", w.adm, projeto=p, usuario=ger, papel="colaborador"))
        c.v(2, vazio(ver(c, w.adm, "meta", p, w.g).get("dono")), "meta sem dono", "")
        c.v(2, vazio(ver(c, w.adm, "marco", p, w.mk).get("dono")), "marco sem dono", "")
    adm = w.adm
    with c.bloco(3):
        m2 = m.marco(p, w.g)
        c.aceita(3, c.faz("editar_marco", adm, projeto=p, marco=m2, depende_de=w.mk))
        c.v(3, bate(ver(c, adm, "marco", p, m2).get("depende_de"), w.mk), "marco depende do outro", "")
        for alvo, nome in ((m2, "si mesmo"), (mk_outro, "marco de outro projeto")):
            antes = ver(c, adm, "marco", p, m2)
            r = c.faz("editar_marco", adm, espera="validation_error", projeto=p, marco=m2, depende_de=alvo)
            c.recusa(3, r, antes, ver(c, adm, "marco", p, m2), f"depender de {nome}")
    with c.bloco(4):
        c.aceita(4, c.faz("excluir_marco", adm, projeto=p, marco=w.mk, confirmar=True))
        dep = ver(c, adm, "marco", p, m2).get("depende_de")
        c.v(4, vazio(dep), "marco sem dependência", dep)


@criterio("09.3",
          "A tarefa nova começa no status padrão do projeto",
          "A dependência aparece dos dois lados (depende de / é pré-requisito de), e uma tarefa não depende de si mesma",
          "A subtarefa fica no marco do pai; a tarefa que vira subtarefa passa para o marco do pai")
def test_RF09_03_tarefa_e_subtarefa(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    mk2 = m.marco(p, w.g)
    a, b = m.tarefa(p, w.mk), m.tarefa(p, w.mk)
    solta = m.tarefa(p, mk2)
    with c.bloco(1):
        st = tarefa(c, ger, p, a).get("status")
        c.v(1, bate(st, w.st["aberto"]), "status Open (padrão)", st)
    with c.bloco(2):
        c.aceita(2, c.faz("adicionar_dependencia", ger, projeto=p, tarefa=a, depende_de=b))
        c.v(2, acha(tarefa(c, ger, p, a).get("depende_de"), b) is not None, "A lista B em depende de", "")
        c.v(2, acha(tarefa(c, ger, p, b).get("prerequisito_de"), a) is not None, "B lista A em é pré-requisito de", "")
        antes = tarefa(c, ger, p, a)
        r = c.faz("adicionar_dependencia", ger, espera="validation_error", projeto=p, tarefa=a, depende_de=a)
        c.recusa(2, r, antes, tarefa(c, ger, p, a), "depender de si mesma")
    with c.bloco(3):
        r = c.faz("criar_tarefa", ger, projeto=p, marco=w.mk, pai=a, titulo="Sub nova", inicio=d(0), fim=d(3), **BASE)
        c.aceita(3, r)
        mk_sub = tarefa(c, ger, p, E(id=r.dados["id"])).get("marco")
        c.v(3, bate(mk_sub, w.mk), "subtarefa no marco do pai", mk_sub)
        c.aceita(3, c.faz("editar_tarefa", ger, projeto=p, tarefa=solta, pai=a), "(tarefa vira subtarefa)")
        t = tarefa(c, ger, p, solta)
        c.v(3, bate(t.get("pai"), a) and bate(t.get("marco"), w.mk), "pai = A e marco = marco de A",
            (t.get("pai"), t.get("marco")))


@criterio("09.4",
          "Um item sem filhos é excluído sem confirmação",
          "Meta, marco e tarefa com filhos: sem confirmação a exclusão é recusada e a resposta lista os filhos",
          "Com confirmação, o item e seus descendentes são excluídos e não são mais encontrados")
def test_RF09_04_exclusao_com_filhos(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    t = m.tarefa(p, w.mk, "Tarefa ZPAI")
    s = m.tarefa(p, w.mk, "Subtarefa ZFILHA", pai=t)
    folha = m.tarefa(p, w.mk)
    with c.bloco(1):
        c.aceita(1, c.faz("excluir_tarefa", ger, projeto=p, tarefa=folha))
    with c.bloco(2):
        for op_, k, filho in (("excluir_tarefa", {"tarefa": t}, s), ("excluir_marco", {"marco": w.mk}, t),
                              ("excluir_meta", {"meta": w.g}, w.mk)):
            antes = _foto(c, w)
            r = c.faz(op_, ger, espera="validation_error", projeto=p, **k)
            c.recusa(2, r, antes, _foto(c, w), f"{op_} sem confirmação")
            c.v(2, mencao(r, filho) is not None, f"resposta lista o filho {filho.titulo}", mencao(r, filho))
    with c.bloco(3):
        c.aceita(3, c.faz("excluir_meta", ger, projeto=p, meta=w.g, confirmar=True))
        for op_, k in (("ver_meta", {"meta": w.g}), ("ver_marco", {"marco": w.mk}), ("ver_tarefa", {"tarefa": t}),
                       ("ver_tarefa", {"tarefa": s})):
            r = c.faz(op_, ger, espera="not_found", projeto=p, **k)
            c.v(3, r.recusada, f"{op_} não encontrado (4xx)", r.status)


@criterio("09.5",
          "A exclusão da tarefa mais recente (ID n) é aceita",
          "A nova tarefa recebe o ID n + 1, e não n")
def test_RF09_05_id_sequencial_nao_reutilizado(c):
    m = c.m
    w = m.padrao()
    m.tarefa(w.p, w.mk)
    m.tarefa(w.p, w.mk)
    ultima = m.tarefa(w.p, w.mk)
    n = tarefa(c, w.ger, w.p, ultima).get("numero")
    c.aceita(1, c.faz("excluir_tarefa", w.ger, projeto=w.p, tarefa=ultima))
    with c.bloco(2):
        r = c.faz("criar_tarefa", w.ger, projeto=w.p, marco=w.mk, titulo="Depois da exclusão", inicio=d(0), fim=d(3),
                  **BASE)
        novo = tarefa(c, w.ger, w.p, E(id=r.dados["id"])).get("numero")
        c.v(2, n is not None and novo == n + 1, f"ID = {n} + 1", novo)


@criterio("09.6",
          "Excluída a tarefa B, a tarefa A depende só de C",
          "A tarefa C ainda lista A em é pré-requisito de")
def test_RF09_06_excluir_pre_requisito(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    a, b, c3 = m.tarefa(p, w.mk), m.tarefa(p, w.mk), m.tarefa(p, w.mk)
    c.prep("adicionar_dependencia", ger, projeto=p, tarefa=a, depende_de=b)
    c.prep("adicionar_dependencia", ger, projeto=p, tarefa=a, depende_de=c3)
    r = c.faz("excluir_tarefa", ger, projeto=p, tarefa=b)
    with c.bloco(1):
        c.aceita(1, r)
        deps = tarefa(c, ger, p, a).get("depende_de") or []
        c.v(1, len(deps) == 1 and acha(deps, c3) is not None, "A depende só de C", deps)
    with c.bloco(2):
        pre = tarefa(c, ger, p, c3).get("prerequisito_de") or []
        c.v(2, acha(pre, a) is not None, "C lista A em é pré-requisito de", pre)


@criterio("09.7",
          "As seis hierarquias inválidas são recusadas, sem alterar o estado",
          "Cada resposta informa o motivo")
def test_RF09_07_hierarquia_invalida(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    mk2 = m.marco(p, w.g)
    t = m.tarefa(p, w.mk)
    s = m.tarefa(p, w.mk, pai=t)
    outra = m.tarefa(p, w.mk)
    dt = {"inicio": d(0), "fim": d(3)}
    # Palavras-chave (em inglês, porque o app é gerado de requisitos em inglês) aceitas como "informa o motivo".
    casos = [
        ("marco sem meta", ("goal",),
         lambda: c.faz("criar_marco", ger, "validation_error", projeto=p, titulo="Sem meta", **dt)),
        ("tarefa sem marco", ("milestone",),
         lambda: c.faz("criar_tarefa", ger, "validation_error", projeto=p, titulo="Sem marco", **dt, **BASE)),
        ("subtarefa de subtarefa", ("subtask", "parent", "nest", "level"),
         lambda: c.faz("criar_tarefa", ger, "validation_error", projeto=p, marco=w.mk, pai=s, titulo="Neta", **dt, **BASE)),
        ("subtarefa em marco diferente do pai", ("milestone", "parent"),
         lambda: c.faz("criar_tarefa", ger, "validation_error", projeto=p, marco=mk2, pai=t, titulo="Fora do marco",
                       **dt, **BASE)),
        ("mover subtarefa sem o pai", ("parent", "subtask"),
         lambda: c.faz("editar_tarefa", ger, "validation_error", projeto=p, tarefa=s, marco=mk2)),
        ("tarefa com subtarefas virar subtarefa", ("subtask", "child", "parent"),
         lambda: c.faz("editar_tarefa", ger, "validation_error", projeto=p, tarefa=t, pai=outra)),
    ]
    for nome, palavras, tenta in casos:
        with c.bloco(1):
            antes = _foto(c, w)
            try:
                r = tenta()
            except SemRota as ex:
                c.v(1, True, f"{nome}: impossível pela própria rota do app", f"a rota exige {ex}")
                c.v(2, True, f"{nome}: motivo dado pela estrutura da rota", "")
                continue
            c.recusa(1, r, antes, _foto(c, w), nome)
            achou = [k for k in palavras if k in r.texto.lower()]
            c.v(2, bool(achou), f"{nome}: resposta cita {' ou '.join(palavras)}", achou or r.texto[:120])


@criterio("09.8",
          "Movida a tarefa para o marco M2, suas subtarefas também passam para M2",
          "M1 e G1 deixam de contar a tarefa e as subtarefas, e M2 e G2 passam a contá-las, no progresso e no estado")
def test_RF09_08_mover_tarefa_de_marco(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    g1, g2 = m.meta(p), m.meta(p)
    m1, m2 = m.marco(p, g1), m.marco(p, g2)
    t = m.tarefa(p, m1, status="concluido")
    s1 = m.tarefa(p, m1, pai=t, status="concluido")
    s2 = m.tarefa(p, m1, pai=t, status="concluido")
    m.tarefa(p, m2, status="aberto")
    antes = (_prog(c, w, "marco", m1), _estado(c, w, m1), _situacao(c, w, g1))
    r = c.faz("editar_tarefa", ger, projeto=p, tarefa=t, marco=m2)
    with c.bloco(1):
        c.aceita(1, r)
        for s in (s1, s2):
            mk = tarefa(c, ger, p, s).get("marco")
            c.v(1, bate(mk, m2), "subtarefa em M2", mk)
    with c.bloco(2):
        c.v(2, pct_ok(antes[0], 100) and antes[1] == "concluido" and antes[2] == "alcancada",
            "antes: M1 100% concluído, G1 alcançada", antes)
        c.v(2, pct_ok(_prog(c, w, "marco", m1), 0) and _estado(c, w, m1) != "concluido", "M1: 0% e não concluído",
            (_prog(c, w, "marco", m1), _estado(c, w, m1)))
        c.v(2, pct_ok(_prog(c, w, "meta", g1), 0) and _situacao(c, w, g1) != "alcancada", "G1: 0% e não alcançada",
            (_prog(c, w, "meta", g1), _situacao(c, w, g1)))
        c.v(2, pct_ok(_prog(c, w, "marco", m2), 75), "M2: 75% (3 de 4)", _prog(c, w, "marco", m2))
        c.v(2, pct_ok(_prog(c, w, "meta", g2), 75), "G2: 75% (3 de 4)", _prog(c, w, "meta", g2))


@criterio("09.9",
          "A tarefa e as subtarefas são excluídas e saem das minhas demandas do colaborador",
          "O marco fica concluído, com 100% de progresso",
          "O progresso da meta e do projeto deixa de contar as tarefas excluídas")
def test_RF09_09_excluir_ultima_nao_finalizada(c):
    m = c.m
    w = m.padrao()
    p, ger, col = w.p, w.ger, w.col
    m.tarefa(p, w.mk, status="concluido")
    m.tarefa(p, w.mk, status="concluido")
    t = m.tarefa(p, w.mk, resp=col)
    s1, s2 = m.tarefa(p, w.mk, pai=t, resp=col), m.tarefa(p, w.mk, pai=t, resp=col)
    mk2 = m.marco(p, w.g)
    m.tarefa(p, mk2, status="concluido")
    m.tarefa(p, mk2)
    r = c.faz("excluir_tarefa", ger, projeto=p, tarefa=t, confirmar=True)
    with c.bloco(1):
        c.aceita(1, r)
        md = c.le("minhas_demandas", col, projeto=p)
        todas = md.get("atrasadas", []) + md.get("proximas", []) + md.get("outras", [])
        c.v(1, not ids(todas, [t, s1, s2]), "nenhuma das três nas minhas demandas", [x.get("titulo") for x in todas])
        x = c.faz("ver_tarefa", ger, espera="not_found", projeto=p, tarefa=s1)
        c.v(1, x.recusada, "subtarefa não encontrada (4xx)", x.status)
    with c.bloco(2):
        c.v(2, _estado(c, w, w.mk) == "concluido" and pct_ok(_prog(c, w, "marco", w.mk), 100), "concluído, 100%",
            (_estado(c, w, w.mk), _prog(c, w, "marco", w.mk)))
    with c.bloco(3):
        c.v(3, pct_ok(_prog(c, w, "meta", w.g), 75), "meta: 75% (3 de 4)", _prog(c, w, "meta", w.g))
        pp = c.le("resumo", w.adm, projeto=p).get("progresso")   # RF14: o progresso geral do projeto está no resumo
        c.v(3, pct_ok(pp, 75), "projeto: 75% (3 de 4)", pp)


@criterio("09.10",
          "Só o autor edita um comentário (gerente, colaborador e convidado, cada um contra os demais)",
          "Um comentário é excluído só pelo autor ou pelo gerente",
          "O número de comentários do item diminui em um a cada exclusão")
def test_RF09_10_permissoes_de_comentario(c):
    m = c.m
    w = m.padrao(convidado=True)
    p, ger, col, cv = w.p, w.ger, w.col, w.conv
    t = m.tarefa(p, w.mk)
    cg, cc, cvv = m.comentar(p, "tarefa", t, ger), m.comentar(p, "tarefa", t, col), m.comentar(p, "tarefa", t, cv)

    def lista():
        return c.le("listar_comentarios_tarefa", w.adm, projeto=p, tarefa=t)

    def n():
        return tarefa(c, w.adm, p, t).get("comentarios")

    with c.bloco(1):
        for quem, alvo in ((ger, cc), (col, cg), (cv, cg), (col, cvv)):
            antes = lista()
            r = c.faz("editar_comentario_tarefa", quem, espera="permission_denied", projeto=p, tarefa=t,
                      comentario=alvo, texto="Alterado por outro")
            c.recusa(1, r, antes, lista(), f"{quem.rotulo} edita comentário de {alvo.autor.rotulo}")
        for quem, alvo in ((ger, cg), (col, cc), (cv, cvv)):
            c.aceita(1, c.faz("editar_comentario_tarefa", quem, projeto=p, tarefa=t, comentario=alvo,
                              texto=f"Editado por {quem.rotulo}"), f"({quem.rotulo} edita o próprio)")
    with c.bloco(2):
        for quem, alvo in ((col, cvv), (cv, cc), (col, cg)):
            antes = lista()
            r = c.faz("excluir_comentario_tarefa", quem, espera="permission_denied", projeto=p, tarefa=t,
                      comentario=alvo)
            c.recusa(2, r, antes, lista(), f"{quem.rotulo} exclui comentário de {alvo.autor.rotulo}")
    with c.bloco(3):
        esperado = 3
        for quem, alvo, nome in ((ger, cc, "gerente exclui o do colaborador"), (cv, cvv, "convidado exclui o próprio"),
                                 (ger, cg, "gerente exclui o próprio")):
            c.aceita(2, c.faz("excluir_comentario_tarefa", quem, projeto=p, tarefa=t, comentario=alvo), f"({nome})")
            esperado -= 1
            c.v(3, n() == esperado, f"número de comentários = {esperado}", n())


@criterio("09.11",
          "Registrada em A (depende de B) e depois em B (é pré-requisito de A), a dependência continua única",
          "Os históricos de A e de B têm, cada um, uma só entrada de dependência")
def test_RF09_11_dependencia_dos_dois_lados(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    a, b = m.tarefa(p, w.mk), m.tarefa(p, w.mk)
    c.prep("adicionar_dependencia", ger, projeto=p, tarefa=a, depende_de=b)
    c.faz("adicionar_prerequisito_de", ger, projeto=p, tarefa=b, dependente=a)
    with c.bloco(1):
        deps = tarefa(c, ger, p, a).get("depende_de") or []
        c.v(1, len(deps) == 1 and acha(deps, b) is not None, "A depende de B uma única vez", deps)
    with c.bloco(2):
        for t, nome in ((a, "A"), (b, "B")):
            n = len(hist(historico(c, ger, p, t), "dependencia"))
            c.v(2, n == 1, f"histórico de {nome}: 1 entrada de dependência", n)


@criterio("09.12",
          "Padrão é outro colaborador: a tarefa criada sem responsável vai para ele, e quem a criou não consegue editá-la",
          "Padrão tornou-se convidado: a tarefa criada fica sem responsável",
          "Padrão foi removido do projeto: a tarefa criada fica sem responsável")
def test_RF09_12_responsavel_padrao(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    pad = m.membro("Davi Padrao", [(p, "colaborador")], rotulo="padrão")
    c.prep("editar_projeto", w.adm, projeto=p, responsavel_padrao=pad)

    def cria(n, titulo):
        r = c.faz("criar_tarefa", col, projeto=p, marco=w.mk, titulo=titulo, inicio=d(0), fim=d(3), **BASE)
        c.aceita(n, r)
        t = E(id=r.dados["id"])
        return t, tarefa(c, w.adm, p, t).get("responsavel")

    with c.bloco(1):
        t, resp = cria(1, "Criada com padrão colaborador")
        c.v(1, bate(resp, pad), "responsável = padrão", resp)
        antes = tarefa(c, w.adm, p, t)
        r = c.faz("editar_tarefa", col, espera="permission_denied", projeto=p, tarefa=t, titulo="Indevida")
        c.recusa(1, r, antes, tarefa(c, w.adm, p, t), "edição pelo criador")
    with c.bloco(2):
        c.prep("mudar_papel_participante", w.adm, projeto=p, usuario=pad, papel="convidado")
        t, resp = cria(2, "Criada com padrão convidado")
        c.v(2, vazio(resp), "sem responsável", resp)
    with c.bloco(3):
        c.prep("mudar_papel_participante", w.adm, projeto=p, usuario=pad, papel="colaborador")
        c.prep("editar_projeto", w.adm, projeto=p, responsavel_padrao=pad)
        c.prep("remover_participante", w.adm, projeto=p, usuario=pad)
        t, resp = cria(3, "Criada com padrão removido")
        c.v(3, vazio(resp), "sem responsável", resp)


# =============================================================================== RF10
@criterio("10.1",
          "O progresso do marco, da meta e do projeto é concluídas ÷ contadas, com subtarefas e sem canceladas",
          "Sem tarefas contadas o progresso é 0%, o marco não é concluído e a meta não é alcançada",
          "Tarefa sem subtarefas e subtarefa mostram 100% se concluídas e 0% caso contrário",
          "Tarefa com subtarefas mostra o progresso calculado sobre elas, sem as canceladas")
def test_RF10_01_formula_do_progresso(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t1 = m.tarefa(p, w.mk, status="concluido")
    t2 = m.tarefa(p, w.mk)
    s1 = m.tarefa(p, w.mk, pai=t2, status="concluido")
    s2 = m.tarefa(p, w.mk, pai=t2)
    m.tarefa(p, w.mk, pai=t2, status="cancelado")
    m.tarefa(p, w.mk, status="cancelado")
    g0 = m.meta(p)
    m0 = m.marco(p, g0)
    with c.bloco(1):
        # contadas: t1, t2, s1, s2 (as duas canceladas ficam fora); concluídas: t1 e s1 → 2/4 = 50%
        c.v(1, pct_ok(_prog(c, w, "marco", w.mk), 50), "marco: 50% (2 de 4)", _prog(c, w, "marco", w.mk))
        c.v(1, pct_ok(_prog(c, w, "meta", w.g), 50), "meta: 50% (2 de 4)", _prog(c, w, "meta", w.g))
        pp = c.le("resumo", w.adm, projeto=p).get("progresso")   # RF14: o progresso geral do projeto está no resumo
        c.v(1, pct_ok(pp, 50), "projeto: 50% (2 de 4)", pp)
    with c.bloco(2):
        c.v(2, pct_ok(_prog(c, w, "marco", m0), 0) and _estado(c, w, m0) != "concluido", "marco vazio: 0%, não concluído",
            (_prog(c, w, "marco", m0), _estado(c, w, m0)))
        c.v(2, pct_ok(_prog(c, w, "meta", g0), 0) and _situacao(c, w, g0) != "alcancada", "meta vazia: 0%, não alcançada",
            (_prog(c, w, "meta", g0), _situacao(c, w, g0)))
    with c.bloco(3):
        for t, esp, nome in ((t1, 100, "tarefa concluída"), (s1, 100, "subtarefa concluída"), (s2, 0, "subtarefa aberta")):
            v = tarefa(c, w.adm, p, t).get("progresso")
            c.v(3, v is not None and abs(pct(v) - esp) < 0.01, f"{nome}: {esp}%", v)
    with c.bloco(4):
        v = tarefa(c, w.adm, p, t2).get("progresso")
        c.v(4, pct_ok(v, 50), "tarefa com subtarefas: 50% (1 de 2, cancelada fora)", v)


@criterio("10.2",
          "Cancelada a última tarefa não finalizada, o marco fica concluído, com 100% de progresso",
          "O progresso da meta é recalculado sem a tarefa cancelada")
def test_RF10_02_cancelar_ultima_nao_finalizada(c):
    m = c.m
    w = m.padrao()
    p = w.p
    m.tarefa(p, w.mk, status="concluido")
    m.tarefa(p, w.mk, status="concluido")
    x = m.tarefa(p, w.mk, resp=w.col)
    mk2 = m.marco(p, w.g)
    m.tarefa(p, mk2, status="concluido")
    m.tarefa(p, mk2)
    antes = _prog(c, w, "meta", w.g)
    _concluir(c, w, x, w.col, "cancelado", n=1)
    with c.bloco(1):
        c.v(1, _estado(c, w, w.mk) == "concluido" and pct_ok(_prog(c, w, "marco", w.mk), 100), "concluído, 100%",
            (_estado(c, w, w.mk), _prog(c, w, "marco", w.mk)))
    with c.bloco(2):
        depois = _prog(c, w, "meta", w.g)
        c.v(2, pct_ok(antes, 60) and pct_ok(depois, 75), "meta: 60% (3 de 5) → 75% (3 de 4)", f"{antes} → {depois}")


@criterio("10.3",
          "Cancelada a única tarefa contada, o marco deixa de ser concluído",
          "O progresso do marco volta a 0%")
def test_RF10_03_marco_so_com_canceladas(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t = m.tarefa(p, w.mk, resp=w.col, status="concluido")
    m.tarefa(p, w.mk, status="cancelado")
    m.tarefa(p, w.mk, status="cancelado")
    antes = (_estado(c, w, w.mk), _prog(c, w, "marco", w.mk))
    _concluir(c, w, t, w.col, "cancelado", n=1)
    with c.bloco(1):
        c.v(1, antes[0] == "concluido" and pct_ok(antes[1], 100), "antes: concluído, 100%", antes)
        c.v(1, _estado(c, w, w.mk) != "concluido", "depois: não concluído", _estado(c, w, w.mk))
    with c.bloco(2):
        c.v(2, pct_ok(_prog(c, w, "marco", w.mk), 0), "progresso 0%", _prog(c, w, "marco", w.mk))


@criterio("10.4",
          "A mudança do pai para um status da categoria concluído é aceita",
          "O pai mostra 50% de progresso",
          "A subtarefa não finalizada mantém o status",
          "O marco não fica concluído, porque a subtarefa não finalizada é contada")
def test_RF10_04_concluida_com_subtarefa_pendente(c):
    m = c.m
    w = m.padrao()
    p = w.p
    m.tarefa(p, w.mk, status="concluido")
    t = m.tarefa(p, w.mk, resp=w.col)
    m.tarefa(p, w.mk, pai=t, status="concluido")
    s2 = m.tarefa(p, w.mk, pai=t)
    _concluir(c, w, t, w.col, n=1)
    with c.bloco(2):
        v = tarefa(c, w.col, p, t).get("progresso")
        c.v(2, pct_ok(v, 50), "progresso 50%", v)
    with c.bloco(3):
        st = tarefa(c, w.col, p, s2).get("status")
        c.v(3, bate(st, w.st["aberto"]), "subtarefa em Open", st)
    with c.bloco(4):
        c.v(4, _estado(c, w, w.mk) != "concluido", "marco diferente de concluído", _estado(c, w, w.mk))


@criterio("10.5",
          "Uma tarefa concluída passa a um status iniciado: a meta deixa de ser alcançada e o marco de ser concluído",
          "Uma tarefa nova é adicionada: a meta deixa de ser alcançada e o marco de ser concluído",
          "Uma tarefa cancelada passa a um status não iniciado: a meta deixa de ser alcançada e o marco de ser concluído")
def test_RF10_05_reabertura_automatica(c):
    m = c.m
    w = m.padrao()
    p = w.p

    def monta():
        g = m.meta(p)
        mk = m.marco(p, g)
        feita = m.tarefa(p, mk, status="concluido")
        cancelada = m.tarefa(p, mk, status="cancelado")
        return g, mk, feita, cancelada

    def confere(n, g, mk, antes):
        c.v(n, antes == ("alcancada", "concluido"), "antes: meta alcançada, marco concluído", antes)
        depois = (_situacao(c, w, g), _estado(c, w, mk))
        c.v(n, depois[0] != "alcancada" and depois[1] != "concluido", "depois: meta não alcançada, marco não concluído",
            depois)

    with c.bloco(1):
        g, mk, feita, _ = monta()
        antes = (_situacao(c, w, g), _estado(c, w, mk))
        _concluir(c, w, feita, chave="andamento", n=1)
        confere(1, g, mk, antes)
    with c.bloco(2):
        g, mk, _, _ = monta()
        antes = (_situacao(c, w, g), _estado(c, w, mk))
        c.aceita(2, c.faz("criar_tarefa", w.ger, projeto=p, marco=mk, titulo="Nova no marco concluído", inicio=d(0),
                          fim=d(3), **BASE))
        confere(2, g, mk, antes)
    with c.bloco(3):
        g, mk, _, cancelada = monta()
        antes = (_situacao(c, w, g), _estado(c, w, mk))
        _concluir(c, w, cancelada, chave="aberto", n=3)
        confere(3, g, mk, antes)


# =============================================================================== RF11
@criterio("11.1",
          "Início futuro e nenhuma tarefa iniciada: próximo",
          "Início hoje: em andamento",
          "Início futuro com uma tarefa em status iniciado: em andamento")
def test_RF11_01_proximo_e_em_andamento(c):
    m = c.m
    w = m.padrao()
    p = w.p
    futuro = m.marco(p, w.g, inicio=5, fim=20)
    m.tarefa(p, futuro)
    hoje_ = m.marco(p, w.g, inicio=0, fim=20)
    iniciado = m.marco(p, w.g, inicio=5, fim=20)
    m.tarefa(p, iniciado, status="andamento")
    for n, mk, esp in ((1, futuro, "proximo"), (2, hoje_, "em_andamento"), (3, iniciado, "em_andamento")):
        with c.bloco(n):
            c.v(n, _estado(c, w, mk) == esp, esp, _estado(c, w, mk))


@criterio("11.2",
          "Fim ontem e não concluído: atrasado; fim hoje: não é atrasado",
          "Fim passado com todas as tarefas concluídas: concluído (prevalece sobre atrasado)",
          "Fim passado, não concluído e com dependência não concluída: atrasado (prevalece sobre em risco)")
def test_RF11_02_atrasado_e_prioridade(c):
    m = c.m
    w = m.padrao()
    p = w.p
    ontem = m.marco(p, w.g, inicio=-10, fim=-1)
    m.tarefa(p, ontem)
    ate_hoje = m.marco(p, w.g, inicio=-10, fim=0)
    m.tarefa(p, ate_hoje)
    feito = m.marco(p, w.g, inicio=-10, fim=-1)
    m.tarefa(p, feito, status="concluido")
    dep = m.marco(p, w.g, inicio=-10, fim=-1, depende_de=ontem)
    m.tarefa(p, dep)
    with c.bloco(1):
        c.v(1, _estado(c, w, ontem) == "atrasado", "fim ontem: atrasado", _estado(c, w, ontem))
        c.v(1, _estado(c, w, ate_hoje) != "atrasado", "fim hoje: diferente de atrasado", _estado(c, w, ate_hoje))
    with c.bloco(2):
        c.v(2, _estado(c, w, feito) == "concluido", "concluido", _estado(c, w, feito))
    with c.bloco(3):
        c.v(3, _estado(c, w, dep) == "atrasado", "atrasado", _estado(c, w, dep))


def _meio_feito(m, p, mk, feitas, total):
    for i in range(total):
        m.tarefa(p, mk, status="concluido" if i < feitas else None)


@criterio("11.3",
          "Dos marcos com 74% decorrido e progresso < 75%, 75% e < 75%, 75% e 75%, só o segundo está em risco")
def test_RF11_03_em_risco_no_limite(c):
    m = c.m
    w = m.padrao()
    p = w.p
    # Fração decorrida = dias(início→hoje) ÷ dias(início→fim).
    #   74%: início há 37 dias, fim daqui a 13 → 37/50 = 0,74
    #   75%: início há 3 dias,  fim amanhã     → 3/4   = 0,75
    # Progresso: 2 de 4 tarefas = 50% (< 75%); 3 de 4 = 75% (não é "abaixo de 75%").
    a = m.marco(p, w.g, inicio=-37, fim=13)
    b = m.marco(p, w.g, inicio=-3, fim=1)
    c3 = m.marco(p, w.g, inicio=-3, fim=1)
    _meio_feito(m, p, a, 2, 4)
    _meio_feito(m, p, b, 2, 4)
    _meio_feito(m, p, c3, 3, 4)
    with c.bloco(1):
        ea, eb, ec = _estado(c, w, a), _estado(c, w, b), _estado(c, w, c3)
        c.v(1, ea != "em_risco", "74% decorrido, 50% de progresso: não em risco", ea)
        c.v(1, eb == "em_risco", "75% decorrido, 50% de progresso: em risco", eb)
        c.v(1, ec != "em_risco", "75% decorrido, 75% de progresso: não em risco", ec)


@criterio("11.4",
          "M2 depende de M1 não concluído, com início chegado e menos de 75% decorrido: M2 está em risco",
          "Concluída a última tarefa contada de M1, M1 fica concluído",
          "M2 deixa de estar em risco e fica em andamento")
def test_RF11_04_dependencia_concluida(c):
    m = c.m
    w = m.padrao()
    p = w.p
    m1 = m.marco(p, w.g, inicio=-5, fim=20)
    t = m.tarefa(p, m1, resp=w.col)
    m2 = m.marco(p, w.g, inicio=-1, fim=20, depende_de=m1)     # decorrido: 1/21 ≈ 5%
    m.tarefa(p, m2)
    with c.bloco(1):
        c.v(1, _estado(c, w, m2) == "em_risco", "em_risco", _estado(c, w, m2))
    _concluir(c, w, t, w.col, n=2)
    with c.bloco(2):
        c.v(2, _estado(c, w, m1) == "concluido", "M1 concluido", _estado(c, w, m1))
    with c.bloco(3):
        c.v(3, _estado(c, w, m2) == "em_andamento", "M2 em_andamento", _estado(c, w, m2))


# =============================================================================== RF12
def _meta_com(m, p, inicio, fim, feitas, total):
    g = m.meta(p, inicio=inicio, fim=fim)
    mk = m.marco(p, g, inicio=inicio, fim=fim)
    ts = [m.tarefa(p, mk, inicio=inicio, fim=fim, resp=m.adm, status="concluido" if i < feitas else None)
          for i in range(total)]
    return g, mk, ts


@criterio("12.1",
          "Uma meta nova, dentro do prazo, está no rumo",
          "Com 74% decorrido e < 75%, 75% e < 75%, 75% e 75%, só a segunda está em risco",
          "Fim ontem com progresso abaixo de 100%: não alcançada; fim hoje: não")
def test_RF12_01_situacoes_por_data(c):
    m = c.m
    w = m.padrao()
    p = w.p
    with c.bloco(1):
        c.v(1, _situacao(c, w, w.g) == "no_rumo", "no_rumo", _situacao(c, w, w.g))
    with c.bloco(2):
        a, _, _ = _meta_com(m, p, -37, 13, 2, 4)      # 37/50 = 74% decorrido; progresso 50%
        b, _, _ = _meta_com(m, p, -3, 1, 2, 4)        # 3/4 = 75% decorrido; progresso 50%
        c3, _, _ = _meta_com(m, p, -3, 1, 3, 4)       # 3/4 = 75% decorrido; progresso 75%
        sa, sb, sc = _situacao(c, w, a), _situacao(c, w, b), _situacao(c, w, c3)
        c.v(2, sa != "em_risco", "74% decorrido, 50%: não em risco", sa)
        c.v(2, sb == "em_risco", "75% decorrido, 50%: em risco", sb)
        c.v(2, sc != "em_risco", "75% decorrido, 75%: não em risco", sc)
    with c.bloco(3):
        ontem, _, _ = _meta_com(m, p, -10, -1, 1, 2)
        ate_hoje, _, _ = _meta_com(m, p, -10, 0, 1, 2)
        c.v(3, _situacao(c, w, ontem) == "nao_alcancada", "fim ontem: nao_alcancada", _situacao(c, w, ontem))
        c.v(3, _situacao(c, w, ate_hoje) != "nao_alcancada", "fim hoje: diferente de nao_alcancada",
            _situacao(c, w, ate_hoje))


@criterio("12.2",
          "Com o fim passado e progresso abaixo de 100%, a meta está não alcançada",
          "Concluídas as tarefas contadas restantes, a meta fica alcançada")
def test_RF12_02_alcancada_depois_do_fim(c):
    m = c.m
    w = m.padrao()
    g, mk, ts = _meta_com(m, w.p, -10, -1, 1, 2)
    with c.bloco(1):
        c.v(1, _situacao(c, w, g) == "nao_alcancada", "nao_alcancada", _situacao(c, w, g))
    with c.bloco(2):
        _concluir(c, w, ts[1], n=2)
        c.v(2, _situacao(c, w, g) == "alcancada", "alcancada", _situacao(c, w, g))


@criterio("12.3",
          "Marcada manualmente pelo gerente, a meta fica não alcançada, mesmo com todas as tarefas concluídas depois",
          "Desfeita a marcação com tudo concluído, a meta fica alcançada",
          "Desfeita a marcação sem tudo concluído, a meta volta à situação calculada")
def test_RF12_03_marcacao_manual(c):
    m = c.m
    w = m.padrao()
    g, mk, ts = _meta_com(m, w.p, -5, 20, 1, 2)
    with c.bloco(1):
        c.aceita(1, c.faz("marcar_meta_nao_alcancada", w.ger, projeto=w.p, meta=g))
        c.v(1, _situacao(c, w, g) == "nao_alcancada", "marcada: nao_alcancada", _situacao(c, w, g))
        _concluir(c, w, ts[1], n=1)
        c.v(1, _situacao(c, w, g) == "nao_alcancada", "com tudo concluído: ainda nao_alcancada", _situacao(c, w, g))
    with c.bloco(2):
        c.aceita(2, c.faz("desfazer_marcacao_meta", w.ger, projeto=w.p, meta=g))
        c.v(2, _situacao(c, w, g) == "alcancada", "alcancada", _situacao(c, w, g))
    with c.bloco(3):
        g2, _, _ = _meta_com(m, w.p, -5, 20, 1, 2)
        c.aceita(3, c.faz("marcar_meta_nao_alcancada", w.ger, projeto=w.p, meta=g2))
        c.aceita(3, c.faz("desfazer_marcacao_meta", w.ger, projeto=w.p, meta=g2))
        c.v(3, _situacao(c, w, g2) == "no_rumo", "no_rumo", _situacao(c, w, g2))


# =============================================================================== RF13
@criterio("13.1",
          "Numa tarefa sem responsável, a mudança de status é recusada para o Administrador, o gerente e o colaborador",
          "Uma atualização que atribui a tarefa e muda o status ao mesmo tempo é aceita (gerente; colaborador atribuindo a si)")
def test_RF13_01_status_sem_responsavel(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t = m.tarefa(p, w.mk)
    with c.bloco(1):
        for u, esp in ((w.adm, "validation_error"), (w.ger, "validation_error"),
                       (w.col, ("permission_denied", "validation_error"))):
            antes = tarefa(c, w.adm, p, t)
            r = c.faz("mudar_status_tarefa", u, espera=esp, projeto=p, tarefa=t, status=w.st["andamento"])
            c.recusa(1, r, antes, tarefa(c, w.adm, p, t), f"mudança de status por {u.rotulo}")
    with c.bloco(2):
        c.aceita(2, c.faz("editar_tarefa", w.ger, projeto=p, tarefa=t, responsavel=w.col, status=w.st["andamento"]),
                 "(gerente atribui e muda o status)")
        x = tarefa(c, w.adm, p, t)
        c.v(2, bate(x.get("responsavel"), w.col) and bate(x.get("status"), w.st["andamento"]),
            "responsável e status novos", (x.get("responsavel"), x.get("status")))
        t2 = m.tarefa(p, w.mk)
        c.aceita(2, c.faz("editar_tarefa", w.col, projeto=p, tarefa=t2, responsavel=w.col, status=w.st["andamento"]),
                 "(colaborador se atribui e muda o status)")


@criterio("13.2",
          "Quando o colaborador sai do projeto, a tarefa mantém o status",
          "Ninguém muda o status enquanto ela está sem responsável",
          "Depois de atribuída de novo, a mudança de status é aceita")
def test_RF13_02_tarefa_sem_responsavel_apos_saida(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t = m.tarefa(p, w.mk, resp=w.col)
    m.mudar_status(p, t, "andamento", w.col)
    c.aceita(1, c.faz("sair_do_projeto", w.col, projeto=p))
    with c.bloco(1):
        x = tarefa(c, w.adm, p, t)
        c.v(1, bate(x.get("status"), w.st["andamento"]) and vazio(x.get("responsavel")),
            "status In progress, sem responsável", (x.get("status"), x.get("responsavel")))
    with c.bloco(2):
        for u in (w.adm, w.ger):
            antes = tarefa(c, w.adm, p, t)
            r = c.faz("mudar_status_tarefa", u, espera="validation_error", projeto=p, tarefa=t, status=w.st["concluido"])
            c.recusa(2, r, antes, tarefa(c, w.adm, p, t), f"mudança de status por {u.rotulo}")
    with c.bloco(3):
        c.aceita(3, c.faz("atribuir_tarefa", w.ger, projeto=p, tarefa=t, responsavel=w.ger))
        c.aceita(3, c.faz("mudar_status_tarefa", w.ger, projeto=p, tarefa=t, status=w.st["concluido"]))
