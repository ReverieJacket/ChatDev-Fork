"""Interface do adaptador: como um app concreto declara a tradução das operações canônicas.

Um adaptador é um módulo Python com:
    OPERACOES              {nome canônico: op(...)}
    VALORES                {domínio: {valor canônico: valor do app}}
    VALORES_RESPOSTA       opcional: {domínio: {valor do app: valor canônico}} (padrão: o inverso de VALORES)
    TOKEN_DO_LINK          expressão regular com um grupo que extrai o token do link de ativação
    CONFIG_URL_PUBLICA     nome da configuração (settings) com a URL pública do link de ativação
    VALORES_VAZIOS         opcional: textos que o app usa para "nenhum" (coluna sem responsável, valor vazio)
"""
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional


@dataclass
class Op:
    metodo: str
    rota: str
    corpo: dict = field(default_factory=dict)        # parâmetro canônico -> campo do corpo
    query: dict = field(default_factory=dict)        # parâmetro canônico -> parâmetro da URL
    fixos: dict = field(default_factory=dict)        # campos constantes do corpo (documentar cada um)
    fixos_query: dict = field(default_factory=dict)  # parâmetros constantes da URL (documentar cada um)
    ler: Optional[Callable] = None                   # resposta JSON do app [, parâmetros] -> forma canônica


def op(metodo, rota, corpo=None, query=None, fixos=None, fixos_query=None, ler=None):
    return Op(metodo.upper(), rota, corpo or {}, query or {}, fixos or {}, fixos_query or {}, ler)


def pega(origem, **mapa):
    """Seleciona e renomeia: pega(d, titulo="title") -> {"titulo": d["title"]}. Campo ausente é omitido.
    Um caminho com pontos desce em objetos aninhados: pega(d, dono="owner.id")."""
    saida = {}
    if not isinstance(origem, dict):
        return saida
    for canonico, caminho in mapa.items():
        atual, achou = origem, True
        for parte in caminho.split("."):
            if isinstance(atual, dict) and parte in atual:
                atual = atual[parte]
            else:
                achou = False
                break
        if achou:
            saida[canonico] = atual
    return saida


def carregar(caminho):
    caminho = Path(caminho)
    spec = importlib.util.spec_from_file_location("adaptador_em_uso", caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for nome in ("OPERACOES", "VALORES"):
        if not hasattr(mod, nome):
            raise RuntimeError(f"O adaptador {caminho} não define {nome}.")
    return mod


class Ausente(Exception):
    """O item pedido não está na lista devolvida pelo app: a leitura equivale a "não encontrado" (404)."""


def item_da_lista(lista, valor, chave="id"):
    """Seleciona, na lista devolvida pelo app, o item cuja chave é igual ao valor pedido (para apps que só
    oferecem a lista). É seleção pelo identificador, não filtro por regra de negócio. Ausente -> Ausente."""
    for x in lista or []:
        if isinstance(x, dict) and str(x.get(chave)) == str(valor):
            return x
    raise Ausente(f"{chave}={valor}")
