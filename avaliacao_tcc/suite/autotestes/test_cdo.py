"""Regras de atribuição de linhas a funções do CDO (cabeçalho de cdo.py), em trechos de código com resposta conhecida."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdo import dono_da_linha, funcoes  # noqa: E402

FONTE = '''\
import os                                   # 1  módulo
X = 1                                       # 2  módulo


def deco(f):                                # 5  def: não conta
    return f                                # 6  deco


@deco                                       # 9  decorador: não conta
def simples(a):                             # 10 def: não conta
    """Docstring."""                        # 11
    y = [i for i in a if i]                 # 12 simples (comprehension)
    g = lambda z: z + 1                     # 13 simples (lambda)

    def interna(b):                         # 15 def aninhado: conta para simples
        return b * 2                        # 16 simples.<locals>.interna

    class Local:                            # 18 classe dentro de função: simples
        v = 1                               # 19 simples
    return interna(g(y))                    # 20 simples


class C:                                    # 23 corpo de classe: não conta
    atributo = 2                            # 24 não conta

    def metodo(self):                       # 26 def: não conta
        return self.atributo                # 27 C.metodo

    async def assincrono(self):             # 29 def: não conta
        return 1                            # 30 C.assincrono


def uma_linha(): return 3                   # 33 ambígua (regra 5)
'''

ESPERADO = {1: None, 2: None, 5: None, 6: "deco", 9: None, 10: None, 12: "simples", 13: "simples", 15: "simples",
            16: "simples.<locals>.interna", 18: "simples", 19: "simples", 20: "simples", 23: None, 24: None,
            26: None, 27: "C.metodo", 29: None, 30: "C.assincrono", 33: "uma_linha"}


def test_cada_linha_vai_para_a_funcao_certa():
    fs = funcoes(FONTE)
    for linha, nome in ESPERADO.items():
        dono = dono_da_linha(fs, linha)
        assert (dono["nome"] if dono else None) == nome, f"linha {linha}"


def test_funcoes_listadas_e_uma_linha_marcada():
    fs = {f["nome"]: f for f in funcoes(FONTE)}
    assert set(fs) == {"deco", "simples", "simples.<locals>.interna", "C.metodo", "C.assincrono", "uma_linha"}
    assert [n for n, f in fs.items() if f["uma_linha"]] == ["uma_linha"]
    assert fs["simples"]["def"] == 10 and fs["simples"]["inicio"] == 11


def test_arquivo_com_bom():
    from cdo import ler_fonte
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "bom.py"
        p.write_bytes("﻿def f():\r\n    return 1\r\n".encode("utf-8"))
        assert [f["nome"] for f in funcoes(ler_fonte(p))] == ["f"]
