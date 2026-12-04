"""H2b: complexidade cognitiva por função (metodologia, seção 6).

Definição: Campbell, G. A. (2018). Cognitive Complexity: a new way of measuring understandability. SonarSource.
Ferramenta: complexipy, compilado do commit 503a99fc0c7e63a72de0b9238fd9d454a7758c0f do repositório
rohaquinlop/complexipy (09/11/2026). Nesse commit, a bateria de conformidade com o artigo (TestPaperConformance,
116 casos) e o restante dos testes (156 no total) passam. A versão 8.3.0 publicada no PyPI falha em 83 dos 116.
Instalação: ver LEIAME.md.

Escopo: o mesmo das demais métricas (escopo.py). Unidade: função ou método. Resultado: média, mediana e máximo.

Uso:  python complexidade.py <raiz_do_projeto> [--excluir padroes.txt] [--saida resultado.json]
"""
import argparse
import json
import statistics
from pathlib import Path

import complexipy

from escopo import carregar_padroes, ler, listar_arquivos

COMMIT_ESPERADO = "503a99fc0c7e63a72de0b9238fd9d454a7758c0f"


def calcular(raiz, padroes_extras=()):
    funcoes, erros = [], []
    for rel in listar_arquivos(raiz, padroes_extras):
        try:
            r = complexipy.code_complexity(ler(raiz, rel))
        except Exception as e:  # erro de sintaxe ou de análise: registrado, não descartado em silêncio
            erros.append({"arquivo": rel, "erro": f"{type(e).__name__}: {e}"})
            continue
        for f in r.functions:
            funcoes.append({"arquivo": rel, "funcao": f.name, "linha": f.line_start, "complexidade": f.complexity})
    c = [f["complexidade"] for f in funcoes]
    return {
        "raiz": str(raiz),
        "ferramenta": f"complexipy @ {COMMIT_ESPERADO}",
        "padroes_excluidos": list(padroes_extras),
        "funcoes": len(c),
        "media": round(statistics.mean(c), 2) if c else None,
        "mediana": statistics.median(c) if c else None,
        "maximo": max(c) if c else None,
        "erros": erros,
        "por_funcao": sorted(funcoes, key=lambda f: (-f["complexidade"], f["arquivo"], f["linha"])),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("raiz")
    ap.add_argument("--excluir", help="arquivo com padrões extras (um por linha)")
    ap.add_argument("--saida", help="grava o resultado completo em JSON")
    args = ap.parse_args()
    r = calcular(args.raiz, carregar_padroes(args.excluir))
    if args.saida:
        Path(args.saida).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="")
    print(f"funções: {r['funcoes']}  média: {r['media']}  mediana: {r['mediana']}  máximo: {r['maximo']}")
    for f in r["por_funcao"][:5]:
        print(f"  {f['complexidade']:>3}  {f['arquivo']}:{f['linha']}  {f['funcao']}")
    for e in r["erros"]:
        print(f"  ERRO (arquivo fora da medida): {e['arquivo']}: {e['erro']}")


if __name__ == "__main__":
    main()
