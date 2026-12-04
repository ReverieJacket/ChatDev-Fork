"""Checagem estática: catálogo, testes, vocabulário canônico e adaptadores estão coerentes entre si."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from suite import canonico  # noqa: E402
from suite.adaptador_base import carregar  # noqa: E402
from suite.catalogo import CRITERIOS  # noqa: E402

FONTES = sorted((RAIZ / "suite").glob("test_h1_*.py"))
TODOS = sorted((RAIZ / "suite").glob("test_*.py")) + [RAIZ / "suite" / "dsl.py"]


def _testes_h1():
    achados = []
    for arq in FONTES:
        texto = arq.read_text(encoding="utf-8")
        achados += re.findall(r'@criterio\("(\d\d\.\d+)"[^@]*?\)\s*def (test_\w+)\(', texto, flags=re.S)
    return achados


def test_catalogo_tem_80_criterios_e_48_cenarios():
    assert len(CRITERIOS) == 80
    assert sum(c["fonte"].startswith("C") for c in CRITERIOS.values()) == 48


def test_cada_criterio_tem_exatamente_um_teste_com_o_nome_certo():
    achados = _testes_h1()
    ids = [cid for cid, _ in achados]
    assert sorted(ids) == sorted(CRITERIOS), "há critério sem teste ou com mais de um"
    for cid, nome in achados:
        rf, n = cid.split(".")
        assert re.match(rf"test_RF{rf}_{int(n):02d}_\w+$", nome), f"{nome} não segue test_RF{rf}_{int(n):02d}_<descrição>"


def test_cada_cenario_do_anexo_tem_exatamente_um_criterio():
    cenarios = {"01": 1, "02": 2, "04": 4, "05": 1, "06": 1, "07": 2, "08": 2, "09": 8, "10": 4, "11": 2, "12": 2, "13": 1,
                "14": 2, "16": 4, "17": 1, "18": 3, "19": 2, "20": 5, "21": 1}
    assert sum(cenarios.values()) == 48
    for rf, total in cenarios.items():
        nums = sorted(int(c["fonte"].split()[1]) for c in CRITERIOS.values() if c["rf"] == f"RF{rf}" and c["fonte"].startswith("C"))
        assert nums == list(range(1, total + 1)), f"RF{rf}: cenários cobertos {nums}"


def test_toda_operacao_usada_nos_testes_e_canonica():
    usadas = set()
    for arq in TODOS:
        texto = arq.read_text(encoding="utf-8")
        usadas |= set(re.findall(r'\b(?:faz|prep|le|forca|chamar|_f)\(\s*"([a-z_]+)"', texto))
    desconhecidas = usadas - set(canonico.OPS)
    assert not desconhecidas, f"operações fora do vocabulário: {desconhecidas}"


def test_adaptador_de_referencia_cobre_o_vocabulario():
    ad = carregar(RAIZ / "adaptadores" / "adaptador_referencia.py")
    faltam = set(canonico.OPS) - set(ad.OPERACOES) - {"historico_entrada"}
    assert not faltam, f"operações sem entrada no adaptador de referência: {faltam}"
    assert not set(ad.OPERACOES) - set(canonico.OPS)
    for dom, valores in canonico.DOMINIOS.items():
        assert set(ad.VALORES[dom]) == set(valores), f"domínio {dom} incompleto"


def test_modelo_do_adaptador_lista_todas_as_operacoes_e_valores():
    texto = (RAIZ / "adaptadores" / "modelo_adaptador.py").read_text(encoding="utf-8")
    for nome in canonico.OPS:
        base = re.sub(r"_(meta|marco|tarefa)$", "_{tipo}", nome) if "comentar" in nome or "comentario" in nome else nome
        assert f'"{nome}"' in texto or base in texto, f"operação {nome} ausente do modelo"
    for dom, valores in canonico.DOMINIOS.items():
        for v in valores:
            assert f'"{v}"' in texto, f"valor {dom}={v} ausente do modelo"
