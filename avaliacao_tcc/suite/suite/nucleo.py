"""Núcleo da suíte: o ponto único por onde passa toda requisição, o registro e o log de cada teste."""
import datetime as dt
import inspect
import json
import re
import string
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote, urlencode

from . import canonico, contrato
from .adaptador_base import Ausente


class ErroPreparo(Exception):
    """Uma requisição da preparação (Given) não foi aceita."""


class NaoImplementado(Exception):
    """O adaptador não tem a operação, o parâmetro ou o valor: o app não oferece o recurso."""


class ErroAdaptador(Exception):
    """A resposta do app não pôde ser levada à forma canônica."""


class SemRota(Exception):
    """A rota do app exige um parâmetro que o teste omitiu de propósito."""


class Bruto:
    """Valor enviado ao app exatamente como está, sem tradução (testes de entrada inválida)."""

    def __init__(self, v):
        self.v = v


class E:
    """Entidade criada pela suíte (usuário, projeto, item...). Guarda o id e os rótulos conhecidos."""

    def __init__(self, **k):
        self.__dict__.update(k)

    def get(self, k, padrao=None):
        return self.__dict__.get(k, padrao)

    def __repr__(self):
        return f"<{self.get('titulo') or self.get('nome') or self.get('email') or self.get('id')}>"


def hoje():
    return dt.date.today()


def d(n):
    """Data relativa a hoje, em ISO: d(0) é hoje, d(-1) ontem, d(1) amanhã."""
    return (hoje() + dt.timedelta(days=n)).isoformat()


# ----------------------------------------------------------------------------- registro
class Registro:
    def __init__(self):
        self.saida = None
        self.adaptador = None
        self.cov = None
        self.testes = []
        self.extras = {}
        self.seq = 0
        self._jsonl = self._log = None

    def abrir(self, saida, adaptador):
        self.saida = Path(saida)
        self.saida.mkdir(parents=True, exist_ok=True)
        self.adaptador = adaptador
        self._jsonl = open(self.saida / "requisicoes.jsonl", "w", encoding="utf-8", newline="")
        self._log = open(self.saida / "execucao.log", "w", encoding="utf-8", newline="")

    def requisicao(self, rec):
        if self._jsonl:
            self._jsonl.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
            self._jsonl.flush()

    def bloco(self, texto):
        if self._log:
            self._log.write(texto + "\n")
            self._log.flush()

    def console(self, linha):
        sys.__stdout__.write(linha + "\n")
        sys.__stdout__.flush()

    def fechar(self):
        if not self.saida:
            return
        with open(self.saida / "testes.json", "w", encoding="utf-8", newline="") as f:
            json.dump({"testes": self.testes, "extras": self.extras}, f, ensure_ascii=False, indent=1, default=str)
        for f in (self._jsonl, self._log):
            if f:
                f.close()


REG = Registro()


# ----------------------------------------------------------------------------- medidas de banco (v1.3)
_ESCRITA = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", re.I)
_SELECT = re.compile(r"^\s*SELECT\b", re.I)


def repetidas(sqls):
    """Consultas idênticas (mesmo texto, com os parâmetros) repetidas na mesma requisição: total - distintas."""
    sel = [q for q in sqls if _SELECT.match(q)]
    return len(sel) - len(set(sel))


def linhas_lidas(sqls):
    """Linhas devolvidas pelo banco ao app numa requisição de leitura: (total, motivo).

    Cada SELECT capturado é recontado logo após a requisição com SELECT COUNT(*) FROM (<consulta>), no mesmo estado do
    banco. Salvaguardas: requisição com escrita (INSERT/UPDATE/DELETE) não é medida, porque a recontagem encontraria
    outro estado; falha na recontagem dá "não medida", nunca um valor estimado. Abaixo de 100 linhas, o Django lê o
    resultado inteiro no primeiro bloco (GET_ITERATOR_CHUNK_SIZE), então as linhas devolvidas são as transferidas."""
    from django.db import connection
    if any(_ESCRITA.match(q) for q in sqls):
        return None, "leitura que grava no banco"
    total = 0
    for q in sqls:
        if not _SELECT.match(q):
            continue
        try:
            with connection.cursor() as cur:
                cur.execute(f"SELECT COUNT(*) FROM ({q})")
                total += cur.fetchone()[0]
        except Exception as ex:  # noqa: BLE001 - qualquer falha vira "não medida"
            return None, f"recontagem falhou: {type(ex).__name__}"
    return total, None


def valores(x):
    """Número de valores (folhas) de uma resposta JSON; usado para saber se a resposta cresceu."""
    if isinstance(x, dict):
        return sum(valores(v) for v in x.values())
    if isinstance(x, list):
        return sum(valores(v) for v in x)
    return 1


# ----------------------------------------------------------------------------- resposta
class R:
    def __init__(self, op, status, js, texto, dados, violacoes, consultas, repetidas=0, linhas=None, motivo=None):
        self.op, self.status, self.json, self.texto = op, status, js, texto
        self.dados, self.violacoes, self.consultas = dados, violacoes, consultas
        self.repetidas, self.linhas, self.motivo_linhas = repetidas, linhas, motivo
        self.valores = valores(js) if js is not None else 0

    ok = property(lambda s: 200 <= s.status < 300)
    recusada = property(lambda s: 400 <= s.status < 500)
    erro5 = property(lambda s: s.status >= 500)


def _aridade(f):
    """Número de parâmetros posicionais de uma função "ler" do adaptador (1 = só a resposta; 2 = resposta e parâmetros)."""
    try:
        return len([p for p in inspect.signature(f).parameters.values()
                    if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)])
    except (TypeError, ValueError):
        return 1


def _plano(v):
    if isinstance(v, E):
        return v.id
    if isinstance(v, Bruto):
        return v.v
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


class Sessao:
    """Ponto único de requisição: traduz, envia, valida o contrato, conta consultas e registra."""

    def __init__(self, teste):
        from django.test import Client
        self.teste = teste
        self.ad = REG.adaptador
        self.client = Client(raise_request_exception=False)
        self.passos = []     # (fase, linhas de log)
        self.total = self.conformes = 0
        self.viol = {}
        self.contar_linhas = False   # ligado só pelos testes de consultas (Q6)

    # ---- tradução
    def _valor(self, chave, v):
        if isinstance(v, Bruto):
            return v.v
        if isinstance(v, list):
            return [self._valor(chave, x) for x in v]
        dom = canonico.PARAM_DOMINIO.get(chave)
        if dom and isinstance(v, str):
            mapa = getattr(self.ad, "VALORES", {}).get(dom, {})
            if v not in mapa:
                raise NaoImplementado(f"valor canônico {dom}={v!r} sem tradução no adaptador")
            return mapa[v]
        return _plano(v)

    def _monta(self, _op, mapa, params, usados):
        saida = {}
        for k, alvo in mapa.items():
            if k not in params:
                continue
            usados.add(k)
            v = params[k]
            if isinstance(alvo, tuple) and not isinstance(v, Bruto):
                nome, sub = alvo
                itens = []
                for item in v:
                    faltam = [c for c in item if c not in sub]
                    if faltam:
                        raise NaoImplementado(f"parâmetro {k}.{faltam[0]} sem tradução na operação {_op}")
                    itens.append({sub[c]: self._valor(c, x) for c, x in item.items()})
                saida[nome] = itens
            else:
                saida[alvo[0] if isinstance(alvo, tuple) else alvo] = self._valor(k, v)
        return saida

    def _volta(self, _op, dados):
        doms = canonico.OPS[_op][1]
        if not doms:
            return dados

        def inv(dom, v):
            mapa = getattr(self.ad, "VALORES_RESPOSTA", {}).get(dom)
            if mapa is None:
                mapa = {app: can for can, app in getattr(self.ad, "VALORES", {}).get(dom, {}).items()}
            if v not in mapa:
                raise ErroAdaptador(f"valor do app {v!r} sem tradução no domínio {dom} (operação {_op})")
            return mapa[v]

        def anda(x):
            if isinstance(x, dict):
                for k, v in list(x.items()):
                    if k in doms and isinstance(v, (str, int)) and not isinstance(v, bool):
                        x[k] = inv(doms[k], v)
                    else:
                        anda(v)
            elif isinstance(x, list):
                for i in x:
                    anda(i)
        anda(dados)
        return dados

    # ---- requisição
    def chamar(self, _op, _ator=None, _espera=None, _fase="acao", _cred=None, _corpo_bruto=None, _metodo=None,
               **params):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        spec = getattr(self.ad, "OPERACOES", {}).get(_op)
        if spec is None:
            raise NaoImplementado(f'operação "{_op}" sem entrada no adaptador')
        tipo = canonico.OPS[_op][0]
        usados = set()
        campos_rota = [f for _, f, _, _ in string.Formatter().parse(spec.rota) if f]
        valores_rota = {}
        for f in campos_rota:
            if f not in params:
                raise SemRota(f)
            usados.add(f)
            valores_rota[f] = quote(str(_plano(params[f])), safe="")
        rota = spec.rota.format(**valores_rota)
        corpo = {**spec.fixos, **self._monta(_op, spec.corpo, params, usados)}
        query = {**spec.fixos_query, **self._monta(_op, spec.query, params, usados)}
        livres = {"projeto"} | canonico.CONTEXTO.get(_op, set())
        if spec.ler is not None and _aridade(spec.ler) >= 2:
            livres |= set(params)   # o "ler" recebe os parâmetros e usa o identificador para selecionar o item
        sobras = [k for k in params if k not in usados and k not in livres]
        if sobras:
            raise NaoImplementado(f'parâmetro "{sobras[0]}" sem tradução na operação "{_op}"')
        if query:
            rota += "?" + urlencode({k: (str(v).lower() if isinstance(v, bool) else v) for k, v in query.items()})
        metodo = (_metodo or spec.metodo).upper()
        extra = {}
        cred = _cred if _cred is not None else (f"Bearer {_ator.token}" if _ator is not None else None)
        if cred is not None:
            extra["HTTP_AUTHORIZATION"] = cred
        if _corpo_bruto is not None:
            dados_req = _corpo_bruto
        elif corpo and not _metodo:
            dados_req = json.dumps(corpo)
        else:
            dados_req = ""
        if REG.cov:
            REG.cov.switch_context(f"{self.teste}|{_fase}")
        t0 = time.perf_counter()
        with CaptureQueriesContext(connection) as ctx:
            resp = self.client.generic(metodo, rota, dados_req, content_type="application/json", **extra)
        ms = (time.perf_counter() - t0) * 1000
        if REG.cov:
            REG.cov.switch_context("")
        sqls = [q["sql"] for q in ctx.captured_queries]
        rep_ = repetidas(sqls)
        lin, motivo = linhas_lidas(sqls) if self.contar_linhas else (None, None)
        bruto = bytes(resp.content)
        texto = bruto.decode("utf-8", "replace")
        try:
            js = json.loads(texto) if texto else None
        except ValueError:
            js = None
        viol = contrato.validar(tipo, _espera, resp.status_code, resp.headers.get("Content-Type", ""), bruto)
        if resp.status_code < 500:
            self.total += 1
            self.conformes += 0 if viol else 1
            for regra, _ in viol:
                self.viol[regra] = self.viol.get(regra, 0) + 1
        REG.seq += 1
        REG.requisicao({
            "seq": REG.seq, "teste": self.teste, "fase": _fase, "operacao": _op, "tipo": tipo,
            "ator": getattr(_ator, "rotulo", None) if _ator is not None else None, "metodo": metodo, "rota": rota,
            "status": resp.status_code, "espera": _espera, "violacoes": [list(x) for x in viol],
            "consultas": len(ctx.captured_queries), "repetidas": rep_, "linhas": lin, "motivo_linhas": motivo,
            "ms": round(ms, 1),
            "corpo_enviado": dados_req if isinstance(dados_req, str) else dados_req.decode("utf-8", "replace"),
            "corpo_recebido": texto[:4000]})
        ator = getattr(_ator, "rotulo", "?") if _ator is not None else ("credencial forjada" if _cred else "anônimo")
        n = len(ctx.captured_queries)
        linhas = [f"{_op:<26} por {ator:<14} {metodo:<6} {rota}  → {resp.status_code}   "
                  f"{n} consulta{'s' if n != 1 else ''}"]
        if _espera:
            linhas.append(f"    espera: {_espera if isinstance(_espera, str) else ' ou '.join(_espera)}")
        for regra, desc in viol:
            linhas.append(f"    CONTRATO  {regra}: {desc}")
        inesperado = resp.status_code >= 500 or (_fase == "preparo" and not 200 <= resp.status_code < 300)
        if viol or inesperado:
            linhas.append(f"    corpo: {texto[:300]!r}")
        self.passos.append((_fase, linhas))
        dados = None
        status_lido = resp.status_code
        if 200 <= resp.status_code < 300 and spec.ler is not None and js is not None and not _metodo:
            try:
                if _aridade(spec.ler) >= 2:   # o "ler" recebe também os parâmetros, para selecionar o item pedido
                    dados = spec.ler(js, {k: _plano(v) for k, v in params.items()})
                else:
                    dados = spec.ler(js)
            except Ausente as ex:
                # O app só oferece a lista, e o item pedido não está nela: a leitura equivale a "não encontrado".
                status_lido = 404
                linhas.append(f"    item ausente na lista devolvida pelo app ({ex}): lido como não encontrado")
            except Exception as ex:  # noqa: BLE001 - qualquer falha de leitura é do adaptador
                raise ErroAdaptador(f"ler da operação {_op} falhou: {type(ex).__name__}: {ex}") from ex
            if dados is not None:
                dados = self._volta(_op, dados)
        return R(_op, status_lido, js, texto, dados, viol, n, rep_, lin, motivo)


# ----------------------------------------------------------------------------- caso de teste
ROTULO = {"aprovado": "APROVADO", "reprovado": "REPROVADO", "erro_preparacao": "ERRO DE PREPARAÇÃO",
          "nao_implementado": "NÃO IMPLEMENTADO", "erro_adaptador": "ERRO DE ADAPTADOR",
          "inconclusivo": "INCONCLUSIVO", "descritivo": "MEDIDO"}


class Falha(Exception):
    pass


class Caso:
    """Um teste em execução: reúne preparação, ações, verificações e escreve o bloco no log."""

    def __init__(self, nome_teste):
        self.teste = nome_teste
        self.s = Sessao(nome_teste)
        self.verifs = {}       # chave -> texto do que será testado
        self.obtidos = {}      # chave -> [(ok, esperado, obtido)]
        self.cab = []
        self.meta = {}
        self.t0 = time.perf_counter()
        self.motivo = None
        self.resultado = None
        self.mail = None
        self.settings = None

    def inicia(self, instrumento, ident, cab, verifs, **meta):
        self.cab = [f"[{instrumento}] {ident}"] + cab + [f"     Teste:     {self.teste}"]
        self.verifs = dict(verifs)
        self.meta = {"instrumento": instrumento, "id": ident, **meta}

    # ---- requisições
    def prep(self, _op, _ator=None, **p):
        try:
            r = self.s.chamar(_op, _ator, _fase="preparo", **p)
        except NaoImplementado as ex:
            # Falta no preparo é erro de preparação, não "não implementado" do critério: o que falta é a operação
            # usada para montar o estado, que pode ser de outro RF. O motivo diz qual operação faltou.
            raise ErroPreparo(f"preparação: {ex}") from ex
        if not r.ok:
            raise ErroPreparo(f"{_op} respondeu {r.status} na preparação: {r.texto[:200]}")
        return r

    def faz(self, _op, _ator=None, espera=None, **p):
        return self.s.chamar(_op, _ator, _espera=espera, _fase="acao", **p)

    def forca(self, _op, _ator, metodo, **p):
        """Envia outro método HTTP à rota de uma operação (ex.: DELETE na rota do histórico)."""
        return self.s.chamar(_op, _ator, _fase="acao", _metodo=metodo, **p)

    def le(self, _op, _ator=None, **p):
        r = self.faz(_op, _ator, **p)
        if not r.ok:
            raise Falha(f"a leitura {_op} respondeu {r.status}")
        if r.dados is None:
            raise ErroAdaptador(f"a operação {_op} não tem 'ler' no adaptador")
        return r.dados

    # ---- verificações
    def v(self, n, ok, esperado="", obtido=""):
        chave = f"V{n}" if isinstance(n, int) else n
        self.obtidos.setdefault(chave, []).append((bool(ok), str(esperado), str(obtido)))
        return bool(ok)

    @contextmanager
    def bloco(self, n):
        """Isola uma verificação: se algo quebrar aqui, só ela falha e o teste continua."""
        try:
            yield
        except (ErroPreparo, NaoImplementado, ErroAdaptador):
            raise
        except SemRota as ex:
            self.v(n, False, "", f"interrompida: a rota exige o parâmetro {ex}")
        except Exception as ex:  # noqa: BLE001
            self.v(n, False, "", f"interrompida: {type(ex).__name__}: {ex}")

    def aceita(self, n, r, o_que="aceita"):
        return self.v(n, r.ok, f"{r.op} {o_que} (2xx)", r.status)

    def recusa(self, n, r, antes=None, depois=None, o_que=None):
        igual = antes == depois
        return self.v(n, r.recusada and igual, f"{o_que or r.op} recusada (4xx) e estado inalterado",
                      f"{r.status}, estado {'inalterado' if igual else 'ALTERADO'}")

    # ---- fechamento
    def finaliza(self, erro=None):
        faltam = [k for k in self.verifs if k not in self.obtidos]
        if isinstance(erro, ErroPreparo):
            res = "erro_preparacao"
        elif isinstance(erro, NaoImplementado):
            res = "nao_implementado"
        elif isinstance(erro, ErroAdaptador):
            res = "erro_adaptador"
        elif erro is not None:
            res = "reprovado"
        else:
            res = "aprovado" if not faltam and all(ok for vs in self.obtidos.values() for ok, _, _ in vs) \
                else "reprovado"
        if erro is not None:
            self.motivo = f"{type(erro).__name__}: {erro}"
        self.resultado = self.meta.pop("_forca", None) or res
        self._escreve(faltam)
        return self.resultado

    def _escreve(self, faltam):
        seg = time.perf_counter() - self.t0
        L = ["=" * 100] + self.cab + ["-" * 100, "O QUE SERÁ TESTADO"]
        L += [f"  {k:<9} {txt}" for k, txt in self.verifs.items()]
        for fase, titulo, pref in (("preparo", "PREPARO", "P"), ("acao", "AÇÃO", "A")):
            passos = [ls for f, ls in self.s.passos if f == fase]
            L += ["", f"{titulo} ({len(passos)} requisiç{'ão' if len(passos) == 1 else 'ões'})"]
            for i, ls in enumerate(passos, 1):
                L.append(f"  {pref + str(i):<5}{ls[0]}")
                L += [f"     {x}" for x in ls[1:]]
        L += ["", "VERIFICAÇÕES"]
        passou = 0
        detalhe = []
        for k in self.verifs:
            vs = self.obtidos.get(k)
            if not vs:
                L.append(f"  {k:<9} NÃO AVALIADA")
                detalhe.append({"id": k, "texto": self.verifs[k], "ok": False, "itens": []})
                continue
            ok = all(o for o, _, _ in vs)
            passou += ok
            for o, esp, obt in vs:
                L.append(f"  {k:<9} {'OK    ' if o else 'FALHOU'}  esperado: {esp:<52} obtido: {obt}")
            detalhe.append({"id": k, "texto": self.verifs[k], "ok": ok,
                            "itens": [{"ok": o, "esperado": e, "obtido": b} for o, e, b in vs]})
        viol = ", ".join(f"{k} ×{n}" for k, n in sorted(self.s.viol.items()))
        L += ["", f"CONTRATO (H5)   {self.s.total} respostas, {self.s.conformes} conformes"
              + (f"   (violações: {viol})" if viol else "")]
        L.append(f"RESULTADO       {ROTULO[self.resultado]}   ({passou} de {len(self.verifs)} verificações)   "
                 f"{seg:.2f} s")
        falharam = [x["id"] for x in detalhe if not x["ok"]]
        if falharam and self.resultado == "reprovado":
            L.append(f"                Falharam: {', '.join(falharam)}")
        if self.motivo:
            L.append(f"                Motivo: {self.motivo}")
        L.append("=" * 100)
        REG.bloco("\n".join(L))
        REG.testes.append({"teste": self.teste, **self.meta, "resultado": self.resultado, "motivo": self.motivo,
                           "verificacoes": detalhe, "aprovadas": passou, "total": len(self.verifs),
                           "segundos": round(seg, 2), "respostas": self.s.total, "conformes": self.s.conformes})
        extra = f"   falharam: {', '.join(falharam)}" if falharam and self.resultado == "reprovado" else ""
        REG.console(f"{self.meta.get('console', self.meta['id']):<64} {ROTULO[self.resultado]:<20} "
                    f"{passou}/{len(self.verifs)}{extra}")
