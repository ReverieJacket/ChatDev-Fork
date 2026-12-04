"""CDO por RF: lista de funções candidatas, a partir da cobertura por requisição, e CDO da lista revisada.

    python cdo.py <pasta de saída> --app <pasta do app> [--excluir PADRÃO ...]   gera a lista de candidatas
    python cdo.py --revisado <pasta de saída>                                    calcula o CDO da lista revisada
    python cdo.py --comparar <saída A> <saída B> [--nomes "sem agente" "com agente"] [--destino pasta]

Métrica: CDO (Concern Diffusion over Operations), número de operações (funções e métodos) que implementam um
interesse (Sant'Anna et al., 2003). O interesse é o RF.

Associação entre RF e funções (metodologia, CDO, e Apêndice da suíte): regra de dependência de poda de Eaddy et al.
(2008): uma função implementa um RF se precisar ser removida ou alterada quando o RF é retirado do sistema. O ponto de
partida são as funções executadas pelas requisições de ação dos testes do RF (como em Eaddy et al., 2008, Cerberus:
execução de testes + análise pela regra de poda). Por isso, NÃO há filtro automático: cada candidata é confirmada ou
descartada na revisão, e funções do RF que os testes não executaram são acrescentadas (funcoes_do_app.csv lista todas).

Arquivos gerados pelo primeiro comando, na pasta de saída:
- cdo_candidatas.csv  uma linha por (RF, função executada na ação). Colunas a preencher na revisão: "implementa"
  (sim/não), "caso" (o caso do apêndice aplicado) e "observacao". Para acrescentar uma função, copie a linha dela de
  funcoes_do_app.csv, ponha o RF e marque executada_nos_testes = não.
- funcoes_do_app.csv  todas as funções e métodos do app no escopo, para os acréscimos.
- cdo.md              resumo: candidatas por RF, conferência com o coverage.py, atribuições ambíguas, erros.

Contextos de cobertura: a suíte grava cada requisição no contexto "<teste>|acao" ou "<teste>|preparo". As candidatas
vêm só de "acao"; a preparação monta o estado e não entra.

Regras de atribuição de uma linha executada a uma função:
1. A linha pertence à função mais interna cujo corpo a contém. O corpo vai da primeira instrução do corpo até a
   última linha da função.
2. A linha do "def" e os decoradores não contam: executam quando o módulo é importado, não quando a função é chamada.
3. Linhas fora de qualquer função (nível do módulo ou corpo de classe) não contam.
4. Lambdas, comprehensions e classes definidas dentro de uma função contam como parte dela.
5. Uma função cujo corpo está na mesma linha do "def" é contada pela linha e listada à parte como atribuição ambígua.

Conferência: as candidatas são recalculadas pelas regiões de função do próprio coverage.py, uma implementação
independente, e as diferenças saem no cdo.md.
"""
import argparse
import fnmatch
import ast
import csv
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
OMITIR = ["*/migrations/*", "*/settings.py", "*/settings/*", "*/manage.py", "*/tests/*", "*/test_*.py",
          "*/tests.py", "*/conftest.py", "*/venv/*", "*/.venv/*", "*/env/*", "*/site-packages/*",
          "*/node_modules/*", "*/__pycache__/*"]   # o mesmo escopo da cobertura (rodar.py)
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
from suite.catalogo import CRITERIOS, RFS  # noqa: E402

CONTEXTO = re.compile(r"test_(RF\d\d)_\d+\w*\|(acao|preparo)$")


# ------------------------------------------------------------------ funções de um arquivo
def funcoes(fonte):
    """Lista as funções e métodos do código-fonte: [{"nome", "def", "inicio", "fim", "uma_linha"}].

    "nome" é o nome qualificado (Classe.metodo, externa.<locals>.interna); "def" é a linha do def;
    "inicio" e "fim" delimitam o corpo (regra 1)."""
    arvore = ast.parse(fonte)
    out = []

    def visita(no, prefixo):
        for filho in ast.iter_child_nodes(no):
            if isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nome = f"{prefixo}{filho.name}"
                inicio = filho.body[0].lineno
                out.append({"nome": nome, "def": filho.lineno, "inicio": inicio, "fim": filho.end_lineno,
                            "uma_linha": inicio == filho.lineno})
                visita(filho, f"{nome}.<locals>.")
            elif isinstance(filho, ast.ClassDef):
                visita(filho, f"{prefixo}{filho.name}.")
            else:
                visita(filho, prefixo)

    visita(arvore, "")
    return out


def dono_da_linha(fs, linha):
    """Função mais interna cujo corpo contém a linha (regras 1 a 3), ou None."""
    candidatas = [f for f in fs if f["inicio"] <= linha <= f["fim"]]
    return min(candidatas, key=lambda f: f["fim"] - f["inicio"]) if candidatas else None


def ler_fonte(caminho):
    return Path(caminho).read_text(encoding="utf-8-sig", errors="replace")



def _nome(caminho, base):
    return str(caminho.relative_to(base)).replace("\\", "/") if base and base in caminho.parents else str(caminho)


def candidatas_por_rf(saida, app=None):
    """Funções executadas pelas requisições de ação dos testes de cada RF: {rf: {uid}}, ambíguas e erros."""
    import coverage
    dados = coverage.CoverageData(basename=str(Path(saida) / ".coverage"))
    dados.read()
    base = Path(app).resolve() if app else None
    fun, ambiguas, erros = defaultdict(set), set(), []
    for medido in dados.measured_files():
        caminho = Path(medido)
        nome = _nome(caminho, base)
        try:
            fs = funcoes(ler_fonte(caminho))
        except (OSError, SyntaxError) as e:  # registrado, não descartado em silêncio
            erros.append(f"{nome}: {type(e).__name__}: {e}")
            continue
        for linha, ctxs in dados.contexts_by_lineno(medido).items():
            dono = dono_da_linha(fs, linha)
            if dono is None:
                continue
            for ctx in ctxs:
                m = CONTEXTO.match(ctx)
                if not m or m.group(2) != "acao":
                    continue
                uid = f"{nome}::{dono['nome']}@{dono['def']}"
                if dono["uma_linha"]:
                    ambiguas.add(uid)
                fun[m.group(1)].add(uid)
    return fun, sorted(ambiguas), erros


def funcoes_do_app(app, excluir=()):
    """Todas as funções e métodos dos arquivos .py do app no escopo da cobertura: [(arquivo, funcao, linha_def)]."""
    base = Path(app).resolve()
    out = []
    for caminho in sorted(base.rglob("*.py")):
        rel = "/" + _nome(caminho, base)
        if any(fnmatch.fnmatch(rel, p) for p in list(OMITIR) + list(excluir)):
            continue
        try:
            fs = funcoes(ler_fonte(caminho))
        except (OSError, SyntaxError):
            continue
        out += [(_nome(caminho, base), f["nome"], f["def"]) for f in fs]
    return out


def confere_com_coverage(saida, app, cdo_sem_filtro):
    """Conferência independente: refaz o CDO sem filtro com as regiões de função do próprio coverage.py (relatório
    JSON, coverage 7.5 ou mais novo) e devolve as diferenças por RF. Lista vazia = as duas contagens coincidem."""
    import tempfile
    import coverage
    cov = coverage.Coverage(data_file=str(Path(saida) / ".coverage"))
    cov.load()
    with tempfile.TemporaryDirectory() as tmp:
        destino = Path(tmp) / "cov.json"
        cov.json_report(outfile=str(destino), show_contexts=True, ignore_errors=True)
        rel = json.loads(destino.read_text(encoding="utf-8"))
    base = Path(app).resolve() if app else None
    oraculo, tem_regioes = defaultdict(set), False
    for medido, info in rel["files"].items():
        caminho = Path(medido) if Path(medido).is_absolute() else Path.cwd() / medido
        caminho = caminho.resolve()
        nome = str(caminho.relative_to(base)).replace("\\", "/") if base and base in caminho.parents else str(caminho)
        for fnome, fn in info.get("functions", {}).items():
            tem_regioes = True
            if not fnome:  # região do módulo
                continue
            for ctxs in fn.get("contexts", {}).values():
                for ctx in ctxs:
                    m = CONTEXTO.match(ctx)
                    if m and m.group(2) == "acao":
                        oraculo[m.group(1)].add((nome, fn["start_line"]))
    if not tem_regioes:
        return None
    dif = []
    for rf in sorted(set(oraculo) | set(cdo_sem_filtro)):
        meu = {(u.split("::")[0], int(u.rsplit("@", 1)[1])) for u in cdo_sem_filtro.get(rf, [])}
        if meu != oraculo[rf]:
            dif.append(f"{rf}: só no cdo.py {sorted(meu - oraculo[rf])}; só no coverage.py {sorted(oraculo[rf] - meu)}")
    return dif


def atendidos(saida):
    testes = json.loads((Path(saida) / "testes.json").read_text(encoding="utf-8"))["testes"]
    res = {x["criterio"]: x["resultado"] for x in testes if x.get("instrumento") == "H1"}
    return {rf for rf in RFS if all(res.get(c) == "aprovado" for c, i in CRITERIOS.items() if i["rf"] == rf)}



def _uid_partes(uid):
    arquivo, resto = uid.split("::", 1)
    nome, linha = resto.rsplit("@", 1)
    return arquivo, nome, int(linha)


def _csv_escreve(caminho, cab, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(cab)
        w.writerows(linhas)


def gerar(saida, app, excluir=()):
    saida = Path(saida)
    fun, ambiguas, erros = candidatas_por_rf(saida, app)
    at = atendidos(saida)
    linhas = []
    for rf in RFS:
        for uid in sorted(fun.get(rf, [])):
            arquivo, nome, linha = _uid_partes(uid)
            linhas.append([rf, RFS[rf], "sim" if rf in at else "não", arquivo, nome, linha, "sim", "", "", ""])
    _csv_escreve(saida / "cdo_candidatas.csv", CAB, linhas)
    todas = funcoes_do_app(app, excluir)
    _csv_escreve(saida / "funcoes_do_app.csv", ["arquivo", "funcao", "linha_def"], [list(x) for x in todas])
    conf = confere_com_coverage(saida, app, {rf: sorted(u) for rf, u in fun.items()})
    L = ["# CDO: funções candidatas por RF", "",
         "Candidatas = funções do app executadas pelas requisições de ação dos testes do RF, sem filtro. "
         "Cada uma deve ser confirmada ou descartada pela regra de dependência de poda (cabeçalho de `cdo.py`), "
         "e funções do RF não executadas devem ser acrescentadas a partir de `funcoes_do_app.csv`.", "",
         f"Funções do app no escopo: {len(todas)}.", "",
         "| RF | RF atendido | Candidatas |", "|---|---|---|"]
    L += [f"| {rf} {RFS[rf]} | {'sim' if rf in at else 'não'} | {len(fun.get(rf, []))} |" for rf in RFS]
    L += ["", "Conferência com as regiões de função do coverage.py: "
          + ("não disponível (coverage anterior à 7.5)" if conf is None
             else "as duas listas coincidem em todos os RFs." if not conf
             else f"**{len(conf)} RF(s) com diferença — entender a causa antes de revisar.**")]
    L += [f"- {d}" for d in (conf or [])]
    if ambiguas:
        L += ["", f"Funções de uma linha (atribuição ambígua, regra 5): {len(ambiguas)}"] + [f"- `{x}`" for x in ambiguas]
    if erros:
        L += ["", "Arquivos que não puderam ser analisados:"] + [f"- {e}" for e in erros]
    (saida / "cdo.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="")
    return saida / "cdo.md"


CAB = ["rf", "nome_rf", "rf_atendido", "arquivo", "funcao", "linha_def", "executada_nos_testes", "implementa", "caso",
       "observacao"]


def revisado(saida):
    """Lê cdo_candidatas.csv revisado e grava cdo.json com o CDO por RF. Recusa a lista se houver linha sem decisão."""
    saida = Path(saida)
    with open(saida / "cdo_candidatas.csv", encoding="utf-8-sig", newline="") as fh:
        linhas = list(csv.DictReader(fh, delimiter=";"))
    pendentes = [x for x in linhas if (x.get("implementa") or "").strip().lower() not in ("sim", "não", "nao")]
    if pendentes:
        raise SystemExit(f"{len(pendentes)} linha(s) sem decisão em 'implementa' (sim/não). Ex.: "
                         f"{pendentes[0]['rf']} {pendentes[0]['arquivo']}::{pendentes[0]['funcao']}")
    cdo = defaultdict(set)
    for x in linhas:
        if x["implementa"].strip().lower() == "sim":
            cdo[x["rf"]].add((x["arquivo"], x["funcao"], x["linha_def"]))
    res = {"cdo": {rf: len(cdo.get(rf, ())) for rf in RFS}, "atendidos": sorted(atendidos(saida)),
           "acrescentadas": sum(1 for x in linhas if x["executada_nos_testes"].strip().lower() != "sim"
                                and x["implementa"].strip().lower() == "sim"),
           "descartadas": sum(1 for x in linhas if x["implementa"].strip().lower() != "sim")}
    (saida / "cdo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8", newline="")
    return saida / "cdo.json"


def _carrega(saida):
    arq = Path(saida) / "cdo.json"
    if not arq.exists():
        raise SystemExit(f"{arq} não existe: revise cdo_candidatas.csv e rode  python cdo.py --revisado {saida}")
    return json.loads(arq.read_text(encoding="utf-8"))


def comparar(pa, pb, nomes, destino):
    ra, rb = _carrega(pa), _carrega(pb)
    ambos = sorted(set(ra["atendidos"]) & set(rb["atendidos"]))
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    L = [f"# CDO: {nomes[0]} × {nomes[1]}", "",
         f"RFs atendidos nas duas condições: {len(ambos)} ({', '.join(ambos) or 'nenhum'})", "",
         f"| RF | CDO {nomes[0]} | CDO {nomes[1]} |", "|---|---|---|"]
    L += [f"| {rf} {RFS[rf]} | {ra['cdo'][rf]} | {rb['cdo'][rf]} |" for rf in ambos]
    if ambos:
        for rot, f in (("Média", statistics.mean), ("Mediana", statistics.median)):
            L.append(f"| **{rot}** | {f([ra['cdo'][x] for x in ambos]):.2f} | {f([rb['cdo'][x] for x in ambos]):.2f} |")
    (destino / "comparacao_cdo.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="")
    return destino / "comparacao_cdo.md"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("saida", nargs="?", type=Path)
    ap.add_argument("--app", type=Path, help="pasta do app (a que tem o manage.py)")
    ap.add_argument("--excluir", action="append", default=[], help="padrão de arquivo fora do escopo (pode repetir)")
    ap.add_argument("--revisado", type=Path, metavar="SAIDA", help="calcula o CDO da lista revisada")
    ap.add_argument("--comparar", nargs=2, type=Path, metavar=("A", "B"))
    ap.add_argument("--nomes", nargs=2, default=["sem agente", "com agente"])
    ap.add_argument("--destino", type=Path, default=Path("comparacao"))
    a = ap.parse_args(argv)
    if a.comparar:
        print("Gerado:", comparar(a.comparar[0], a.comparar[1], a.nomes, a.destino))
    elif a.revisado:
        print("Gerado:", revisado(a.revisado))
    elif a.saida:
        if not a.app:
            ap.error("informe --app <pasta do app>")
        print("Gerado:", gerar(a.saida, a.app, a.excluir))
    else:
        ap.error("informe a pasta de saída, --revisado SAIDA ou --comparar A B")


if __name__ == "__main__":
    main()
