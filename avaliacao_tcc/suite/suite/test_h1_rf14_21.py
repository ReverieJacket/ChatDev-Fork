"""H1 — critérios dos RF14 a RF21 (consultas, status, histórico, sprints e cópia)."""
import datetime as dt

from suite.dsl import *  # noqa: F403
from suite.nucleo import REG

BASE = {"prioridade": "media", "esforco": "M"}


def _rico(c):
    """Projeto com metas, marcos e tarefas em situações variadas.
       Meta G:  M1 (2 concluídas) → concluído;  M2 (A concluída, B aberta com subtarefa aberta, K cancelada)
       Meta G2: M3 futuro e vazio → próximo      Meta G3: M4 (1 concluída) → concluído, meta alcançada
       Contadas: 6 (2 + A, B, B1 + 1); concluídas: 4 → 67%.  Sprint S (atual): A e B."""
    m = c.m
    w = m.padrao(convidado=True)
    p = w.p
    w.m1 = w.mk
    m.tarefa(p, w.m1, status="concluido")
    m.tarefa(p, w.m1, status="concluido")
    w.m2 = m.marco(p, w.g, inicio=-10, fim=20, dono=w.ger, depende_de=w.m1)
    w.sp = m.sprint(p)
    w.a = m.tarefa(p, w.m2, status="concluido", sprint=w.sp, prioridade="alta", esforco="L")
    w.b = m.tarefa(p, w.m2, resp=w.col, sprint=w.sp)
    w.b1 = m.tarefa(p, w.m2, pai=w.b, resp=w.col)
    w.k = m.tarefa(p, w.m2, status="cancelado")
    w.g2 = m.meta(p)
    w.m3 = m.marco(p, w.g2, inicio=5, fim=20)
    w.g3 = m.meta(p)
    w.m4 = m.marco(p, w.g3)
    m.tarefa(p, w.m4, status="concluido")
    return w


def _todas(md):
    return md.get("atrasadas", []) + md.get("proximas", []) + md.get("outras", [])


def _val_ok(v, dom, canon):
    """Valor de histórico: aceita o valor canônico ou o valor do app para ele."""
    app = getattr(REG.adaptador, "VALORES", {}).get(dom, {}).get(canon)
    return str(v).lower() in {str(canon).lower(), str(app).lower()}


# =============================================================================== RF14
@criterio("14.1",
          "O resumo traz metas alcançadas/total, marcos concluídos/total, tarefas concluídas/contadas e o progresso geral",
          "Os marcos vêm agrupados por estado, cada um em exatamente um grupo",
          "Cada sprint vem com situação, progresso e concluídas/contadas, iguais aos da própria sprint",
          "A equipe lista os participantes com o papel de cada um")
def test_RF14_01_conteudo_do_resumo(c):
    w = _rico(c)
    r = c.le("resumo", w.ger, projeto=w.p)
    with c.bloco(1):
        c.v(1, (r["metas"].get("alcancadas"), r["metas"].get("total")) == (1, 3), "metas 1 de 3", r["metas"])
        c.v(1, (r["marcos"].get("concluidos"), r["marcos"].get("total")) == (2, 4), "marcos 2 de 4", r["marcos"])
        c.v(1, (r["tarefas"].get("concluidas"), r["tarefas"].get("contadas")) == (4, 6), "tarefas 4 de 6", r["tarefas"])
        c.v(1, pct_ok(r.get("progresso"), 67), "progresso 67%", r.get("progresso"))
    with c.bloco(2):
        esperado = {"concluido": [w.m1, w.m4], "em_andamento": [w.m2], "proximo": [w.m3]}
        for mk, est in [(mk, est) for est, mks in esperado.items() for mk in mks]:
            grupos = [g.get("estado") for g in r["marcos_por_estado"] if acha(g.get("marcos"), mk)]
            c.v(2, grupos == [est], f"{mk.titulo} só no grupo {est}", grupos)
    with c.bloco(3):
        s = acha(r["sprints"], w.sp)
        sp = c.le("ver_sprint", w.ger, projeto=w.p, sprint=w.sp)
        cat = sp.get("por_categoria", {})
        c.v(3, s is not None and s.get("situacao") == sp.get("situacao"), "mesma situação", s and s.get("situacao"))
        c.v(3, s is not None and pct_ok(s.get("progresso"), 50) and pct_ok(sp.get("progresso"), 50), "progresso 50% nos dois",
            (s and s.get("progresso"), sp.get("progresso")))
        c.v(3, s is not None and (s.get("concluidas"), s.get("contadas")) ==
            (cat.get("concluida"), sp.get("total", 0) - cat.get("cancelada", 0)) == (1, 2),
            "concluídas/contadas = 1 de 2 nos dois", s and (s.get("concluidas"), s.get("contadas")))
    with c.bloco(4):
        for u, papel in ((w.ger, "gerente"), (w.col, "colaborador"), (w.conv, "convidado")):
            it = acha(r["equipe"], u, "usuario")
            c.v(4, it is not None and it.get("papel") == papel, f"{u.nome}: {papel}", it and it.get("papel"))


@criterio("14.2",
          "Os marcos concluídos do resumo são os mostrados como concluídos na visão de metas e marcos",
          "As tarefas concluídas e contadas do resumo batem com as tarefas e subtarefas da hierarquia")
def test_RF14_02_mesmos_numeros_em_toda_consulta(c):
    w = _rico(c)
    r = c.le("resumo", w.ger, projeto=w.p)
    with c.bloco(1):
        visao = c.le("metas_e_marcos", w.ger, projeto=w.p)
        todos = [w.m1, w.m2, w.m3, w.m4]
        na_visao = [mk.titulo for mk in todos
                    if any(acha([x], mk) and x.get("estado") == "concluido" for g in visao["metas"] for x in g["marcos"])]
        no_resumo = [mk.titulo for mk in todos if any(
            g.get("estado") == "concluido" and acha(g.get("marcos"), mk) for g in r["marcos_por_estado"])]
        c.v(1, na_visao == no_resumo and r["marcos"].get("concluidos") == len(na_visao),
            f"concluídos na visão: {na_visao}", f"no resumo: {no_resumo} (contador {r['marcos'].get('concluidos')})")
    with c.bloco(2):
        status = c.le("listar_status", w.ger, projeto=w.p)
        nos = []

        def anda(lista):
            for n in lista:
                nos.append(n)
                anda(n.get("subtarefas") or [])
        anda(c.le("hierarquia", w.ger, projeto=w.p))
        cats = []
        for n in nos:
            st = next((s for s in status if bate(n.get("status"), E(id=s["id"], nome=s.get("nome")))), None)
            cats.append(st.get("categoria") if st else None)
        feitas, contadas = cats.count("concluida"), len([x for x in cats if x != "cancelada"])
        c.v(2, (r["tarefas"].get("concluidas"), r["tarefas"].get("contadas")) == (feitas, contadas),
            f"hierarquia: {feitas} concluídas de {contadas} contadas", r["tarefas"])


@criterio("14.3",
          "As tarefas não finalizadas em Blocked e Awaiting review (inclusive subtarefas) estão em atenção, e as demais não",
          "Renomeado Blocked para Impeded, o resumo ainda lista todas elas")
def test_RF14_03_atencao_apos_renomear(c):
    m = c.m
    w = m.padrao()
    p = w.p
    tb = m.tarefa(p, w.mk, status="bloqueado")
    tr = m.tarefa(p, w.mk, status="revisao")
    sb = m.tarefa(p, w.mk, pai=tr, status="bloqueado")
    ti = m.tarefa(p, w.mk, status="andamento")
    with c.bloco(1):
        at = c.le("resumo", w.ger, projeto=p)["atencao"]
        c.v(1, len(ids(at, [tb, tr, sb])) == 3, "as três em atenção", [x for x in at])
        c.v(1, not acha(at, ti), "tarefa em In progress fora", "")
    with c.bloco(2):
        c.aceita(2, c.faz("editar_status", w.ger, projeto=p, status=w.st["bloqueado"], nome="Impeded"))
        at = c.le("resumo", w.ger, projeto=p)["atencao"]
        c.v(2, len(ids(at, [tb, tr, sb])) == 3, "as três seguem em atenção", [x for x in at])


# =============================================================================== RF15
@criterio("15.1",
          "A visão mostra o número de metas em cada situação",
          "Cada meta vem com situação, progresso e seus marcos",
          "Cada marco vem com progresso, estado, o marco de que depende, datas de início e fim e dono")
def test_RF15_01_visao_de_metas_e_marcos(c):
    w = _rico(c)
    v = c.le("metas_e_marcos", w.col, projeto=w.p)
    with c.bloco(1):
        cont = {x.get("situacao"): x.get("total") for x in v["contagem"]}
        c.v(1, cont.get("alcancada") == 1 and cont.get("no_rumo") == 2 and
            not cont.get("em_risco") and not cont.get("nao_alcancada"), "alcançada 1, no rumo 2", cont)
    with c.bloco(2):
        g = acha(v["metas"], w.g)
        c.v(2, g is not None and g.get("situacao") == "no_rumo" and pct_ok(g.get("progresso"), 60),
            "meta G: no rumo, 60% (3 de 5)", g and (g.get("situacao"), g.get("progresso")))
        c.v(2, g is not None and len(ids(g.get("marcos"), [w.m1, w.m2])) == 2 and len(g.get("marcos")) == 2,
            "meta G com os marcos M1 e M2", g and len(g.get("marcos", [])))
        g3 = acha(v["metas"], w.g3)
        c.v(2, g3 is not None and g3.get("situacao") == "alcancada" and pct_ok(g3.get("progresso"), 100),
            "meta G3: alcançada, 100%", g3 and (g3.get("situacao"), g3.get("progresso")))
    with c.bloco(3):
        mk = acha(acha(v["metas"], w.g)["marcos"], w.m2)
        c.v(3, pct_ok(mk.get("progresso"), 33), "M2: progresso 33% (1 de 3)", mk.get("progresso"))
        c.v(3, mk.get("estado") == "em_andamento", "M2: em andamento", mk.get("estado"))
        c.v(3, bate(mk.get("depende_de"), w.m1), "M2 depende de M1", mk.get("depende_de"))
        c.v(3, (str(mk.get("inicio"))[:10], str(mk.get("fim"))[:10]) == (d(-10), d(20)), "datas de M2",
            (mk.get("inicio"), mk.get("fim")))
        c.v(3, bate(mk.get("dono"), w.ger), "dono de M2 = gerente", mk.get("dono"))


# =============================================================================== RF16
def _cartoes(kanban):
    return [x for col in kanban for x in col.get("cartoes", [])]


def _coluna(kanban, e):
    return next((col for col in kanban if (vazio(col.get("coluna")) if e is None else bate(col.get("coluna"), e))), None)


@criterio("16.1",
          "O kanban tem uma coluna por status, na ordem atual do projeto, incluindo o status novo e o vazio",
          "O cartão mostra ID, título, prioridade, marco, esforço e número de subtarefas")
def test_RF16_01_kanban_segue_os_status(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t = m.tarefa(p, w.mk, prioridade="urgente", esforco="XL", status="andamento")
    m.tarefa(p, w.mk, pai=t)
    novo = c.prep("criar_status", w.ger, projeto=p, nome="Triagem", categoria="nao_iniciada").dados
    novo = E(id=novo["id"], nome="Triagem")
    ordem = [w.st[k] for k in ("cancelado", "concluido", "revisao", "bloqueado", "andamento", "aberto")] + [novo]
    ordem = [novo] + ordem[:-1]
    c.prep("reordenar_status", w.ger, projeto=p, ordem=ordem)
    kb = c.le("kanban", w.col, projeto=p, agrupar="status")
    with c.bloco(1):
        casam = len(kb) == len(ordem) and all(bate(col.get("coluna"), st) for col, st in zip(kb, ordem))
        c.v(1, casam, f"colunas na ordem: {[s.nome for s in ordem]}", [col.get("coluna") for col in kb])
        vazia = _coluna(kb, novo)
        c.v(1, vazia is not None and not vazia.get("cartoes"), "coluna Triagem presente e vazia", vazia)
    with c.bloco(2):
        ca = acha(_cartoes(kb), t)
        n = tarefa(c, w.col, p, t).get("numero")
        c.v(2, ca is not None and ca.get("numero") == n and ca.get("titulo") == t.titulo, "ID e título",
            ca and (ca.get("numero"), ca.get("titulo")))
        c.v(2, ca is not None and ca.get("prioridade") == "urgente" and ca.get("esforco") == "XL", "prioridade e esforço",
            ca and (ca.get("prioridade"), ca.get("esforco")))
        c.v(2, ca is not None and bate(ca.get("marco"), w.mk) and ca.get("subtarefas") == 1, "marco e 1 subtarefa",
            ca and (ca.get("marco"), ca.get("subtarefas")))


@criterio("16.2",
          "Por responsável: uma coluna para cada responsável com tarefas e a coluna nenhum para as sem responsável",
          "Removido o colaborador, a coluna dele deixa de existir e as tarefas dele aparecem na coluna nenhum",
          "Por sprint: uma coluna para cada sprint com tarefas e a coluna nenhum para as sem sprint")
def test_RF16_02_kanban_agrupado(c):
    m = c.m
    w = m.padrao()
    p = w.p
    s1, s2 = m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)
    t1, t2 = m.tarefa(p, w.mk, resp=w.col, sprint=s1), m.tarefa(p, w.mk, resp=w.col)
    t3, t4 = m.tarefa(p, w.mk, resp=w.ger), m.tarefa(p, w.mk)
    with c.bloco(1):
        kb = c.le("kanban", w.ger, projeto=p, agrupar="responsavel")
        cc, cg, cn = _coluna(kb, w.col), _coluna(kb, w.ger), _coluna(kb, None)
        c.v(1, cc is not None and len(ids(cc["cartoes"], [t1, t2])) == 2, "coluna do colaborador com 2 tarefas", cc)
        c.v(1, cg is not None and len(ids(cg["cartoes"], [t3])) == 1, "coluna do gerente com 1 tarefa", cg)
        c.v(1, cn is not None and len(ids(cn["cartoes"], [t4])) == 1, "coluna nenhum com a tarefa sem responsável", cn)
        c.v(1, len(kb) == 3, "3 colunas (quem não tem tarefa não tem coluna)", len(kb))
    with c.bloco(2):
        c.aceita(2, c.faz("remover_participante", w.ger, projeto=p, usuario=w.col))
        kb = c.le("kanban", w.ger, projeto=p, agrupar="responsavel")
        cn = _coluna(kb, None)
        c.v(2, _coluna(kb, w.col) is None, "coluna do colaborador não existe", [x.get("coluna") for x in kb])
        c.v(2, cn is not None and len(ids(cn["cartoes"], [t1, t2, t4])) == 3, "t1, t2 e t4 na coluna nenhum",
            cn and len(cn["cartoes"]))
    with c.bloco(3):
        kb = c.le("kanban", w.ger, projeto=p, agrupar="sprint")
        c1, cn = _coluna(kb, s1), _coluna(kb, None)
        c.v(3, c1 is not None and len(ids(c1["cartoes"], [t1])) == 1, "coluna da sprint com t1", c1)
        c.v(3, cn is not None and len(ids(cn["cartoes"], [t2, t3, t4])) == 3, "coluna nenhum com as 3 sem sprint", cn)
        c.v(3, _coluna(kb, s2) is None and len(kb) == 2, "sprint sem tarefas não tem coluna", len(kb))


@criterio("16.3",
          "A lista tem uma linha por tarefa, com ID, título, status, marco, prioridade, esforço, responsável, nº de subtarefas e data de fim",
          "A lista ordena por ID e por data de fim, em ordem crescente",
          "Por prioridade, as tarefas vão de Urgente a Alta, Média e Baixa",
          "Por status, seguem a ordem atual dos status do projeto")
def test_RF16_03_lista_e_ordenacao(c):
    m = c.m
    w = m.padrao()
    p = w.p
    t1 = m.tarefa(p, w.mk, prioridade="baixa", fim=10, status="aberto", resp=w.col, esforco="S")
    t2 = m.tarefa(p, w.mk, prioridade="urgente", fim=2, status="andamento")
    t3 = m.tarefa(p, w.mk, prioridade="alta", fim=8, status="concluido")
    t4 = m.tarefa(p, w.mk, prioridade="media", fim=4, status="bloqueado")
    m.tarefa(p, w.mk, pai=t1)
    ordem = [w.st[k] for k in ("concluido", "bloqueado", "andamento", "aberto", "revisao", "cancelado")]
    c.prep("reordenar_status", w.ger, projeto=p, ordem=ordem)

    def titulos(ordenar):
        return [x.get("titulo") for x in c.le("lista", w.col, projeto=p, ordenar=ordenar)]

    with c.bloco(1):
        li = c.le("lista", w.col, projeto=p)
        c.v(1, len(li) == 4, "4 linhas (uma por tarefa)", len(li))
        x = acha(li, t1) or {}
        ok = (x.get("numero") is not None and x.get("titulo") == t1.titulo and bate(x.get("status"), w.st["aberto"])
              and bate(x.get("marco"), w.mk) and x.get("prioridade") == "baixa" and x.get("esforco") == "S"
              and bate(x.get("responsavel"), w.col) and x.get("subtarefas") == 1 and str(x.get("fim"))[:10] == d(10))
        c.v(1, ok, "linha com as 9 colunas e os valores da tarefa", x)
    with c.bloco(2):
        c.v(2, titulos("id") == [t.titulo for t in (t1, t2, t3, t4)], "por ID: T1, T2, T3, T4", titulos("id"))
        c.v(2, titulos("fim") == [t.titulo for t in (t2, t4, t3, t1)], "por fim: T2, T4, T3, T1", titulos("fim"))
    with c.bloco(3):
        c.v(3, titulos("prioridade") == [t.titulo for t in (t2, t3, t4, t1)], "urgente, alta, média, baixa",
            titulos("prioridade"))
    with c.bloco(4):
        c.v(4, titulos("status") == [t.titulo for t in (t3, t4, t2, t1)], "Completed, Blocked, In progress, Open",
            titulos("status"))


@criterio("16.4",
          "O lote válido (T1 com novo fim, T2 com novo início) é aplicado, com uma só entrada nova de histórico em cada tarefa",
          "O lote em que o início de T2 passaria do fim é recusado identificando T2, e T1 mantém as datas",
          "Um lote com data fora do projeto é recusado, e nenhuma tarefa muda",
          "O lote do colaborador só com tarefas dele é aceito; com uma tarefa alheia é recusado, e nada muda")
def test_RF16_04_reagendamento_em_lote(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    t1 = m.tarefa(p, w.mk, "Tarefa ZUM", inicio=-5, fim=10, resp=ger)
    t2 = m.tarefa(p, w.mk, "Tarefa ZDOIS", inicio=-5, fim=10, resp=ger)
    c1, c2 = m.tarefa(p, w.mk, resp=w.col), m.tarefa(p, w.mk, resp=w.col)

    def datas(*ts):
        return [(str(x.get("inicio"))[:10], str(x.get("fim"))[:10]) for x in (tarefa(c, w.adm, p, t) for t in ts)]

    with c.bloco(1):
        h1, h2 = len(historico(c, ger, p, t1)), len(historico(c, ger, p, t2))
        r = c.faz("reagendar", ger, projeto=p, itens=[{"tarefa": t1, "fim": d(12)}, {"tarefa": t2, "inicio": d(-3)}])
        c.aceita(1, r)
        c.v(1, datas(t1, t2) == [(d(-5), d(12)), (d(-3), d(10))], "T1 termina em +12 e T2 começa em -3", datas(t1, t2))
        n1, n2 = historico(c, ger, p, t1)[h1:], historico(c, ger, p, t2)[h2:]
        c.v(1, [x.get("campo") for x in n1] == ["fim"], "T1: uma entrada nova, de fim", [x.get("campo") for x in n1])
        c.v(1, [x.get("campo") for x in n2] == ["inicio"], "T2: uma entrada nova, de início", [x.get("campo") for x in n2])
    with c.bloco(2):
        antes = datas(t1, t2)
        r = c.faz("reagendar", ger, espera="validation_error", projeto=p,
                  itens=[{"tarefa": t1, "fim": d(14)}, {"tarefa": t2, "inicio": d(20)}])
        c.recusa(2, r, antes, datas(t1, t2))
        c.v(2, mencao(r, t2) is not None, "resposta identifica T2", mencao(r, t2))
    with c.bloco(3):
        antes = datas(t1, t2)
        r = c.faz("reagendar", ger, espera="validation_error", projeto=p,
                  itens=[{"tarefa": t1, "fim": d(p.fim + 5)}, {"tarefa": t2, "inicio": d(-2)}])
        c.recusa(3, r, antes, datas(t1, t2))
    with c.bloco(4):
        r = c.faz("reagendar", w.col, projeto=p, itens=[{"tarefa": c1, "fim": d(11)}, {"tarefa": c2, "inicio": d(-4)}])
        c.aceita(4, r, "(só tarefas do colaborador)")
        antes = datas(c1, t1)
        r = c.faz("reagendar", w.col, espera="permission_denied", projeto=p,
                  itens=[{"tarefa": c1, "fim": d(9)}, {"tarefa": t1, "fim": d(9)}])
        c.recusa(4, r, antes, datas(c1, t1), "lote com tarefa alheia")


@criterio("16.5",
          "A hierarquia mostra título, responsável, status, prioridade e esforço de cada tarefa, com as subtarefas sob o pai",
          "O cronograma mostra as tarefas com as datas de início e fim e as dependências entre elas",
          "O kanban, a lista e o cronograma não incluem subtarefas")
def test_RF16_05_hierarquia_e_cronograma(c):
    m = c.m
    w = m.padrao()
    p = w.p
    a = m.tarefa(p, w.mk, inicio=-2, fim=6, resp=w.col, prioridade="alta", esforco="L", status="andamento")
    s = m.tarefa(p, w.mk, pai=a)
    b = m.tarefa(p, w.mk)
    c.prep("adicionar_dependencia", w.ger, projeto=p, tarefa=a, depende_de=b)
    with c.bloco(1):
        h = c.le("hierarquia", w.col, projeto=p)
        na = acha(h, a) or {}
        ok = (na.get("titulo") == a.titulo and bate(na.get("responsavel"), w.col) and bate(na.get("status"), w.st["andamento"])
              and na.get("prioridade") == "alta" and na.get("esforco") == "L")
        c.v(1, ok, "nó da tarefa com os 5 campos", na)
        c.v(1, acha(na.get("subtarefas"), s) is not None and not acha(h, s), "subtarefa só sob o pai", "")
    with c.bloco(2):
        cr = c.le("cronograma", w.col, projeto=p)
        xa = acha(cr, a) or {}
        c.v(2, (str(xa.get("inicio"))[:10], str(xa.get("fim"))[:10]) == (d(-2), d(6)), "datas da tarefa A",
            (xa.get("inicio"), xa.get("fim")))
        c.v(2, acha(xa.get("depende_de"), b) is not None, "A depende de B no cronograma", xa.get("depende_de"))
    with c.bloco(3):
        c.v(3, not acha(cr, s), "cronograma sem a subtarefa", "")
        c.v(3, not acha(c.le("lista", w.col, projeto=p), s), "lista sem a subtarefa", "")
        c.v(3, not acha(_cartoes(c.le("kanban", w.col, projeto=p, agrupar="status")), s), "kanban sem a subtarefa", "")


# =============================================================================== RF17
@criterio("17.1",
          "A tarefa que terminou ontem está em atrasadas, e a que começa amanhã está em próximas",
          "A tarefa cancelada com fim passado não está em nenhuma seção nem conta como pendente",
          "A tarefa que termina hoje e a que começa hoje estão em outras pendentes")
def test_RF17_01_secoes_das_minhas_demandas(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    ontem = m.tarefa(p, w.mk, inicio=-5, fim=-1, resp=col)
    ate_hoje = m.tarefa(p, w.mk, inicio=-5, fim=0, resp=col)
    amanha = m.tarefa(p, w.mk, inicio=1, fim=5, resp=col)
    comeca_hoje = m.tarefa(p, w.mk, inicio=0, fim=5, resp=col)
    cancelada = m.tarefa(p, w.mk, inicio=-5, fim=-1, resp=col, status="cancelado")
    md = c.le("minhas_demandas", col, projeto=p)
    with c.bloco(1):
        c.v(1, ids(md["atrasadas"], [ontem, ate_hoje, amanha, comeca_hoje]) == [ontem], "atrasadas: só a de ontem",
            [x.get("titulo") for x in md["atrasadas"]])
        c.v(1, ids(md["proximas"], [ontem, ate_hoje, amanha, comeca_hoje]) == [amanha], "próximas: só a de amanhã",
            [x.get("titulo") for x in md["proximas"]])
    with c.bloco(2):
        c.v(2, not acha(_todas(md), cancelada), "cancelada em nenhuma seção", "")
        c.v(2, md["contadores"].get("pendentes") == 4, "pendentes = 4", md["contadores"].get("pendentes"))
    with c.bloco(3):
        c.v(3, len(ids(md["outras"], [ate_hoje, comeca_hoje])) == 2 and len(md["outras"]) == 2,
            "outras pendentes: a que termina hoje e a que começa hoje", [x.get("titulo") for x in md["outras"]])


@criterio("17.2",
          "Os contadores: atribuídas (todas, em qualquer status), pendentes (as não finalizadas) e concluídas",
          "A subtarefa mostra o ID e o título do pai; o pai só é listado se também for do usuário",
          "Só aparecem as tarefas atribuídas ao usuário naquele projeto")
def test_RF17_02_contadores_e_subtarefas(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    p2 = m.projeto()
    c.prep("adicionar_participante", w.adm, projeto=p2, usuario=col, papel="colaborador")
    de_outro_projeto = m.tarefa(p2, m.marco(p2, m.meta(p2)), resp=col)
    minha = m.tarefa(p, w.mk, resp=col)
    sub_minha = m.tarefa(p, w.mk, pai=minha, resp=col)
    m.tarefa(p, w.mk, resp=col, status="concluido")
    m.tarefa(p, w.mk, resp=col, status="cancelado")
    do_gerente = m.tarefa(p, w.mk, resp=w.ger)
    sub_em_alheia = m.tarefa(p, w.mk, pai=do_gerente, resp=col)
    md = c.le("minhas_demandas", col, projeto=p)
    with c.bloco(1):
        k = md["contadores"]
        c.v(1, (k.get("atribuidas"), k.get("pendentes"), k.get("concluidas")) == (5, 3, 1),
            "atribuídas 5, pendentes 3, concluídas 1", k)
    with c.bloco(2):
        n_pai = tarefa(c, col, p, do_gerente).get("numero")
        x = acha(_todas(md), sub_em_alheia) or {}
        pai = x.get("pai") or {}
        c.v(2, pai.get("numero") == n_pai and pai.get("titulo") == do_gerente.titulo, "subtarefa com ID e título do pai", pai)
        c.v(2, not acha(_todas(md), do_gerente), "pai alheio não listado", "")
        c.v(2, acha(_todas(md), minha) is not None and acha(_todas(md), sub_minha) is not None,
            "pai próprio e sua subtarefa listados", "")
    with c.bloco(3):
        c.v(3, not acha(_todas(md), de_outro_projeto) and len(_todas(md)) == 3, "só as 3 pendentes deste projeto",
            [x.get("titulo") for x in _todas(md)])


# =============================================================================== RF18
@criterio("18.1",
          "Um projeto novo tem os seis status iniciais, na ordem e com as categorias do texto, e Open é o padrão",
          "O gerente cria, renomeia e reordena status",
          "Um nome repetido no projeto é recusado, ao criar e ao renomear; o mesmo nome em outro projeto é aceito")
def test_RF18_01_status_do_projeto(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    p2 = m.projeto()

    def lista():
        return c.le("listar_status", w.adm, projeto=p)

    with c.bloco(1):
        esperado = [("open", "nao_iniciada"), ("in progress", "iniciada"), ("blocked", "iniciada"),
                    ("awaiting review", "iniciada"), ("completed", "concluida"), ("cancelled", "cancelada")]
        obtido = [(str(s.get("nome")).lower(), s.get("categoria")) for s in lista()]
        c.v(1, obtido == esperado, "seis status iniciais na ordem", obtido)
        padrao = [str(s.get("nome")).lower() for s in lista() if s.get("padrao")]
        c.v(1, padrao == ["open"], "padrão: só Open", padrao)
    with c.bloco(2):
        r = c.faz("criar_status", ger, projeto=p, nome="Triagem", categoria="nao_iniciada")
        c.aceita(2, r)
        novo = E(id=r.dados["id"], nome="Triagem")
        c.aceita(2, c.faz("editar_status", ger, projeto=p, status=novo, nome="Triagem inicial"))
        ordem = [novo] + [w.st[k] for k in ("aberto", "andamento", "bloqueado", "revisao", "concluido", "cancelado")]
        c.aceita(2, c.faz("reordenar_status", ger, projeto=p, ordem=ordem))
        nomes = [s.get("nome") for s in lista()]
        c.v(2, nomes[:2] == ["Triagem inicial", "Open"] and len(nomes) == 7, "Triagem inicial em primeiro, 7 status", nomes)
    with c.bloco(3):
        antes = lista()
        r = c.faz("criar_status", ger, espera="validation_error", projeto=p, nome="Blocked", categoria="iniciada")
        c.recusa(3, r, antes, lista(), "criar com nome repetido")
        r = c.faz("editar_status", ger, espera="validation_error", projeto=p, status=w.st["revisao"], nome="Blocked")
        c.recusa(3, r, antes, lista(), "renomear para nome repetido")
        c.aceita(3, c.faz("criar_status", w.adm, projeto=p2, nome="Triagem inicial", categoria="nao_iniciada"),
                 "(mesmo nome em outro projeto)")


@criterio("18.2",
          "Tornado Triage o status padrão, uma tarefa criada depois começa em Triage",
          "Open deixa de ser o padrão")
def test_RF18_02_mudar_status_padrao(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    tri = E(id=c.prep("criar_status", ger, projeto=p, nome="Triage", categoria="nao_iniciada").dados["id"], nome="Triage")
    c.aceita(1, c.faz("definir_status_padrao", ger, projeto=p, status=tri))
    with c.bloco(1):
        r = c.faz("criar_tarefa", ger, projeto=p, marco=w.mk, titulo="Depois de Triage", inicio=d(0), fim=d(3), **BASE)
        st = tarefa(c, ger, p, E(id=r.dados["id"])).get("status")
        c.v(1, bate(st, tri), "status Triage", st)
    with c.bloco(2):
        padrao = [s.get("nome") for s in c.le("listar_status", ger, projeto=p) if s.get("padrao")]
        c.v(2, padrao == ["Triage"], "padrão: só Triage", padrao)


@criterio("18.3",
          "Das três tentativas de exclusão (padrão, com tarefas, sem uso), só a do status sem uso é feita",
          "Cada recusa informa o motivo")
def test_RF18_03_excluir_status(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    m.tarefa(p, w.mk, status="andamento")
    livre = E(id=c.prep("criar_status", ger, projeto=p, nome="Sem uso", categoria="iniciada").dados["id"], nome="Sem uso")

    def lista():
        return c.le("listar_status", w.adm, projeto=p)

    # Palavras-chave (em inglês) aceitas como motivo de cada recusa.
    for st, nome, palavras in ((w.st["aberto"], "status padrão", ("default",)),
                               (w.st["andamento"], "status com tarefas", ("task", "in use", "used", "assigned"))):
        with c.bloco(1):
            antes = lista()
            r = c.faz("excluir_status", ger, espera="conflict", projeto=p, status=st)
            c.recusa(1, r, antes, lista(), f"excluir {nome}")
            achou = [k for k in palavras if k in r.texto.lower()]
            c.v(2, bool(achou), f"{nome}: resposta cita {' ou '.join(palavras)}", achou or r.texto[:120])
    with c.bloco(1):
        c.aceita(1, c.faz("excluir_status", ger, projeto=p, status=livre), "(status sem uso)")
        c.v(1, not acha(lista(), livre), "status sem uso fora da lista", "")


@criterio("18.4",
          "Mudada a categoria de Awaiting review para concluído, os marcos dessas tarefas ficam concluídos e a meta, alcançada",
          "As tarefas continuam em Awaiting review, sem entrada nova em seus históricos",
          "O resumo deixa de listá-las como precisando de atenção")
def test_RF18_04_mudar_categoria(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    mk2 = m.marco(p, w.g)
    m.tarefa(p, w.mk, status="concluido")
    b = m.tarefa(p, w.mk, status="revisao")
    c3 = m.tarefa(p, mk2, status="revisao")
    hb, hc = len(historico(c, ger, p, b)), len(historico(c, ger, p, c3))
    at_antes = ids(c.le("resumo", ger, projeto=p)["atencao"], [b, c3])
    c.aceita(1, c.faz("editar_status", ger, projeto=p, status=w.st["revisao"], categoria="concluida"))
    with c.bloco(1):
        for mk in (w.mk, mk2):
            e = ver(c, ger, "marco", p, mk).get("estado")
            c.v(1, e == "concluido", f"{mk.titulo} concluído", e)
        s = ver(c, ger, "meta", p, w.g).get("situacao")
        c.v(1, s == "alcancada", "meta alcançada", s)
    with c.bloco(2):
        for t, n in ((b, hb), (c3, hc)):
            st = tarefa(c, ger, p, t).get("status")
            c.v(2, bate(st, w.st["revisao"]), "tarefa segue em Awaiting review", st)
            c.v(2, len(historico(c, ger, p, t)) == n, "histórico sem entrada nova", len(historico(c, ger, p, t)) - n)
    with c.bloco(3):
        c.v(3, len(at_antes) == 2, "antes: as duas em atenção", len(at_antes))
        at = ids(c.le("resumo", ger, projeto=p)["atencao"], [b, c3])
        c.v(3, not at, "depois: nenhuma em atenção", at)


# =============================================================================== RF19
@criterio("19.1",
          "A criação da tarefa gera uma entrada com autor e data e hora",
          "Cada mudança de título, descrição, início, fim, prioridade, esforço, responsável, status, marco, pai e sprint gera uma entrada com autor, valor antigo e valor novo",
          "Comentário criado, editado e excluído gera uma entrada para cada ação",
          "Dependência adicionada e removida aparece no histórico das duas tarefas",
          "As entradas vêm em ordem cronológica")
def test_RF19_01_entradas_do_historico(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    mk2 = m.marco(p, w.g)
    sp = m.sprint(p)
    t = m.tarefa(p, w.mk, "Título original", ator=ger)
    outro, pai = m.tarefa(p, w.mk), m.tarefa(p, w.mk)
    mudancas = [("titulo", {"titulo": "Título novo"}), ("descricao", {"descricao": "Descrição nova"}),
                ("inicio", {"inicio": d(-4)}), ("fim", {"fim": d(12)}), ("prioridade", {"prioridade": "alta"}),
                ("esforco", {"esforco": "XL"}), ("responsavel", {"responsavel": w.col}),
                ("status", {"status": w.st["andamento"]}), ("marco", {"marco": mk2}), ("sprint", {"sprint": sp}),
                ("pai", {"pai": pai})]
    for campo, k in mudancas:
        c.prep("definir_sprint_tarefa" if campo == "sprint" else "editar_tarefa", ger, projeto=p, tarefa=t, **k)
    com = m.comentar(p, "tarefa", t, ger, "Comentário inicial")
    c.prep("editar_comentario_tarefa", ger, projeto=p, tarefa=t, comentario=com, texto="Comentário editado")
    c.prep("excluir_comentario_tarefa", ger, projeto=p, tarefa=t, comentario=com)
    c.prep("adicionar_dependencia", ger, projeto=p, tarefa=t, depende_de=outro)
    c.prep("remover_dependencia", ger, projeto=p, tarefa=t, depende_de=outro)
    h = historico(c, w.conv if hasattr(w, "conv") else ger, p, t)
    with c.bloco(1):
        cr = hist(h, "criacao", autor=ger)
        c.v(1, len(cr) == 1 and cr[0].get("quando"), "1 entrada de criação com autor e data/hora", len(cr))
    with c.bloco(2):
        for campo, _ in mudancas:
            es = hist(h, campo, autor=ger)
            c.v(2, len(es) >= 1 and all("antigo" in e and "novo" in e for e in es), f"entrada de {campo} pelo gerente", len(es))
        c.v(2, len(hist(h, "titulo", antigo="Título original", novo="Título novo")) == 1,
            "título: Título original → Título novo", [(e.get("antigo"), e.get("novo")) for e in hist(h, "titulo")])
        c.v(2, len(hist(h, "responsavel", antigo=None, novo=w.col)) == 1, "responsável: nenhum → colaborador",
            [(e.get("antigo"), e.get("novo")) for e in hist(h, "responsavel")])
    with c.bloco(3):
        n = len(hist(h, "comentario", autor=ger))
        c.v(3, n == 3, "3 entradas de comentário (criado, editado, excluído)", n)
    with c.bloco(4):
        c.v(4, len(hist(h, "dependencia")) == 2, "tarefa: 2 entradas de dependência", len(hist(h, "dependencia")))
        ho = hist(historico(c, ger, p, outro), "dependencia")
        c.v(4, len(ho) == 2, "outra tarefa: 2 entradas de dependência", len(ho))
    with c.bloco(5):
        quando = [str(e.get("quando")) for e in h]
        c.v(5, quando == sorted(quando) and h[0].get("campo") == "criacao", "datas crescentes, começando pela criação",
            h[0].get("campo"))


@criterio("19.2",
          "Tentativas de alterar ou excluir o histórico (PUT, PATCH, DELETE e POST) são recusadas, e o histórico não muda",
          "O convidado e o colaborador veem o histórico de uma tarefa do projeto")
def test_RF19_02_historico_imutavel_e_visivel(c):
    m = c.m
    w = m.padrao(convidado=True)
    p, ger = w.p, w.ger
    t = m.tarefa(p, w.mk)
    c.prep("editar_tarefa", ger, projeto=p, tarefa=t, titulo="Renomeada")
    with c.bloco(1):
        antes = historico(c, ger, p, t)
        for metodo in ("PUT", "PATCH", "DELETE", "POST"):
            r = c.forca("historico_tarefa", ger, metodo, projeto=p, tarefa=t)
            c.v(1, not r.ok, f"{metodo} na rota do histórico não é aceito", r.status)
        if "historico_entrada" in c.s.ad.OPERACOES and antes and antes[0].get("id") is not None:
            for metodo in ("PUT", "PATCH", "DELETE"):
                r = c.forca("historico_entrada", ger, metodo, projeto=p, tarefa=t, entrada=antes[0]["id"])
                c.v(1, not r.ok, f"{metodo} na rota de uma entrada não é aceito", r.status)
        c.v(1, historico(c, ger, p, t) == antes, "histórico inalterado", "")
    with c.bloco(2):
        for u in (w.conv, w.col):
            h = c.faz("historico_tarefa", u, projeto=p, tarefa=t)
            c.v(2, h.ok and len(h.dados or []) == 2, f"{u.rotulo} vê as 2 entradas", h.status)


@criterio("19.3",
          "Prioridade e status mudados numa só atualização geram uma entrada cada, com o colaborador como autor e os valores antigo e novo",
          "A atualização seguinte, sem mudanças, não gera entrada")
def test_RF19_03_uma_entrada_por_campo(c):
    m = c.m
    w = m.padrao()
    p, col = w.p, w.col
    t = m.tarefa(p, w.mk, resp=col, prioridade="media")
    n0 = len(historico(c, col, p, t))
    c.aceita(1, c.faz("editar_tarefa", col, projeto=p, tarefa=t, prioridade="alta", status=w.st["andamento"]))
    with c.bloco(1):
        novas = historico(c, col, p, t)[n0:]
        c.v(1, sorted(x.get("campo") for x in novas) == ["prioridade", "status"], "2 entradas: prioridade e status",
            [x.get("campo") for x in novas])
        pr = hist(novas, "prioridade", autor=col)
        c.v(1, len(pr) == 1 and _val_ok(pr[0].get("antigo"), "prioridade", "media")
            and _val_ok(pr[0].get("novo"), "prioridade", "alta"), "prioridade: média → alta, pelo colaborador",
            [(x.get("antigo"), x.get("novo")) for x in pr])
        st = hist(novas, "status", autor=col, antigo=w.st["aberto"], novo=w.st["andamento"])
        c.v(1, len(st) == 1, "status: Open → In progress, pelo colaborador",
            [(x.get("antigo"), x.get("novo")) for x in hist(novas, "status")])
    with c.bloco(2):
        n1 = len(historico(c, col, p, t))
        c.aceita(2, c.faz("editar_tarefa", col, projeto=p, tarefa=t, prioridade="alta", status=w.st["andamento"]),
                 "(sem mudanças)")
        c.v(2, len(historico(c, col, p, t)) == n1, "nenhuma entrada nova", len(historico(c, col, p, t)) - n1)


@criterio("19.4",
          "O histórico da tarefa A (não finalizada) registra a mudança de sprint de S1 para S2, com o gerente como autor",
          "O histórico da tarefa B (concluída) não tem entrada nova")
def test_RF19_04_transferencia_no_historico(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s1, s2 = m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)
    a = m.tarefa(p, w.mk, sprint=s1)
    b = m.tarefa(p, w.mk, status="concluido", sprint=s1)
    na, nb = len(historico(c, ger, p, a)), len(historico(c, ger, p, b))
    c.aceita(1, c.faz("transferir_sprint", ger, projeto=p, origem=s1, destino=s2))
    with c.bloco(1):
        novas = historico(c, ger, p, a)[na:]
        ok = hist(novas, "sprint", autor=ger, antigo=s1, novo=s2)
        c.v(1, len(novas) == 1 and len(ok) == 1, "1 entrada nova: sprint S1 → S2, pelo gerente",
            [(x.get("campo"), x.get("antigo"), x.get("novo")) for x in novas])
    with c.bloco(2):
        c.v(2, len(historico(c, ger, p, b)) == nb, "nenhuma entrada nova", len(historico(c, ger, p, b)) - nb)


# =============================================================================== RF20
def _sit(c, ator, p, sp):
    return c.le("ver_sprint", ator, projeto=p, sprint=sp).get("situacao")


def _projeto_com_sprint(m, inicio, fim, feitas=0, total=0):
    p = m.projeto()
    sp = m.sprint(p, inicio=inicio, fim=fim)
    if total:
        mk = m.marco(p, m.meta(p))
        for i in range(total):
            m.tarefa(p, mk, status="concluido" if i < feitas else None, sprint=sp)
    return p, sp


@criterio("20.1",
          "O gerente cria, edita e exclui sprint, inclusive com datas fora do período do projeto",
          "Início amanhã: planejada; início hoje ou fim hoje: atual; fim ontem: concluída",
          "Sprint atual com 74% decorrido e < 75%, 75% e < 75%, 75% e 75%: só a segunda está em risco")
def test_RF20_01_sprints_e_situacoes(c):
    m = c.m
    w = m.padrao()
    p, ger, adm = w.p, w.ger, w.adm
    with c.bloco(1):
        r = c.faz("criar_sprint", ger, projeto=p, nome="Fora do projeto", inicio=d(p.fim + 10), fim=d(p.fim + 20))
        c.aceita(1, r, "(datas depois do fim do projeto)")
        sp = E(id=r.dados["id"], nome="Fora do projeto")
        c.aceita(1, c.faz("editar_sprint", ger, projeto=p, sprint=sp, nome="Renomeada", fim=d(p.fim + 25)))
        x = c.le("ver_sprint", ger, projeto=p, sprint=sp)
        c.v(1, x.get("nome") == "Renomeada" and str(x.get("fim"))[:10] == d(p.fim + 25), "nome e fim novos",
            (x.get("nome"), x.get("fim")))
        c.aceita(1, c.faz("excluir_sprint", ger, projeto=p, sprint=sp))
    with c.bloco(2):
        passada, corrente, futura = m.sprint(p, inicio=-20, fim=-1), m.sprint(p, inicio=0, fim=5), m.sprint(p, inicio=6, fim=10)
        p2, ate_hoje = _projeto_com_sprint(m, -10, 0, feitas=1, total=1)
        for sp, proj, esp, nome in ((futura, p, "planejada", "início amanhã (+6 aqui: início futuro)"),
                                    (corrente, p, "atual", "início hoje"), (ate_hoje, p2, "atual", "fim hoje"),
                                    (passada, p, "concluida", "fim ontem")):
            c.v(2, _sit(c, adm, proj, sp) == esp, f"{nome}: {esp}", _sit(c, adm, proj, sp))
    with c.bloco(3):
        # 37/50 = 74% decorrido; 3/4 = 75% decorrido. Sem tarefas o progresso é 0%; 3 de 4 concluídas = 75%.
        pa, a = _projeto_com_sprint(m, -37, 13)
        pb, b = _projeto_com_sprint(m, -3, 1)
        pc, c3 = _projeto_com_sprint(m, -3, 1, feitas=3, total=4)
        sa, sb, sc = _sit(c, adm, pa, a), _sit(c, adm, pb, b), _sit(c, adm, pc, c3)
        c.v(3, sa == "atual", "74% decorrido, 0%: atual", sa)
        c.v(3, sb == "em_risco", "75% decorrido, 0%: em risco", sb)
        c.v(3, sc == "atual", "75% decorrido, 75%: atual", sc)


@criterio("20.2",
          "A sprint concluída não é editada e não recebe tarefas, nem diretamente nem por transferência",
          "Uma tarefa pode sair da sprint concluída",
          "Colocada em outra sprint, a tarefa sai da anterior")
def test_RF20_02_sprint_concluida(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s = m.sprint(p, inicio=-3, fim=3)
    s2 = m.sprint(p, inicio=4, fim=10)
    t1, t2 = m.tarefa(p, w.mk, sprint=s), m.tarefa(p, w.mk, sprint=s)
    t3 = m.tarefa(p, w.mk, sprint=s2)
    c.prep("editar_sprint", w.adm, projeto=p, sprint=s, inicio=d(-10), fim=d(-4))   # agora o fim já passou

    def foto():
        return (c.le("ver_sprint", w.adm, projeto=p, sprint=s), tarefa(c, w.adm, p, t3).get("sprint"))

    with c.bloco(1):
        c.v(1, foto()[0].get("situacao") == "concluida", "sprint concluída", foto()[0].get("situacao"))
        antes = foto()
        r = c.faz("editar_sprint", ger, espera="conflict", projeto=p, sprint=s, nome="Editada")
        c.recusa(1, r, antes, foto(), "editar sprint concluída")
        r = c.faz("definir_sprint_tarefa", ger, espera="validation_error", projeto=p, tarefa=t3, sprint=s)
        c.recusa(1, r, antes, foto(), "pôr tarefa na sprint concluída")
        r = c.faz("transferir_sprint", ger, espera="validation_error", projeto=p, origem=s2, destino=s)
        c.recusa(1, r, antes, foto(), "transferir para sprint concluída")
    with c.bloco(2):
        c.aceita(2, c.faz("remover_sprint_tarefa", ger, projeto=p, tarefa=t1))
        c.v(2, vazio(tarefa(c, ger, p, t1).get("sprint")), "tarefa sem sprint", tarefa(c, ger, p, t1).get("sprint"))
    with c.bloco(3):
        c.aceita(3, c.faz("definir_sprint_tarefa", ger, projeto=p, tarefa=t2, sprint=s2))
        c.v(3, bate(tarefa(c, ger, p, t2).get("sprint"), s2), "tarefa na outra sprint", tarefa(c, ger, p, t2).get("sprint"))
        c.v(3, c.le("ver_sprint", ger, projeto=p, sprint=s).get("total") == 0, "sprint anterior com 0 tarefas",
            c.le("ver_sprint", ger, projeto=p, sprint=s).get("total"))


@criterio("20.3",
          "A sprint mostra o total de tarefas, o número em cada categoria e o progresso (subtarefas contam; canceladas fora do progresso)",
          "Uma nova transferência a partir da mesma sprint substitui o instantâneo")
def test_RF20_03_indicadores_e_instantaneo(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s, s2 = m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)
    m.tarefa(p, w.mk, status="concluido", sprint=s)
    b = m.tarefa(p, w.mk, sprint=s)
    m.tarefa(p, w.mk, pai=b, sprint=s)
    m.tarefa(p, w.mk, status="cancelado", sprint=s)
    m.tarefa(p, w.mk, status="andamento", sprint=s)

    def ind():
        x = c.le("ver_sprint", ger, projeto=p, sprint=s)
        k = x.get("por_categoria", {})
        return (x.get("total"), k.get("nao_iniciada"), k.get("iniciada"), k.get("concluida"), k.get("cancelada")), x.get("progresso")

    with c.bloco(1):
        n, prog = ind()
        c.v(1, n == (5, 2, 1, 1, 1), "total 5; não iniciadas 2, iniciadas 1, concluídas 1, canceladas 1", n)
        c.v(1, pct_ok(prog, 25), "progresso 25% (1 de 4)", prog)
    with c.bloco(2):
        c.aceita(2, c.faz("transferir_sprint", ger, projeto=p, origem=s, destino=s2), "(primeira)")
        nova = m.tarefa(p, w.mk, sprint=s)
        c.v(2, ind()[0][0] == 5, "depois da 1ª transferência e de uma tarefa nova: total ainda 5 (instantâneo)", ind()[0])
        c.aceita(2, c.faz("transferir_sprint", ger, projeto=p, origem=s, destino=s2), "(segunda)")
        n, prog = ind()
        c.v(2, n[0] == 3 and pct_ok(prog, 50), "depois da 2ª: total 3 e progresso 50% (1 de 2)", (n, prog))
        c.v(2, bate(tarefa(c, ger, p, nova).get("sprint"), s2), "a tarefa nova foi para a outra sprint", "")


@criterio("20.4",
          "No burndown, a tarefa concluída num dia deixa de ser pendente a partir daquele dia, e não nos dias anteriores",
          "As tarefas canceladas não são contadas no burndown")
def test_RF20_04_burndown_em_dias_passados(c):
    import time_machine
    m = c.m
    # Simulação de tempo: o relógio avança 1 dia e depois 2 dias. Depois de cada avanço os atores refazem o login.
    base = dt.datetime.combine(dt.date.today(), dt.time(12, 0), tzinfo=dt.timezone.utc)
    with time_machine.travel(base, tick=True) as relogio:
        w = m.padrao()
        p, adm = w.p, w.adm
        dia0 = d(0)
        sp = m.sprint(p, inicio=0, fim=10)
        t1, t2 = m.tarefa(p, w.mk, resp=adm, sprint=sp), m.tarefa(p, w.mk, resp=adm, sprint=sp)
        m.tarefa(p, w.mk, resp=adm, sprint=sp)
        m.tarefa(p, w.mk, status="cancelado", sprint=sp)
        m.mudar_status(p, t1, "concluido")                      # dia 0
        relogio.shift(dt.timedelta(days=1))
        m.relogin(adm)
        m.mudar_status(p, t2, "concluido")                      # dia 1
        relogio.shift(dt.timedelta(days=2))
        m.relogin(adm)
        bd = c.le("ver_sprint", adm, projeto=p, sprint=sp).get("burndown") or []
        dias = [(dt.date.fromisoformat(dia0) + dt.timedelta(days=i)).isoformat() for i in range(4)]
        obtido = {str(x.get("dia"))[:10]: x.get("pendentes") for x in bd}
        with c.bloco(1):
            # 3 contadas. Dia 0: T1 concluída → 2 pendentes. Dia 1: T2 concluída → 1. Dias 2 e 3: 1.
            c.v(1, [obtido.get(x) for x in dias] == [2, 1, 1, 1], "pendentes por dia: 2, 1, 1, 1",
                [obtido.get(x) for x in dias])
            c.v(1, len(bd) == 4, "4 entradas (do início até hoje)", len(bd))
        with c.bloco(2):
            c.v(2, max(obtido.values(), default=0) <= 3, "nenhum dia conta a cancelada (máximo 3)", obtido)


@criterio("20.5",
          "Criar sprint começando no dia D, criar sprint que engloba S e editar T para começar em D são recusados",
          "A sprint de D + 1 até antes do início de T é criada")
def test_RF20_05_sobreposicao_no_limite(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s = m.sprint(p, inicio=10, fim=15)           # C = +10, D = +15
    t = m.sprint(p, inicio=20, fim=25)

    def foto():
        return [c.le("ver_sprint", w.adm, projeto=p, sprint=x) for x in (s, t)], len(c.le("resumo", w.adm, projeto=p)["sprints"])

    with c.bloco(1):
        tentativas = [("criar começando em D", lambda: c.faz("criar_sprint", ger, "validation_error", projeto=p,
                                                              nome="Em D", inicio=d(15), fim=d(17))),
                      ("criar englobando S", lambda: c.faz("criar_sprint", ger, "validation_error", projeto=p,
                                                           nome="Engloba", inicio=d(8), fim=d(17))),
                      ("editar T para começar em D", lambda: c.faz("editar_sprint", ger, "validation_error", projeto=p,
                                                                    sprint=t, inicio=d(15)))]
        for nome, tenta in tentativas:
            antes = foto()
            c.recusa(1, tenta(), antes, foto(), nome)
    with c.bloco(2):
        c.aceita(2, c.faz("criar_sprint", ger, projeto=p, nome="Entre as duas", inicio=d(16), fim=d(18)))


@criterio("20.6",
          "Só as tarefas das categorias não iniciada e iniciada vão para S2",
          "S1 passa a mostrar os indicadores do momento da transferência e continua em risco, mesmo que suas tarefas mudem depois",
          "O resumo mostra, para S1 e S2, os mesmos indicadores das próprias sprints")
def test_RF20_06_transferencia_de_sprint_em_risco(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s1 = m.sprint(p, inicio=-3, fim=1)           # 3/4 = 75% decorrido; progresso 1/3 = 33% → em risco
    s2 = m.sprint(p, inicio=5, fim=10)
    u = m.tarefa(p, w.mk, sprint=s1)
    i = m.tarefa(p, w.mk, status="andamento", sprint=s1)
    dn = m.tarefa(p, w.mk, status="concluido", sprint=s1)
    k = m.tarefa(p, w.mk, status="cancelado", sprint=s1)

    def ind(sp):
        x = c.le("ver_sprint", ger, projeto=p, sprint=sp)
        kk = x.get("por_categoria", {})
        return {"situacao": x.get("situacao"), "total": x.get("total"),
                "cat": (kk.get("nao_iniciada"), kk.get("iniciada"), kk.get("concluida"), kk.get("cancelada")),
                "progresso": x.get("progresso")}

    antes = ind(s1)
    c.aceita(1, c.faz("transferir_sprint", ger, projeto=p, origem=s1, destino=s2))
    with c.bloco(1):
        onde = [tarefa(c, ger, p, t).get("sprint") for t in (u, i, dn, k)]
        c.v(1, bate(onde[0], s2) and bate(onde[1], s2), "não iniciada e iniciada em S2", onde[:2])
        c.v(1, bate(onde[2], s1) and bate(onde[3], s1), "concluída e cancelada ficam em S1", onde[2:])
    with c.bloco(2):
        c.v(2, antes["situacao"] == "em_risco" and antes["total"] == 4, "antes: em risco, 4 tarefas", antes)
        c.v(2, ind(s1) == antes, "depois da transferência: mesmos indicadores", ind(s1))
        c.aceita(2, c.faz("remover_sprint_tarefa", ger, projeto=p, tarefa=dn), "(tirar a concluída de S1)")
        c.v(2, ind(s1) == antes, "depois de S1 mudar: ainda os mesmos indicadores", ind(s1))
    with c.bloco(3):
        res = c.le("resumo", ger, projeto=p)["sprints"]
        for sp, nome in ((s1, "S1"), (s2, "S2")):
            r, x = acha(res, sp) or {}, ind(sp)
            k_ = x["cat"]
            igual = (r.get("situacao") == x["situacao"] and r.get("progresso") == x["progresso"]
                     and r.get("concluidas") == k_[2] and r.get("contadas") == x["total"] - k_[3])
            c.v(3, igual, f"{nome}: resumo = sprint ({x['situacao']}, {x['progresso']}%, {k_[2]} de {x['total'] - k_[3]})",
                (r.get("situacao"), r.get("progresso"), r.get("concluidas"), r.get("contadas")))


@criterio("20.7",
          "Adicionado o marco M à sprint S2, todas as tarefas e subtarefas não finalizadas de M ficam em S2, inclusive as que estavam em S1",
          "As tarefas concluídas de M ficam onde estavam",
          "S1 deixa de contar as tarefas movidas, e S2 passa a contá-las")
def test_RF20_07_marco_em_sprint(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s1, s2 = m.sprint(p, inicio=-3, fim=3), m.sprint(p, inicio=4, fim=10)
    dn = m.tarefa(p, w.mk, status="concluido", sprint=s1)
    a = m.tarefa(p, w.mk)
    b = m.tarefa(p, w.mk, sprint=s1)
    bs = m.tarefa(p, w.mk, pai=b)
    c.aceita(1, c.faz("adicionar_marco_sprint", ger, projeto=p, sprint=s2, marco=w.mk))
    with c.bloco(1):
        for t, nome in ((a, "tarefa sem sprint"), (b, "tarefa que estava em S1"), (bs, "subtarefa")):
            sp = tarefa(c, ger, p, t).get("sprint")
            c.v(1, bate(sp, s2), f"{nome} em S2", sp)
    with c.bloco(2):
        sp = tarefa(c, ger, p, dn).get("sprint")
        c.v(2, bate(sp, s1), "concluída continua em S1", sp)
    with c.bloco(3):
        t1 = c.le("ver_sprint", ger, projeto=p, sprint=s1).get("total")
        t2 = c.le("ver_sprint", ger, projeto=p, sprint=s2).get("total")
        c.v(3, (t1, t2) == (1, 3), "S1 com 1 tarefa e S2 com 3", (t1, t2))


@criterio("20.8",
          "O burndown tem uma entrada por dia, do início da sprint até hoje",
          "Todos os dias anteriores a hoje mostram todas as tarefas contadas como pendentes",
          "Hoje mostra uma tarefa pendente a menos")
def test_RF20_08_burndown_com_tarefa_reaberta(c):
    m = c.m
    w = m.padrao()
    p, adm = w.p, w.adm
    sp = m.sprint(p, inicio=-3, fim=5)
    t1, t2 = m.tarefa(p, w.mk, resp=adm, sprint=sp), m.tarefa(p, w.mk, resp=adm, sprint=sp)
    m.tarefa(p, w.mk, resp=adm, sprint=sp)
    for t, chave in ((t1, "concluido"), (t2, "concluido"), (t2, "andamento")):
        c.aceita(1, c.faz("mudar_status_tarefa", adm, projeto=p, tarefa=t, status=w.st[chave]), f"({chave})")
    bd = c.le("ver_sprint", adm, projeto=p, sprint=sp).get("burndown") or []
    obtido = {str(x.get("dia"))[:10]: x.get("pendentes") for x in bd}
    with c.bloco(1):
        c.v(1, len(bd) == 4 and sorted(obtido) == [d(-3), d(-2), d(-1), d(0)], "4 entradas: de -3 dias até hoje", sorted(obtido))
    with c.bloco(2):
        c.v(2, [obtido.get(d(n)) for n in (-3, -2, -1)] == [3, 3, 3], "3 pendentes em cada dia anterior",
            [obtido.get(d(n)) for n in (-3, -2, -1)])
    with c.bloco(3):
        c.v(3, obtido.get(d(0)) == 2, "2 pendentes hoje", obtido.get(d(0)))


@criterio("20.9",
          "Excluída a sprint S, suas tarefas continuam existindo, sem sprint, na coluna nenhum do kanban por sprint",
          "O histórico de cada tarefa registra a mudança de sprint de S para nenhuma, com o gerente como autor",
          "O resumo não lista mais S, e uma nova sprint pode ser criada nas datas que S tinha")
def test_RF20_09_excluir_sprint(c):
    m = c.m
    w = m.padrao()
    p, ger = w.p, w.ger
    s = m.sprint(p, inicio=-3, fim=3)
    t1 = m.tarefa(p, w.mk, sprint=s)
    t2 = m.tarefa(p, w.mk, status="concluido", sprint=s)
    c.aceita(1, c.faz("excluir_sprint", ger, projeto=p, sprint=s))
    with c.bloco(1):
        for t in (t1, t2):
            sp = tarefa(c, ger, p, t).get("sprint")
            c.v(1, vazio(sp), f"{t.titulo} existe e está sem sprint", sp)
        nenhum = _coluna(c.le("kanban", ger, projeto=p, agrupar="sprint"), None)
        c.v(1, nenhum is not None and len(ids(nenhum["cartoes"], [t1, t2])) == 2, "as duas na coluna nenhum",
            nenhum and len(nenhum["cartoes"]))
    with c.bloco(2):
        for t in (t1, t2):
            h = hist(historico(c, ger, p, t), "sprint", autor=ger, antigo=s, novo=None)
            c.v(2, len(h) == 1, f"{t.titulo}: sprint S → nenhuma, pelo gerente", len(h))
    with c.bloco(3):
        c.v(3, not acha(c.le("resumo", ger, projeto=p)["sprints"], s), "S fora do resumo", "")
        c.aceita(3, c.faz("criar_sprint", ger, projeto=p, nome="Nas mesmas datas", inicio=d(-3), fim=d(3)))


# =============================================================================== RF21
def _no(h, titulo):
    return next((n for n in h if n.get("titulo") == titulo), None)


@criterio("21.1",
          "A cópia de uma tarefa com subtarefas para um marco de outro projeto mantém título, descrição, datas, prioridade e esforço",
          "Os originais não mudam",
          "A cópia não leva dependências de tarefas não copiadas; o marco copiado não tem dono nem dependência de outro marco",
          "Copiar uma subtarefa sem o pai é recusado; com data fora do projeto de destino a cópia é recusada, nada é copiado e a resposta lista os itens")
def test_RF21_01_copia_de_tarefa(c):
    m = c.m
    w = m.padrao()
    pa, adm = w.p, w.adm
    pb = m.projeto()
    mb = m.marco(pb, m.meta(pb))
    gb = m.meta(pb)
    pc = m.projeto(inicio=0, fim=2)
    mc = m.marco(pc, m.meta(pc, inicio=0, fim=2), inicio=0, fim=2)
    mk_dep = m.marco(pa, w.g)
    mk = m.marco(pa, w.g, "Marco ZCOPIA", dono=w.ger, depende_de=mk_dep)
    ext = m.tarefa(pa, w.mk)
    t = m.tarefa(pa, mk, "Tarefa ZORIGEM", inicio=-2, fim=4, prioridade="alta", esforco="L")
    c.prep("editar_tarefa", adm, projeto=pa, tarefa=t, descricao="Descrição da origem")
    s1 = m.tarefa(pa, mk, "Subtarefa ZUM", pai=t, inicio=-2, fim=4)
    m.tarefa(pa, mk, "Subtarefa ZDOIS", pai=t, inicio=-1, fim=3)
    c.prep("adicionar_dependencia", adm, projeto=pa, tarefa=t, depende_de=ext)
    campos = ("titulo", "descricao", "prioridade", "esforco")
    original = tarefa(c, adm, pa, t)
    r = c.faz("copiar_tarefa", adm, projeto=pb, origem=pa, tarefa=t, marco_destino=mb)
    copia = None
    with c.bloco(1):
        c.aceita(1, r)
        copia = E(id=r.dados["id"])
        x = tarefa(c, adm, pb, copia)
        c.v(1, all(x.get(k) == original.get(k) for k in campos), "título, descrição, prioridade e esforço iguais",
            {k: x.get(k) for k in campos})
        c.v(1, (str(x.get("inicio"))[:10], str(x.get("fim"))[:10]) == (d(-2), d(4)), "datas iguais",
            (x.get("inicio"), x.get("fim")))
        no = _no(c.le("hierarquia", adm, projeto=pb), "Tarefa ZORIGEM") or {}
        subs = sorted(s.get("titulo") for s in no.get("subtarefas") or [])
        c.v(1, subs == ["Subtarefa ZDOIS", "Subtarefa ZUM"], "as duas subtarefas copiadas sob a cópia", subs)
    with c.bloco(2):
        c.v(2, tarefa(c, adm, pa, t) == original, "tarefa original inalterada", "")
        no = _no(c.le("hierarquia", adm, projeto=pa), "Tarefa ZORIGEM") or {}
        c.v(2, len(no.get("subtarefas") or []) == 2, "original ainda com 2 subtarefas", len(no.get("subtarefas") or []))
    with c.bloco(3):
        c.v(3, not tarefa(c, adm, pb, copia).get("depende_de"), "cópia sem dependências", tarefa(c, adm, pb, copia).get("depende_de"))
        rm = c.faz("copiar_marco", adm, projeto=pb, origem=pa, marco=mk, meta_destino=gb)
        c.aceita(3, rm)
        xm = ver(c, adm, "marco", pb, E(id=rm.dados["id"]))
        c.v(3, vazio(xm.get("dono")) and vazio(xm.get("depende_de")), "marco copiado sem dono e sem dependência",
            (xm.get("dono"), xm.get("depende_de")))
    with c.bloco(4):
        antes = c.le("hierarquia", adm, projeto=pb)
        r = c.faz("copiar_tarefa", adm, espera="validation_error", projeto=pb, origem=pa, tarefa=s1, marco_destino=mb)
        c.recusa(4, r, antes, c.le("hierarquia", adm, projeto=pb), "copiar subtarefa sem o pai")
        antes = c.le("hierarquia", adm, projeto=pc)
        r = c.faz("copiar_tarefa", adm, espera="validation_error", projeto=pc, origem=pa, tarefa=t, marco_destino=mc)
        c.recusa(4, r, antes, c.le("hierarquia", adm, projeto=pc), "copiar com datas fora do destino")
        c.v(4, mencao(r, t) is not None, "resposta lista a tarefa fora das datas", mencao(r, t))


@criterio("21.2",
          "O projeto B recebe uma cópia do marco com as tarefas e subtarefas na mesma hierarquia e com as mesmas dependências entre elas",
          "As cópias não têm responsável, comentários nem sprint, começam no status padrão de B e recebem os próximos IDs de B",
          "O histórico de cada cópia contém só a criação, feita pelo Administrador")
def test_RF21_02_copia_de_marco(c):
    m = c.m
    w = m.padrao()
    pa, adm = w.p, w.adm
    pb = m.projeto()
    gb = m.meta(pb)
    mb = m.marco(pb, gb)
    m.tarefa(pb, mb)
    m.tarefa(pb, mb)                                   # B já usou os IDs 1 e 2
    c.prep("editar_projeto", adm, projeto=pb, responsavel_padrao=adm)
    sp = m.sprint(pa)
    mk = m.marco(pa, w.g, "Marco ZMOVEL")
    t1 = m.tarefa(pa, mk, "Tarefa ZA", resp=w.col, status="concluido")
    m.tarefa(pa, mk, "Subtarefa ZA1", pai=t1, resp=w.col)
    t2 = m.tarefa(pa, mk, "Tarefa ZB", resp=w.ger, sprint=sp)
    m.comentar(pa, "tarefa", t2, w.ger)
    c.prep("adicionar_dependencia", adm, projeto=pa, tarefa=t2, depende_de=t1)
    r = c.faz("copiar_marco", adm, projeto=pb, origem=pa, marco=mk, meta_destino=gb)
    c.aceita(1, r)
    copias = {}
    with c.bloco(1):
        novo = ver(c, adm, "marco", pb, E(id=r.dados["id"]))
        c.v(1, novo.get("titulo") == "Marco ZMOVEL", "marco copiado com o mesmo título", novo.get("titulo"))
        h = c.le("hierarquia", adm, projeto=pb)
        na, nb = _no(h, "Tarefa ZA") or {}, _no(h, "Tarefa ZB") or {}
        sub = _no(na.get("subtarefas") or [], "Subtarefa ZA1")
        c.v(1, bool(na) and bool(nb) and sub is not None and not nb.get("subtarefas"),
            "ZA (com a subtarefa ZA1) e ZB no projeto B", [n.get("titulo") for n in h])
        copias = {"ZA": E(id=na["id"]), "ZA1": E(id=sub["id"]), "ZB": E(id=nb["id"])}
        deps = tarefa(c, adm, pb, copias["ZB"]).get("depende_de") or []
        c.v(1, len(deps) == 1 and acha(deps, copias["ZA"]) is not None, "cópia de ZB depende da cópia de ZA", deps)
    with c.bloco(2):
        numeros = []
        for nome, e in copias.items():
            x = tarefa(c, adm, pb, e)
            numeros.append(x.get("numero"))
            c.v(2, vazio(x.get("responsavel")) and vazio(x.get("sprint")) and x.get("comentarios") == 0,
                f"{nome}: sem responsável, sem sprint, 0 comentários", (x.get("responsavel"), x.get("sprint"), x.get("comentarios")))
            c.v(2, bate(x.get("status"), pb.st["aberto"]), f"{nome}: status padrão de B (Open)", x.get("status"))
        c.v(2, sorted(numeros) == [3, 4, 5], "IDs 3, 4 e 5 no projeto B", sorted(numeros))
    with c.bloco(3):
        for nome, e in copias.items():
            h = historico(c, adm, pb, e)
            c.v(3, len(h) == 1 and len(hist(h, "criacao", autor=adm)) == 1, f"{nome}: só a criação, pelo Administrador",
                [x.get("campo") for x in h])
