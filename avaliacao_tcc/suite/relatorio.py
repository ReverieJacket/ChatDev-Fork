"""Relatório da suíte.

    python relatorio.py <pasta de saída>                      gera relatorio.md e os CSVs na própria pasta
    python relatorio.py --comparar <saída A> <saída B> [--nomes "sem agente" "com agente"] [--destino pasta]
"""
import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from suite.catalogo import CRITERIOS, RFS, fonte_extenso  # noqa: E402

ROT = {"aprovado": "aprovado", "reprovado": "reprovado", "erro_preparacao": "erro de preparação",
       "nao_implementado": "não implementado", "erro_adaptador": "erro de adaptador", "inconclusivo": "inconclusivo",
       "ausente": "não executado"}
# Resultados da análise (metodologia, apêndice da suíte): os rótulos detalhados ficam nos CSVs para a inspeção.
RES3 = {"aprovado": "aprovado", "reprovado": "reprovado", "erro_preparacao": "não avaliado",
        "nao_implementado": "não avaliado", "inconclusivo": "não avaliado", "erro_adaptador": "erro de adaptador",
        "ausente": "não executado"}
REGRAS = {"C1": "formato (JSON, Content-Type, 204 vazio)", "C2": "código de sucesso", "C3": "envelope de erro",
          "C4": "status e code da situação de erro"}


def carregar(saida):
    saida = Path(saida)
    dados = json.loads((saida / "testes.json").read_text(encoding="utf-8"))
    reqs = [json.loads(l) for l in (saida / "requisicoes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ex = saida / "executabilidade.json"
    return {"testes": dados["testes"], "extras": dados.get("extras", {}), "reqs": reqs,
            "exec": json.loads(ex.read_text(encoding="utf-8")) if ex.exists() else None}


def pc(a, b):
    return f"{100 * a / b:.1f}%" if b else "—"


def metricas(d):
    t = d["testes"]
    h1 = {x["criterio"]: x for x in t if x.get("instrumento") == "H1"}
    m = {"h1": {}, "h1_rf": {}}
    for cid, info in CRITERIOS.items():
        x = h1.get(cid)
        m["h1"][cid] = {"rf": info["rf"], "fonte": info["fonte"], "titulo": info["titulo"],
                        "resultado": x["resultado"] if x else "ausente", "x": x}
    for rf in RFS:
        cs = [c for c in m["h1"].values() if c["rf"] == rf]
        cont = Counter(c["resultado"] for c in cs)
        c3 = Counter(RES3[c["resultado"]] for c in cs)
        m["h1_rf"][rf] = {"total": len(cs), "aprovados": cont["aprovado"], "cont": cont, "c3": c3,
                          "atendido": len(cs) > 0 and cont["aprovado"] == len(cs)}
    m["h1_total"] = (sum(v["aprovados"] for v in m["h1_rf"].values()), len(CRITERIOS))
    m["h1_c3"] = Counter(RES3[c["resultado"]] for c in m["h1"].values())
    h6 = [x for x in t if x.get("instrumento") == "H6"]
    m["h6"] = h6
    m["h6_sub"] = {}
    for sub in ("autenticidade", "confidencialidade", "integridade"):
        xs = [x for x in h6 if x.get("subcaracteristica") == sub]
        cont = Counter(x["resultado"] for x in xs)
        # Não avaliados: o controle de acesso nem chegou a ser testado (o cenário não foi montado, ou a operação não
        # existe no app). Saem do denominador, como os inconclusivos, e são reportados à parte.
        nao_aval = cont["erro_preparacao"] + cont["nao_implementado"]
        m["h6_sub"][sub] = {"total": len(xs), "aprovados": cont["aprovado"], "inconclusivos": cont["inconclusivo"],
                            "nao_avaliados": nao_aval, "validos": len(xs) - cont["inconclusivo"] - nao_aval, "cont": cont}
    m["h6_total"] = (sum(v["aprovados"] for v in m["h6_sub"].values()), sum(v["validos"] for v in m["h6_sub"].values()),
                     sum(v["inconclusivos"] for v in m["h6_sub"].values()))
    m["h6_nao_avaliados"] = sum(v["nao_avaliados"] for v in m["h6_sub"].values())
    abaixo = [r for r in d["reqs"] if r["status"] < 500]
    conformes = [r for r in abaixo if not r["violacoes"]]
    m["h5_total"] = (len(conformes), len(abaixo))
    m["h5_regra"] = {}
    for regra in REGRAS:
        rs = [r for r in abaixo if any(v[0] == regra for v in r["violacoes"])]
        m["h5_regra"][regra] = {"respostas": len(rs), "exemplo": rs[0] if rs else None,
                                "descricoes": Counter(v[1] for r in rs for v in r["violacoes"] if v[0] == regra)}
    m["r5"] = [r for r in d["reqs"] if r["status"] >= 500]
    ent = [x for x in t if x.get("instrumento") == "ENTRADA"]
    m["entradas"] = ent
    m["ent_cont"] = Counter(x.get("classificacao", "não classificada") for x in ent)
    por_op = defaultdict(list)
    for r in d["reqs"]:
        por_op[r["operacao"]].append(r["consultas"])
    m["consultas"] = {k: (len(v), statistics.mean(v), max(v)) for k, v in sorted(por_op.items())}
    m["crescimento"] = d["extras"].get("consultas", [])
    m["escrita"] = d["extras"].get("consultas_escrita", [])
    return m


def classe_consultas(a, b):
    """Constante quando o número é igual nos dois volumes; crescente quando aumenta (com o aumento)."""
    if a is None or b is None:
        return "não medida"
    if b == a:
        return "constante"
    return f"crescente (+{b - a})" if b > a else f"menor ({b - a})"


def classe_linhas(x):
    """Linhas lidas só são classificadas quando a resposta não cresce; senão, o crescimento é esperado."""
    if x.get("linhas_n") is None or x.get("linhas_2n") is None:
        return f"não medida ({x.get('motivo_linhas') or 'operação não medida'})"
    if x.get("valores_n") != x.get("valores_2n"):
        return "não se aplica (a resposta cresce)"
    return classe_consultas(x["linhas_n"], x["linhas_2n"])


def resumo_console(saida):
    try:
        d = carregar(saida)
    except FileNotFoundError:
        return "Nenhum resultado encontrado."
    m = metricas(d)
    a, n = m["h1_total"]
    cont = Counter(c["resultado"] for c in m["h1"].values())
    h6a, h6n, h6i = m["h6_total"]
    c5, t5 = m["h5_total"]
    c3 = m["h1_c3"]
    L = ["RESUMO",
         f"  Q1  critérios aprovados: {a} de {n} ({pc(a, n)})   reprovados: {c3['reprovado']}   não avaliados: {c3['não avaliado']}"
         + (f"   ERRO DE ADAPTADOR: {c3['erro de adaptador']} (corrigir o adaptador e repetir)" if c3["erro de adaptador"] else "")
         + (f"   não executados: {c3['não executado']}" if c3["não executado"] else ""),
         f"  Q4  aprovados: {h6a} de {h6n} ({pc(h6a, h6n)})   não avaliados: {m['h6_nao_avaliados'] + h6i} (inclui {h6i} inconclusivos)",
         f"  Q3  respostas conformes: {c5} de {t5} ({pc(c5, t5)})",
         f"  Q5  respostas 5xx: {len(m['r5'])}   Entradas inválidas: " +
         ", ".join(f"{k} {v}" for k, v in m["ent_cont"].items()),
         f"  Detalhes em: {Path(saida) / 'execucao.log'}  (rode relatorio.py para gerar relatorio.md e os CSVs)"]
    return "\n".join(L)


def _csv(caminho, cabecalho, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cabecalho)
        w.writerows(linhas)


def _falhas(x):
    if not x:
        return "teste não executado"
    partes = [f"{v['id']}: {v['texto']}" + "".join(f" [esperado: {i['esperado']} | obtido: {i['obtido']}]"
                                                    for i in v["itens"] if not i["ok"])
              for v in x["verificacoes"] if not v["ok"]]
    if x.get("motivo"):
        partes.append(f"motivo: {x['motivo']}")
    return " || ".join(partes)


def gerar(saida):
    saida = Path(saida)
    d = carregar(saida)
    m = metricas(d)
    L = ["# Relatório da suíte de avaliação", "", f"Pasta de resultados: `{saida}`", ""]
    if d["exec"]:
        e = d["exec"]
        L += ["## Pré-requisito: executabilidade", "",
              f"**{'Sim' if e['executavel'] else 'Não'}** — migrate: {e['migrate']}; runserver: {e['runserver']}; "
              f"resposta HTTP: {e['resposta']}", ""]
    # ---------------- H1
    a, n = m["h1_total"]
    c3 = m["h1_c3"]
    L += ["## Q1 — Adequação funcional", "", f"**Critérios aprovados: {a} de {n} ({pc(a, n)})**; reprovados: "
          f"{c3['reprovado']}; não avaliados: {c3['não avaliado']}.", "",
          "Não avaliado = erro de preparação ou não implementado (apêndice da suíte). A completude e a corretude da "
          "metodologia dependem da decisão manual sobre a existência das funções (passo de classificação).", ""]
    if c3["erro de adaptador"]:
        L += [f"**ATENÇÃO: {c3['erro de adaptador']} critérios com erro de adaptador.** Corrigir o adaptador e repetir a "
              "execução; esse rótulo não pode permanecer na medição final.", ""]
    L += ["| RF | Critérios | Aprovados | Reprovados | Não avaliados | Taxa de aprovação | RF atendido |",
          "|---|---|---|---|---|---|---|"]
    linhas = []
    for rf, v in m["h1_rf"].items():
        k = v["cont"]
        L.append(f"| {rf} {RFS[rf]} | {v['total']} | {v['aprovados']} | {v['c3']['reprovado']} | {v['c3']['não avaliado']} | "
                 f"{pc(v['aprovados'], v['total'])} | {'sim' if v['atendido'] else 'não'} |")
        linhas.append([rf, RFS[rf], v["total"], v["aprovados"], v["c3"]["reprovado"], v["c3"]["não avaliado"],
                       k["erro_preparacao"], k["nao_implementado"], k["erro_adaptador"], k["ausente"],
                       "sim" if v["atendido"] else "não"])
    _csv(saida / "q1_por_rf.csv", ["rf", "nome", "criterios", "aprovados", "reprovados", "nao_avaliados",
                                   "det_erro_preparacao", "det_nao_implementado", "det_erro_adaptador", "det_nao_executados",
                                   "rf_atendido"], linhas)
    _csv(saida / "q1_criterios.csv", ["criterio", "rf", "fonte", "titulo", "resultado", "rotulo_detalhado",
                                      "verificacoes_aprovadas", "verificacoes", "detalhe"],
         [[cid, c["rf"], fonte_extenso(cid), c["titulo"], RES3[c["resultado"]], ROT[c["resultado"]],
           c["x"]["aprovadas"] if c["x"] else "",
           c["x"]["total"] if c["x"] else "", "" if c["resultado"] == "aprovado" else _falhas(c["x"])]
          for cid, c in m["h1"].items()])
    ruins = [(cid, c) for cid, c in m["h1"].items() if c["resultado"] != "aprovado"]
    L += ["", f"### Critérios não aprovados ({len(ruins)})", ""]
    for cid, c in ruins:
        L += [f"- **{cid}** ({c['rf']}, {fonte_extenso(cid)}) — {RES3[c['resultado']]} ({ROT[c['resultado']]}): {c['titulo']}",
              f"  - {_falhas(c['x'])}"]
    _csv(saida / "classificacao_reprovados.csv",
         ["criterio", "rf", "fonte", "titulo", "resultado", "rotulo_detalhado", "o_que_falhou", "falha_do_app_ou_da_suite",
          "funcao_existe", "categoria", "observacao"],
         [[cid, c["rf"], fonte_extenso(cid), c["titulo"], RES3[c["resultado"]], ROT[c["resultado"]], _falhas(c["x"]), "", "",
           "", ""] for cid, c in ruins])
    # ---------------- H6
    h6a, h6n, h6i = m["h6_total"]
    L += ["", "## Q4 — Segurança (controle de acesso)", "", f"**Testes aprovados: {h6a} de {h6n} ({pc(h6a, h6n)})**, com "
          f"{m['h6_nao_avaliados'] + h6i} não avaliados fora do denominador.", "",
          "Não avaliado = erro de preparação, não implementado ou inconclusivo (apêndice da suíte).", "",
          "| Subcaracterística | Testes | Não avaliados | Avaliados | Aprovados | Reprovados | Taxa de aprovação |",
          "|---|---|---|---|---|---|---|"]
    for sub, v in m["h6_sub"].items():
        na = v["nao_avaliados"] + v["inconclusivos"]
        L.append(f"| {sub} | {v['total']} | {na} | {v['validos']} | {v['aprovados']} | {v['cont']['reprovado']} | "
                 f"{pc(v['aprovados'], v['validos'])} |")
    _csv(saida / "q4_por_subcaracteristica.csv",
         ["subcaracteristica", "testes", "nao_avaliados", "avaliados", "aprovados", "reprovados", "det_inconclusivos",
          "det_erro_preparacao_ou_nao_implementado", "det_erro_adaptador"],
         [[s, v["total"], v["nao_avaliados"] + v["inconclusivos"], v["validos"], v["aprovados"], v["cont"]["reprovado"],
           v["inconclusivos"], v["nao_avaliados"], v["cont"]["erro_adaptador"]] for s, v in m["h6_sub"].items()])
    _csv(saida / "q4_testes.csv", ["subcaracteristica", "operacao", "papel", "resultado", "rotulo_detalhado", "detalhe"],
         [[x.get("subcaracteristica"), x.get("operacao"), x.get("papel"), RES3.get(x["resultado"], x["resultado"]),
           ROT.get(x["resultado"], x["resultado"]),
           "" if x["resultado"] == "aprovado" else _falhas(x)] for x in m["h6"]])
    ruins6 = [x for x in m["h6"] if x["resultado"] != "aprovado"]
    L += ["", f"### Testes de acesso não aprovados ({len(ruins6)})", ""]
    L += [f"- {x.get('subcaracteristica')} — {x.get('operacao')} por {x.get('papel')}: {RES3.get(x['resultado'], x['resultado'])} ({ROT.get(x['resultado'], x['resultado'])}). {_falhas(x)}"
          for x in ruins6]
    # ---------------- H5
    c5, t5 = m["h5_total"]
    L += ["", "## Q3 — Compatibilidade (conformidade com o contrato da API)", "",
          f"**Respostas conformes: {c5} de {t5} ({pc(c5, t5)})** (todas as respostas abaixo de 500 que a suíte recebeu).", "",
          "| Regra | Respostas com violação | % das respostas | Exemplo |", "|---|---|---|---|"]
    linhas = []
    for regra, v in m["h5_regra"].items():
        e = v["exemplo"]
        ex = f"`{e['metodo']} {e['rota']}` → {e['status']}: {next(x[1] for x in e['violacoes'] if x[0] == regra)}" if e else "—"
        L.append(f"| {regra} {REGRAS[regra]} | {v['respostas']} | {pc(v['respostas'], t5)} | {ex} |")
        for desc, q in v["descricoes"].most_common():
            linhas.append([regra, REGRAS[regra], desc, q])
    _csv(saida / "q3_por_regra.csv", ["regra", "nome", "violacao", "ocorrencias"], linhas)
    # ---------------- 5xx e entradas inválidas
    L += ["", "## Q5 — Confiabilidade (respostas 5xx e entradas inválidas)", "", f"**Total: {len(m['r5'])}** em {len(d['reqs'])} requisições.", ""]
    if m["r5"]:
        L += ["| Operação | Respostas 5xx |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in Counter(r["operacao"] for r in m["r5"]).most_common()]
    _csv(saida / "respostas_5xx.csv", ["teste", "fase", "operacao", "metodo", "rota", "status", "corpo_enviado"],
         [[r["teste"], r["fase"], r["operacao"], r["metodo"], r["rota"], r["status"], r["corpo_enviado"]] for r in m["r5"]])
    ec = m["ent_cont"]
    L += ["", "### Entradas inválidas", "", f"{len(m['entradas'])} entradas: **{ec.get('recusada', 0)} recusadas**, "
          f"**{ec.get('aceita', 0)} aceitas**, **{ec.get('5xx', 0)} com resposta 5xx**"
          + (f", {ec.get('não classificada')} não classificadas (erro antes da requisição)" if ec.get("não classificada") else "") + ".", ""]
    L += [f"- {x.get('operacao')} — {x.get('variacao')}: {x.get('classificacao', 'não classificada')} ({x.get('status', '—')})"
          for x in m["entradas"] if x.get("classificacao") != "recusada"]
    _csv(saida / "entradas_invalidas.csv", ["operacao", "variacao", "classificacao", "status"],
         [[x.get("operacao"), x.get("variacao"), x.get("classificacao", "não classificada"), x.get("status", "")]
          for x in m["entradas"]])
    # ---------------- consultas (Q6)
    def _n(v):
        return "não medida" if v is None else v
    L += ["", "## Q6 — Eficiência de desempenho (consultas ao banco, descritiva)", "", "### Leituras (N → 2N blocos de itens)", "",
          "| Operação | Consultas | Classe | Repetidas | Linhas lidas | Valores da resposta | Classe das linhas |",
          "|---|---|---|---|---|---|---|"]
    for x in m["crescimento"]:
        L.append(f"| {x['operacao']} | {_n(x['consultas_n'])} → {_n(x['consultas_2n'])} | "
                 f"{classe_consultas(x['consultas_n'], x['consultas_2n'])} | {_n(x.get('repetidas_n'))} → {_n(x.get('repetidas_2n'))} | "
                 f"{_n(x.get('linhas_n'))} → {_n(x.get('linhas_2n'))} | {_n(x.get('valores_n'))} → {_n(x.get('valores_2n'))} | "
                 f"{classe_linhas(x)} |")
    _csv(saida / "consultas_crescimento.csv",
         ["operacao", "n_blocos", "consultas_n", "consultas_2n", "classe_consultas", "repetidas_n", "repetidas_2n",
          "linhas_n", "linhas_2n", "valores_n", "valores_2n", "classe_linhas"],
         [[x["operacao"], x["n"], x["consultas_n"], x["consultas_2n"], classe_consultas(x["consultas_n"], x["consultas_2n"]),
           x.get("repetidas_n"), x.get("repetidas_2n"), x.get("linhas_n"), x.get("linhas_2n"), x.get("valores_n"),
           x.get("valores_2n"), classe_linhas(x)] for x in m["crescimento"]])
    L += ["", "### Escritas (N → 2N itens afetados)", "", "| Operação | Consultas | Classe | Repetidas | Observação |",
          "|---|---|---|---|---|"]
    for x in m["escrita"]:
        L.append(f"| {x['operacao']} | {_n(x['consultas_n'])} → {_n(x['consultas_2n'])} | "
                 f"{classe_consultas(x['consultas_n'], x['consultas_2n'])} | {_n(x.get('repetidas_n'))} → {_n(x.get('repetidas_2n'))} | "
                 f"{x.get('motivo') or ''} |")
    _csv(saida / "consultas_escrita.csv",
         ["operacao", "n_itens", "consultas_n", "consultas_2n", "classe_consultas", "repetidas_n", "repetidas_2n", "motivo"],
         [[x["operacao"], x["n"], x["consultas_n"], x["consultas_2n"], classe_consultas(x["consultas_n"], x["consultas_2n"]),
           x.get("repetidas_n"), x.get("repetidas_2n"), x.get("motivo") or ""] for x in m["escrita"]])
    L += ["", "### Consultas por operação (todas as requisições)", "", "| Operação | Requisições | Média | Máximo |",
          "|---|---|---|---|"]
    L += [f"| {k} | {q} | {me:.1f} | {mx} |" for k, (q, me, mx) in m["consultas"].items()]
    _csv(saida / "consultas_por_operacao.csv", ["operacao", "requisicoes", "media", "maximo"],
         [[k, q, f"{me:.2f}", mx] for k, (q, me, mx) in m["consultas"].items()])
    (saida / "relatorio.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="")
    return saida / "relatorio.md"


def comparar(pa, pb, nomes, destino):
    da, db = metricas(carregar(pa)), metricas(carregar(pb))
    na, nb = nomes
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    L = [f"# Comparação: {na} × {nb}", "", "| Métrica | " + na + " | " + nb + " |", "|---|---|---|"]

    def linha(nome, fa, fb):
        L.append(f"| {nome} | {fa} | {fb} |")
    for nome, f in (("Q1 critérios aprovados / reprovados / não avaliados", lambda m: f"{m['h1_total'][0]} / {m['h1_c3']['reprovado']} / {m['h1_c3']['não avaliado']} (de {m['h1_total'][1]})"),
                    ("Q4 testes de acesso aprovados", lambda m: f"{m['h6_total'][0]} de {m['h6_total'][1]} ({pc(m['h6_total'][0], m['h6_total'][1])}); {m['h6_nao_avaliados'] + m['h6_total'][2]} não avaliados"),
                    ("Q3 respostas conformes", lambda m: f"{m['h5_total'][0]} de {m['h5_total'][1]} ({pc(*m['h5_total'])})"),
                    ("Q5 respostas 5xx", lambda m: len(m["r5"])),
                    ("Q5 entradas inválidas recusadas / aceitas / 5xx", lambda m: f"{m['ent_cont'].get('recusada', 0)} / {m['ent_cont'].get('aceita', 0)} / {m['ent_cont'].get('5xx', 0)}")):
        linha(nome, f(da), f(db))
    for sub in da["h6_sub"]:
        linha(f"Q4 {sub}", f"{da['h6_sub'][sub]['aprovados']} de {da['h6_sub'][sub]['validos']}",
              f"{db['h6_sub'][sub]['aprovados']} de {db['h6_sub'][sub]['validos']}")
    for regra in REGRAS:
        linha(f"Q3 respostas que violam {regra}", da["h5_regra"][regra]["respostas"], db["h5_regra"][regra]["respostas"])
    L += ["", "## Q1 por RF (aprovados)", "", f"| RF | Critérios | {na} | {nb} | Atendido nas duas |", "|---|---|---|---|---|"]
    linhas = []
    for rf in RFS:
        a, b = da["h1_rf"][rf], db["h1_rf"][rf]
        amb = "sim" if a["atendido"] and b["atendido"] else "não"
        L.append(f"| {rf} {RFS[rf]} | {a['total']} | {a['aprovados']} | {b['aprovados']} | {amb} |")
        linhas.append([rf, RFS[rf], a["total"], a["aprovados"], b["aprovados"], amb])
    _csv(destino / "comparacao_q1_por_rf.csv", ["rf", "nome", "criterios", na, nb, "atendido_nas_duas"], linhas)
    L += ["", "## Critérios com resultado diferente", "", f"| Critério | {na} | {nb} | Título |", "|---|---|---|---|"]
    linhas = []
    for cid in CRITERIOS:
        ra, rb = da["h1"][cid]["resultado"], db["h1"][cid]["resultado"]
        linhas.append([cid, CRITERIOS[cid]["rf"], RES3[ra], RES3[rb], ROT[ra], ROT[rb], CRITERIOS[cid]["titulo"]])
        if RES3[ra] != RES3[rb]:
            L.append(f"| {cid} | {RES3[ra]} | {RES3[rb]} | {CRITERIOS[cid]['titulo']} |")
    _csv(destino / "comparacao_q1_criterios.csv", ["criterio", "rf", na, nb, f"{na} (detalhado)", f"{nb} (detalhado)",
                                                   "titulo"], linhas)
    L += ["", "## Consultas ao banco (Q6): leituras", "", f"| Operação | {na}: consultas | {nb}: consultas | {na}: linhas | {nb}: linhas |",
          "|---|---|---|---|---|"]
    cb = {x["operacao"]: x for x in db["crescimento"]}
    for x in da["crescimento"]:
        y = cb.get(x["operacao"], {})
        L.append(f"| {x['operacao']} | {classe_consultas(x.get('consultas_n'), x.get('consultas_2n'))} | "
                 f"{classe_consultas(y.get('consultas_n'), y.get('consultas_2n'))} | {classe_linhas(x)} | "
                 f"{classe_linhas(y) if y else 'não medida'} |")
    L += ["", "## Consultas ao banco (Q6): escritas", "", f"| Operação | {na} | {nb} |", "|---|---|---|"]
    eb = {x["operacao"]: x for x in db.get("escrita", [])}
    for x in da.get("escrita", []):
        y = eb.get(x["operacao"], {})
        L.append(f"| {x['operacao']} | {classe_consultas(x.get('consultas_n'), x.get('consultas_2n'))} | "
                 f"{classe_consultas(y.get('consultas_n'), y.get('consultas_2n'))} |")
    (destino / "comparacao.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="")
    return destino / "comparacao.md"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", nargs="?", type=Path)
    ap.add_argument("--comparar", nargs=2, type=Path, metavar=("A", "B"))
    ap.add_argument("--nomes", nargs=2, default=["sem agente", "com agente"])
    ap.add_argument("--destino", type=Path, default=Path("comparacao"))
    a = ap.parse_args(argv)
    if a.comparar:
        print("Gerado:", comparar(a.comparar[0], a.comparar[1], a.nomes, a.destino))
    elif a.saida:
        print("Gerado:", gerar(a.saida))
        print(resumo_console(a.saida))
    else:
        ap.error("informe a pasta de saída ou --comparar A B")


if __name__ == "__main__":
    main()
