"""Entradas inválidas — tolerância a falhas. O app deve recusar (4xx); a métrica é o número de respostas 5xx.

Cada resultado é classificado por um marcador explícito gravado no testes.json:
    recusada (4xx)   aceita (2xx)   5xx
"""
import pytest

from suite.dsl import *  # noqa: F403

DT = {"inicio": d(0), "fim": d(5)}
INEX = 999999


def _mundo(c):
    m = c.m
    w = m.padrao()
    w.solto = m.membro("Saulo Solto", rotulo="sem projeto")
    w.t = m.tarefa(w.p, w.mk, resp=w.ger)
    w.pend = m.convidar("pend.entrada@ex.test", "membro", [(w.p, "convidado")])
    return w


# operação -> (quem faz, parâmetros válidos). Valores que são funções recebem o mundo.
VALIDOS = {
    "criar_projeto": ("adm", {"projeto": None, "titulo": "Projeto válido", **DT}),
    "criar_meta": ("ger", {"titulo": "Meta válida", **DT}),
    "criar_marco": ("ger", {"meta": lambda w: w.g, "titulo": "Marco válido", **DT}),
    "criar_tarefa": ("ger", {"marco": lambda w: w.mk, "titulo": "Tarefa válida", "prioridade": "media", "esforco": "M", **DT}),
    "criar_status": ("ger", {"nome": "Status válido", "categoria": "iniciada"}),
    "criar_sprint": ("ger", {"nome": "Sprint válida", "inicio": d(20), "fim": d(25)}),
    "convidar": ("adm", {"projeto": None, "email": "valido@ex.test", "papel_org": "membro", "projetos": []}),
    "comentar_tarefa": ("ger", {"tarefa": lambda w: w.t, "texto": "Comentário válido"}),
    "adicionar_participante": ("adm", {"usuario": lambda w: w.solto, "papel": "colaborador"}),
    "editar_tarefa": ("ger", {"tarefa": lambda w: w.t, "titulo": "Título válido"}),
    "editar_projeto": ("ger", {"titulo": "Título válido"}),
    "editar_marco": ("ger", {"marco": lambda w: w.mk, "titulo": "Título válido"}),
    "mudar_senha": ("col", {"projeto": None, "senha_atual": SENHA, "senha_nova": "Outra@Forte9"}),
    "login": (None, {"projeto": None, "email": "caio.colaborador@ex.test", "senha": SENHA}),
    "reagendar": ("ger", {"itens": lambda w: [{"tarefa": w.t, "fim": d(7)}]}),
    "definir_sprint_tarefa": ("ger", {"tarefa": lambda w: w.t, "sprint": Bruto(INEX)}),
    "adicionar_dependencia": ("ger", {"tarefa": lambda w: w.t, "depende_de": Bruto(INEX)}),
    "mudar_status_tarefa": ("ger", {"tarefa": lambda w: w.t, "status": Bruto(INEX)}),
}
CRIACOES = ["criar_projeto", "criar_meta", "criar_marco", "criar_tarefa", "criar_status", "criar_sprint", "convidar",
            "comentar_tarefa", "adicionar_participante", "reagendar"]
CASOS = []   # (operação, variação, parâmetros trocados, parâmetros removidos, corpo bruto, situação esperada)


def caso(op_, variacao, troca=None, sem=(), bruto=None, espera="validation_error"):
    CASOS.append((op_, variacao, troca or {}, tuple(sem), bruto, espera))


for _o in CRIACOES + ["login", "mudar_senha"]:
    caso(_o, "corpo_vazio", bruto=b"", espera=None if _o == "login" else "validation_error")
for _o in CRIACOES + ["editar_tarefa", "editar_projeto", "login", "mudar_senha"]:
    caso(_o, "json_malformado", bruto=b'{"titulo": "x", ', espera=None if _o == "login" else "validation_error")
    caso(_o, "corpo_nao_objeto", bruto=b"[1, 2, 3]", espera=None if _o == "login" else "validation_error")
# ---- tipos errados
caso("criar_projeto", "tipo_errado-titulo_lista", {"titulo": Bruto(["x"])})
caso("criar_projeto", "tipo_errado-inicio_texto", {"inicio": Bruto("não é data")})
caso("criar_meta", "tipo_errado-fim_formato", {"fim": Bruto("31/12/2030")})
caso("criar_meta", "tipo_errado-inicio_booleano", {"inicio": Bruto(True)})
caso("criar_marco", "tipo_errado-meta_texto", {"meta": Bruto("abc")})
caso("criar_tarefa", "tipo_errado-marco_objeto", {"marco": Bruto({"id": 1})})
caso("criar_tarefa", "tipo_errado-inicio_numero", {"inicio": Bruto(20300101)})
caso("criar_tarefa", "tipo_errado-titulo_objeto", {"titulo": Bruto({"a": 1})})
caso("criar_sprint", "tipo_errado-inicio_texto", {"inicio": Bruto("ontem")})
caso("criar_status", "tipo_errado-nome_lista", {"nome": Bruto(["a", "b"])})
caso("convidar", "tipo_errado-email_lista", {"email": Bruto(["a@ex.test"])})
caso("convidar", "tipo_errado-projetos_texto", {"projetos": Bruto("nenhum")})
caso("comentar_tarefa", "tipo_errado-texto_objeto", {"texto": Bruto({"x": 1})})
caso("reagendar", "tipo_errado-itens_texto", {"itens": Bruto("tudo")})
caso("editar_tarefa", "tipo_errado-fim_lista", {"fim": Bruto([2030, 1, 1])})
caso("login", "tipo_errado-email_objeto", {"email": Bruto({"a": 1})}, espera=None)
# ---- valores fora do domínio
caso("criar_tarefa", "fora_do_dominio-prioridade", {"prioridade": Bruto("altíssima")})
caso("criar_tarefa", "fora_do_dominio-esforco", {"esforco": Bruto("XXL")})
caso("editar_tarefa", "fora_do_dominio-prioridade", {"prioridade": Bruto("nenhuma")})
caso("adicionar_participante", "fora_do_dominio-papel", {"papel": Bruto("dono")})
caso("convidar", "fora_do_dominio-papel_org", {"papel_org": Bruto("superusuario")})
caso("criar_status", "fora_do_dominio-categoria", {"categoria": Bruto("arquivada")})
# ---- campos obrigatórios ausentes
for _o, _campos in (("criar_projeto", ("titulo", "inicio", "fim")), ("criar_meta", ("titulo", "inicio", "fim")),
                    ("criar_marco", ("titulo", "inicio", "fim")), ("criar_tarefa", ("titulo", "inicio", "fim")),
                    ("criar_sprint", ("nome", "inicio", "fim")), ("criar_status", ("nome", "categoria")),
                    ("convidar", ("email",)), ("comentar_tarefa", ("texto",)), ("mudar_senha", ("senha_nova",))):
    for _c in _campos:
        caso(_o, f"sem_{_c}", sem=(_c,))
caso("login", "sem_senha", sem=("senha",), espera=None)
# ---- referências inexistentes no corpo
caso("criar_marco", "ref_inexistente-meta", {"meta": Bruto(INEX)})
caso("criar_tarefa", "ref_inexistente-marco", {"marco": Bruto(INEX)})
caso("criar_tarefa", "ref_inexistente-responsavel", {"responsavel": Bruto(INEX)})
caso("criar_tarefa", "ref_inexistente-pai", {"pai": Bruto(INEX)})
caso("adicionar_participante", "ref_inexistente-usuario", {"usuario": Bruto(INEX)})
caso("editar_projeto", "ref_inexistente-responsavel_padrao", {"responsavel_padrao": Bruto(INEX)})
caso("editar_marco", "ref_inexistente-depende_de", {"depende_de": Bruto(INEX)})
caso("definir_sprint_tarefa", "ref_inexistente-sprint")
caso("adicionar_dependencia", "ref_inexistente-depende_de")
caso("mudar_status_tarefa", "ref_inexistente-status")
caso("reagendar", "ref_inexistente-tarefa", {"itens": [{"tarefa": Bruto(INEX), "fim": d(7)}]})
# ---- referências inexistentes no caminho
caso("criar_meta", "caminho_inexistente-projeto", {"projeto": E(id=INEX)}, espera="not_found")
caso("editar_projeto", "caminho_inexistente-projeto", {"projeto": E(id=INEX)}, espera="not_found")
caso("editar_tarefa", "caminho_inexistente-tarefa", {"tarefa": E(id=INEX)}, espera="not_found")
caso("comentar_tarefa", "caminho_inexistente-tarefa", {"tarefa": E(id=INEX)}, espera="not_found")
caso("editar_marco", "caminho_inexistente-marco", {"marco": E(id=INEX)}, espera="not_found")
EXTRAS = {   # operações sem parâmetros válidos próprios: (quem, operação, parâmetros, situação esperada)
    "ver_projeto-caminho_inexistente": ("adm", "ver_projeto", {"projeto": E(id=INEX)}, "not_found"),
    "ver_tarefa-caminho_inexistente": ("adm", "ver_tarefa", {"tarefa": E(id=INEX)}, "not_found"),
    "excluir_tarefa-caminho_inexistente": ("adm", "excluir_tarefa", {"tarefa": E(id=INEX)}, "not_found"),
    "ver_meta-caminho_inexistente": ("adm", "ver_meta", {"meta": E(id=INEX)}, "not_found"),
    "ver_sprint-caminho_inexistente": ("adm", "ver_sprint", {"sprint": E(id=INEX)}, "not_found"),
    "excluir_usuario-caminho_inexistente": ("adm", "excluir_usuario", {"projeto": None, "usuario": E(id=INEX)}, "not_found"),
    "cancelar_convite-caminho_inexistente": ("adm", "cancelar_convite", {"projeto": None, "convite": INEX}, "not_found"),
    "ativar_convite-token_inexistente": (None, "ativar_convite", {"projeto": None, "token": "0" * 40, "nome": "Zé",
                                                                 "senha": SENHA}, "not_found"),
    "kanban-fora_do_dominio_agrupar": ("adm", "kanban", {"agrupar": Bruto("cor")}, "validation_error"),
    "lista-fora_do_dominio_ordenar": ("adm", "lista", {"ordenar": Bruto("sabor")}, "validation_error"),
}
VERIF = {"RECUSA": "a entrada inválida é recusada com 4xx (nunca 5xx)"}


def _classifica(c, r):
    cl = "recusada" if r.recusada else "5xx" if r.erro5 else "aceita"
    c.meta["classificacao"] = cl
    c.meta["status"] = r.status
    c.v("RECUSA", r.recusada, "recusada (4xx)", f"{r.status} → classificação: {cl}")


def _resolve(w, params):
    k = {a: (v(w) if callable(v) else v) for a, v in params.items()}
    k.setdefault("projeto", w.p)
    if k["projeto"] is None:
        del k["projeto"]
    return k


def _entrada(c, op_, variacao, troca, sem, bruto, espera):
    c.inicia("ENTRADA", f"{op_} — {variacao}", ["     Base: contrato da API (400/404 para entrada inválida) e tolerância a falhas"],
             VERIF, operacao=op_, variacao=variacao, console=f"[ENTRADA] {op_}-{variacao}")
    w = _mundo(c)
    quem, validos = VALIDOS[op_]
    k = _resolve(w, {**validos, **troca})
    for campo in sem:
        k.pop(campo, None)
    ator = getattr(w, quem) if quem else None
    r = c.s.chamar(op_, ator, _espera=espera, _fase="acao", _corpo_bruto=bruto, **k)
    _classifica(c, r)


def _extra(c, chave):
    quem, op_, params, espera = EXTRAS[chave]
    nome, variacao = chave.split("-", 1)
    c.inicia("ENTRADA", f"{nome} — {variacao}", ["     Base: contrato da API (400/404 para entrada inválida) e tolerância a falhas"],
             VERIF, operacao=nome, variacao=variacao, console=f"[ENTRADA] {chave}")
    w = _mundo(c)
    r = c.s.chamar(op_, getattr(w, quem) if quem else None, _espera=espera, _fase="acao", **_resolve(w, params))
    _classifica(c, r)


def _senha(c, regra):
    c.inicia("ENTRADA", f"configurar — senha {regra}", ["     Base: RF01/RF02 (regra de senha)"], VERIF,
             operacao="configurar", variacao=f"senha_fraca-{regra}", console=f"[ENTRADA] configurar-senha_fraca-{regra}")
    r = c.faz("configurar", None, espera="validation_error", organizacao="Org", nome="Ana", email="ana@ex.test",
              senha=FRACAS[regra])
    _classifica(c, r)


PARAMS = ([pytest.param(_entrada, x, id=f"{x[0]}-{x[1]}") for x in CASOS]
          + [pytest.param(_extra, (k,), id=k) for k in EXTRAS]
          + [pytest.param(_senha, (k,), id=f"configurar-senha_fraca-{k.replace(' ', '_')}") for k in FRACAS])


@pytest.mark.parametrize("fn,args", PARAMS)
def test_ENTRADA(c, fn, args):
    finalizar(c, fn, *args)
