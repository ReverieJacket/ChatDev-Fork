"""Vocabulário dos testes: o decorador de critério, o construtor de estado (Mundo) e os comparadores."""
import functools
import json
import re
import unicodedata

import pytest

from .catalogo import CRITERIOS, RFS, fonte_extenso
from .nucleo import (Bruto, E, ErroAdaptador, ErroPreparo, Falha, NaoImplementado, REG, SemRota, d, hoje)

__all__ = ["criterio", "Mundo", "E", "Bruto", "d", "hoje", "SENHA", "FRACAS", "bate", "vazio", "pct", "pct_ok",
           "acha", "hist", "mencao", "ids", "ErroPreparo", "NaoImplementado", "ErroAdaptador", "SemRota", "Falha",
           "finalizar", "W", "ver", "tarefa", "equipe", "papel_de", "historico"]

SENHA = "Senha@Forte1"
FRACAS = {"menos de 8 caracteres": "Ab1@xyz", "sem letra maiúscula": "senha@1234",
          "sem letra minúscula": "SENHA@1234", "sem dígito": "Senha@abcd", "sem caractere especial": "Senha12345"}
VAZIOS = {"", "none", "null", "nenhum", "-", "unassigned", "no sprint", "no assignee", "sem responsável"}


def finalizar(c, fn, *args):
    """Executa o corpo do teste, fecha o bloco de log e traduz o resultado para o pytest."""
    erro = None
    try:
        fn(c, *args)
    except Exception as ex:  # noqa: BLE001
        erro = ex
    res = c.finaliza(erro)
    if res == "descritivo":
        return
    if res == "inconclusivo":
        pytest.skip("inconclusivo: o controle positivo falhou")
    if res != "aprovado":
        pytest.fail(f"{res}: {c.motivo or 'ver execucao.log'}", pytrace=False)


def criterio(cid, *verifs):
    """Liga um teste a um critério do catálogo e declara as verificações (V1, V2...) que ele fará."""
    info = CRITERIOS[cid]

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(c):
            titulo = info["titulo"]
            cab = [f"     CRITÉRIO {cid} — {titulo}",
                   f"     Requisito: {info['rf']} ({RFS[info['rf']]})        Fonte: {fonte_extenso(cid)}"]
            c.inicia("H1", f"CRITÉRIO {cid}", cab, {f"V{i}": t for i, t in enumerate(verifs, 1)},
                     criterio=cid, rf=info["rf"], fonte=info["fonte"], titulo=titulo,
                     console=f"[H1] {cid:<6} {info['rf']}  {info['fonte']:<7}")
            c.cab = [f"[H1] CRITÉRIO {cid} — {titulo}", cab[1], f"     Teste:     {c.teste}"]
            finalizar(c, fn)
        wrapper.criterio = cid
        return wrapper
    return deco


# ----------------------------------------------------------------------------- comparadores
def vazio(v, c=None):
    extras = set(getattr(REG.adaptador, "VALORES_VAZIOS", []) or [])
    if v is None or v == [] or v == {}:
        return True
    return isinstance(v, str) and (v.strip().lower() in VAZIOS or v in extras)


def _rotulos(e):
    return {str(e.get(k)) for k in ("id", "titulo", "nome", "email") if e.get(k) is not None}


def bate(v, e):
    """O valor devolvido pelo app (id, título, nome, e-mail ou objeto com um deles) refere-se à entidade?"""
    if e is None:
        return vazio(v)
    if isinstance(v, dict):
        cand = {str(x) for k, x in v.items() if k in ("id", "titulo", "nome", "email") and x is not None}
    else:
        cand = set() if v is None else {str(v)}
    if isinstance(v, str) and e.get("numero") is not None and v.strip() in (f"#{e.numero}",):
        return True
    return bool(cand & _rotulos(e))


def pct(v):
    """Percentual em 0–100, aceitando 0–100 ou fração 0–1."""
    if v is None:
        return None
    v = float(v)
    return v * 100 if 0 < v <= 1 else v


def pct_ok(v, esperado):
    return v is not None and abs(pct(v) - esperado) <= 1.0


def acha(lista, e, chave=None):
    """Primeiro item da lista que se refere à entidade (pelo próprio item ou por item[chave])."""
    for it in lista or []:
        alvo = it.get(chave) if (chave and isinstance(it, dict)) else it
        if bate(alvo, e):
            return it
    return None


def ids(lista, entidades, chave=None):
    """Quais das entidades aparecem na lista."""
    return [e for e in entidades if acha(lista, e, chave)]


def hist(h, campo, autor=None, antigo="*", novo="*"):
    """Entradas do histórico com o campo dado e, se informados, autor, valor antigo e valor novo."""
    def confere(v, alvo):
        if alvo == "*":
            return True
        if alvo is None:
            return vazio(v)
        if isinstance(alvo, E):
            return bate(v, alvo)
        return str(v) == str(alvo)
    return [x for x in h if x.get("campo") == campo and (autor is None or bate(x.get("autor"), autor))
            and confere(x.get("antigo"), antigo) and confere(x.get("novo"), novo)]


def _escalares(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _escalares(v)
    elif isinstance(x, list):
        for v in x:
            yield from _escalares(v)
    else:
        yield x


def mencao(r, e):
    """Como a resposta identifica a entidade: "titulo", "id" ou None. Procura em todo o corpo."""
    titulo = e.get("titulo") or e.get("nome")
    if titulo and titulo.lower() in r.texto.lower():
        return "titulo"
    if r.json is not None and any(str(v) == str(e.id) for v in _escalares(r.json) if not isinstance(v, bool)):
        return "id"
    return None


def _slug(nome):
    s = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", ".", s.lower()).strip(".")


class W:
    """Mundo padrão de um teste: Administrador, projeto, gerente, colaborador, meta e marco."""

    def __init__(self, **k):
        self.__dict__.update(k)


# ----------------------------------------------------------------------------- construtor de estado
class Mundo:
    """Monta o estado só pela API, sempre na fase de preparação. Qualquer recusa aqui é erro de preparação."""

    def __init__(self, c):
        self.c, self.adm, self.n, self.org = c, None, 0, "Organização Avaliada"

    def seq(self, base):
        self.n += 1
        return f"{base} {self.n:02d}"

    # ---- pessoas
    def instalar(self):
        r = self.c.prep("configurar", None, organizacao=self.org, nome="Ana Admin", email="ana.admin@ex.test",
                        senha=SENHA)
        self.adm = E(nome="Ana Admin", email="ana.admin@ex.test", senha=SENHA, token=r.dados["token"],
                     rotulo="Admin")
        self.adm.id = self.id_de(self.adm.email)
        return self.adm

    def id_de(self, email):
        for u in self.c.prep("listar_usuarios", self.adm).dados:
            if u.get("email") == email:
                return u["id"]
        raise ErroPreparo(f"o usuário {email} não aparece na lista de usuários")

    def convidar(self, email, papel_org="membro", projetos=(), fase="preparo"):
        p = {"email": email, "papel_org": papel_org}
        if papel_org == "membro":
            p["projetos"] = [{"projeto": pr, "papel": pp} for pr, pp in projetos]
        if fase == "preparo":
            return self.c.prep("convidar", self.adm, **p).dados
        return self.c.faz("convidar", self.adm, **p)

    def link(self, conv):
        return conv.get("link") or self.c.prep("obter_link_convite", self.adm, convite=conv["id"]).dados["link"]

    def token_do_link(self, link):
        padrao = getattr(self.c.s.ad, "TOKEN_DO_LINK", None)
        m = re.search(padrao, link or "") if padrao else None
        if not m:
            raise ErroAdaptador(f"TOKEN_DO_LINK não extrai o token do link {link!r}")
        return m.group(1)

    def membro(self, nome, projetos=(), papel_org="membro", rotulo=None):
        email = f"{_slug(nome)}@ex.test"
        conv = self.convidar(email, papel_org, projetos)
        tok = self.token_do_link(self.link(conv))
        r = self.c.prep("ativar_convite", None, token=tok, nome=nome, senha=SENHA)
        u = E(nome=nome, email=email, senha=SENHA, token=r.dados["token"], convite=conv,
              rotulo=rotulo or (projetos[0][1] if projetos else ("Admin 2" if papel_org != "membro" else "membro")))
        u.id = self.id_de(email)
        return u

    def relogin(self, u):
        u.token = self.c.prep("login", None, email=u.email, senha=u.senha).dados["token"]

    # ---- projeto e itens
    def projeto(self, titulo=None, inicio=-40, fim=60):
        titulo = titulo or self.seq("Projeto")
        r = self.c.prep("criar_projeto", self.adm, titulo=titulo, descricao="Projeto de teste", inicio=d(inicio),
                        fim=d(fim))
        p = E(id=r.dados["id"], titulo=titulo, inicio=inicio, fim=fim)
        p.st = self.status(p)
        return p

    def status(self, p, ator=None):
        lista = self.c.prep("listar_status", ator or self.adm, projeto=p).dados
        nomes = ["open", "in progress", "blocked", "awaiting review", "completed", "cancelled"]
        chaves = ["aberto", "andamento", "bloqueado", "revisao", "concluido", "cancelado"]
        st = {}
        for i, (nome, chave) in enumerate(zip(nomes, chaves)):
            item = next((s for s in lista if str(s.get("nome", "")).strip().lower() == nome), None)
            if item is None and i < len(lista):
                item = lista[i]
            if item is None:
                raise ErroPreparo(f'o projeto não tem o status inicial "{nome}"')
            st[chave] = E(id=item["id"], nome=item.get("nome"), categoria=item.get("categoria"))
        return st

    def meta(self, p, titulo=None, inicio=-10, fim=20, ator=None, **k):
        titulo = titulo or self.seq("Meta")
        r = self.c.prep("criar_meta", ator or self.adm, projeto=p, titulo=titulo, inicio=d(inicio), fim=d(fim), **k)
        return E(id=r.dados["id"], titulo=titulo, tipo="meta")

    def marco(self, p, meta, titulo=None, inicio=-10, fim=20, ator=None, **k):
        titulo = titulo or self.seq("Marco")
        r = self.c.prep("criar_marco", ator or self.adm, projeto=p, meta=meta, titulo=titulo, inicio=d(inicio),
                        fim=d(fim), **k)
        return E(id=r.dados["id"], titulo=titulo, tipo="marco")

    def tarefa(self, p, marco, titulo=None, inicio=-5, fim=10, resp=None, status=None, pai=None, ator=None,
               prioridade="media", esforco="M", sprint=None):
        titulo = titulo or self.seq("Subtarefa" if pai else "Tarefa")
        k = {"pai": pai} if pai else {}
        if status and resp is None:
            resp = self.adm
        if resp is not None:
            k["responsavel"] = resp
        r = self.c.prep("criar_tarefa", ator or self.adm, projeto=p, marco=marco, titulo=titulo, inicio=d(inicio),
                        fim=d(fim), prioridade=prioridade, esforco=esforco, **k)
        t = E(id=r.dados["id"], numero=r.dados.get("numero"), titulo=titulo, tipo="tarefa")
        if status:
            self.mudar_status(p, t, status)
        if sprint:
            self.c.prep("definir_sprint_tarefa", self.adm, projeto=p, tarefa=t, sprint=sprint)
        return t

    def mudar_status(self, p, t, chave, ator=None):
        self.c.prep("mudar_status_tarefa", ator or self.adm, projeto=p, tarefa=t, status=p.st[chave])

    def sprint(self, p, nome=None, inicio=-3, fim=3):
        nome = nome or self.seq("Sprint")
        r = self.c.prep("criar_sprint", self.adm, projeto=p, nome=nome, inicio=d(inicio), fim=d(fim))
        return E(id=r.dados["id"], nome=nome)

    def comentar(self, p, tipo, item, ator, texto=None):
        texto = texto or self.seq("Comentário")
        r = self.c.prep(f"comentar_{tipo}", ator, projeto=p, **{tipo: item}, texto=texto)
        return E(id=r.dados["id"], titulo=texto, autor=ator)

    def padrao(self, convidado=False, **kp):
        adm = self.instalar()
        p = self.projeto(**kp)
        ger = self.membro("Gil Gerente", [(p, "gerente")])
        col = self.membro("Caio Colaborador", [(p, "colaborador")])
        w = W(adm=adm, p=p, ger=ger, col=col, st=p.st)
        if convidado:
            w.conv = self.membro("Vera Convidada", [(p, "convidado")])
        w.g = self.meta(p)
        w.mk = self.marco(p, w.g)
        return w


# ----------------------------------------------------------------------------- leituras frequentes
def ver(c, ator, tipo, p, e):
    return c.le(f"ver_{tipo}", ator, projeto=p, **{tipo: e})


def tarefa(c, ator, p, t):
    return c.le("ver_tarefa", ator, projeto=p, tarefa=t)


def equipe(c, ator, p):
    return c.le("listar_participantes", ator, projeto=p)


def papel_de(c, ator, p, u):
    it = acha(equipe(c, ator, p), u, "usuario")
    return it.get("papel") if it else None


def historico(c, ator, p, t):
    return c.le("historico_tarefa", ator, projeto=p, tarefa=t)
