"""Consultas ao banco (descritiva, Q6). Não aprova nem reprova o app: só registra as medidas em testes.json.

Leituras: 18 operações executadas com N e com 2N blocos de itens. Por requisição, registra o número de consultas SQL,
as consultas idênticas repetidas, as linhas lidas do banco e o número de valores da resposta (as linhas lidas só
indicam excesso quando a resposta não cresce).
Cada bloco: 1 meta, 1 marco, 2 tarefas com responsável (uma com subtarefa), 2 comentários, tarefas na sprint,
2 tarefas no marco fixo (para ver_meta e ver_marco), 1 projeto e 1 pessoa (para as listagens de projetos e usuários).

Escritas (v1.3): operações que afetam vários itens, executadas com N e com 2N itens afetados: reagendamento em lote,
cópia de tarefa com subtarefas, mudança de status com recálculo do progresso e exclusão de marco em cascata.
"""
from suite.dsl import *  # noqa: F403
from suite.nucleo import REG, ErroPreparo, NaoImplementado

N = 3


def _bloco(c, w):
    m = c.m
    g = m.meta(w.p)
    mk = m.marco(w.p, g)
    a = m.tarefa(w.p, mk, resp=w.col, sprint=w.sp)
    b = m.tarefa(w.p, mk, resp=w.ger, sprint=w.sp, status="andamento")
    m.tarefa(w.p, mk, pai=a, resp=w.col)
    m.comentar(w.p, "tarefa", a, w.col)
    m.comentar(w.p, "tarefa", w.t0, w.ger)
    c.prep("editar_tarefa", w.ger, projeto=w.p, tarefa=w.t0, titulo=m.seq("Tarefa zero"))
    # v1.3: o marco e a meta fixos ganham tarefas; um projeto e uma pessoa novos fazem as listagens crescer
    m.tarefa(w.p, w.mk, resp=w.ger)
    m.tarefa(w.p, w.mk, resp=w.col, status="concluido")
    m.projeto()
    m.membro(m.seq("Pessoa Bloco"), [(w.p, "colaborador")])
    return b


def _mede(c, w):
    medidas = {}
    ops = [("listar_projetos", w.adm, {}), ("listar_usuarios", w.adm, {}), ("metas_e_marcos", w.ger, {}),
           ("kanban[status]", w.ger, {"agrupar": "status"}), ("kanban[responsavel]", w.ger, {"agrupar": "responsavel"}),
           ("kanban[sprint]", w.ger, {"agrupar": "sprint"}), ("lista", w.ger, {}), ("hierarquia", w.ger, {}),
           ("cronograma", w.ger, {}), ("resumo", w.ger, {}), ("minhas_demandas", w.col, {}), ("listar_status", w.ger, {}),
           ("ver_sprint", w.ger, {"sprint": w.sp}), ("historico_tarefa", w.ger, {"tarefa": w.t0}),
           ("listar_comentarios_tarefa", w.ger, {"tarefa": w.t0}),
           ("ver_projeto", w.ger, {}), ("ver_meta", w.ger, {"meta": w.g}), ("ver_marco", w.ger, {"marco": w.mk})]
    c.s.contar_linhas = True
    try:
        for rotulo, ator, k in ops:
            nome = rotulo.split("[")[0]
            proj = {} if nome in ("listar_projetos", "listar_usuarios") else {"projeto": w.p}
            try:
                r = c.faz(nome, ator, **proj, **k)
                medidas[rotulo] = ({"consultas": r.consultas, "repetidas": r.repetidas, "linhas": r.linhas,
                                    "motivo": r.motivo_linhas, "valores": r.valores} if r.ok else None)
            except NaoImplementado:
                medidas[rotulo] = None
    finally:
        c.s.contar_linhas = False
    return medidas


def _corpo(c):
    c.inicia("DB", f"CONSULTAS — leituras com {N} e {2 * N} blocos", ["     Base: metodologia, Q6 (descritiva)"],
             {"MEDIDA": "consultas, consultas repetidas, linhas lidas e valores da resposta de cada leitura com N e 2N blocos"},
             console="[DB] leituras N → 2N")
    m = c.m
    w = m.padrao()
    w.sp = m.sprint(w.p, inicio=-3, fim=10)
    w.t0 = m.tarefa(w.p, w.mk, resp=w.ger)
    for _ in range(N):
        _bloco(c, w)
    com_n = _mede(c, w)
    for _ in range(N):
        _bloco(c, w)
    com_2n = _mede(c, w)
    saida = []
    for k in com_n:
        a, b = com_n[k] or {}, com_2n[k] or {}
        saida.append({"operacao": k, "n": N,
                      "consultas_n": a.get("consultas"), "consultas_2n": b.get("consultas"),
                      "repetidas_n": a.get("repetidas"), "repetidas_2n": b.get("repetidas"),
                      "linhas_n": a.get("linhas"), "linhas_2n": b.get("linhas"),
                      "valores_n": a.get("valores"), "valores_2n": b.get("valores"),
                      "motivo_linhas": a.get("motivo") or b.get("motivo")})
    REG.extras["consultas"] = saida
    medidos = sum(v is not None for v in com_2n.values())
    c.v("MEDIDA", True, "operações medidas", f"{medidos} de {len(com_2n)}")
    c.meta["_forca"] = "descritivo"


# ---------------------------------------------------------------------------------------------------- escritas
def _escrita(c, w, op_, k):
    """Monta k itens afetados e executa a operação uma vez. Devolve a resposta ou um motivo."""
    m = c.m
    if op_ == "reagendar":
        mk = m.marco(w.p, w.g)
        ts = [m.tarefa(w.p, mk) for _ in range(k)]
        return c.faz("reagendar", w.adm, projeto=w.p, itens=[{"tarefa": t, "fim": d(12)} for t in ts])
    if op_ == "copiar_tarefa":
        mk = m.marco(w.p, w.g)
        t = m.tarefa(w.p, mk)
        for _ in range(k):
            m.tarefa(w.p, mk, pai=t)
        return c.faz("copiar_tarefa", w.adm, projeto=w.p2, origem=w.p, tarefa=t, marco_destino=w.mk2)
    if op_ == "mudar_status_tarefa":
        mk = m.marco(w.p, w.g)
        ts = [m.tarefa(w.p, mk, resp=w.adm) for _ in range(k)]
        return c.faz("mudar_status_tarefa", w.adm, projeto=w.p, tarefa=ts[0], status=w.st["concluido"])
    if op_ == "excluir_marco":
        mk = m.marco(w.p, w.g)
        for _ in range(k):
            m.tarefa(w.p, mk)
        return c.faz("excluir_marco", w.adm, projeto=w.p, marco=mk, confirmar=True)
    raise ValueError(op_)


ESCRITAS = ["reagendar", "copiar_tarefa", "mudar_status_tarefa", "excluir_marco"]


def _corpo_escrita(c):
    c.inicia("DB", f"CONSULTAS — escritas com {N} e {2 * N} itens afetados", ["     Base: metodologia, Q6 (descritiva)"],
             {"MEDIDA": "consultas e consultas repetidas de cada escrita com N e 2N itens afetados"},
             console="[DB] escritas N → 2N")
    m = c.m
    w = m.padrao()
    w.p2 = m.projeto()
    w.g2 = m.meta(w.p2)
    w.mk2 = m.marco(w.p2, w.g2)
    saida = []
    for op_ in ESCRITAS:
        res = {}
        for k in (N, 2 * N):
            try:
                r = _escrita(c, w, op_, k)
                res[k] = ({"consultas": r.consultas, "repetidas": r.repetidas} if r.ok
                          else {"motivo": f"respondeu {r.status}"})
            except NaoImplementado:
                res[k] = {"motivo": "não implementada"}
            except ErroPreparo as ex:
                res[k] = {"motivo": f"preparação: {ex}"[:200]}
        a, b = res[N], res[2 * N]
        saida.append({"operacao": op_, "n": N,
                      "consultas_n": a.get("consultas"), "consultas_2n": b.get("consultas"),
                      "repetidas_n": a.get("repetidas"), "repetidas_2n": b.get("repetidas"),
                      "motivo": a.get("motivo") or b.get("motivo")})
    REG.extras["consultas_escrita"] = saida
    medidos = sum(x["consultas_2n"] is not None for x in saida)
    c.v("MEDIDA", True, "operações medidas", f"{medidos} de {len(saida)}")
    c.meta["_forca"] = "descritivo"


def test_CONSULTAS_crescimento(c):
    finalizar(c, _corpo)


def test_CONSULTAS_escrita(c):
    finalizar(c, _corpo_escrita)
