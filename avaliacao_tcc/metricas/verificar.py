"""Confere os scripts de métricas contra os projetos sintéticos (gabarito calculado à mão).

Uso:  python verificar.py
Sai com código 0 se tudo confere e 1 se houver divergência.
"""
import json
import sys
from pathlib import Path

from escopo import carregar_padroes
from instabilidade import calcular

AQUI = Path(__file__).resolve().parent
SINT = AQUI / "sinteticos"


def verificar_instabilidade(pasta):
    gab = json.loads((pasta / "gabarito.json").read_text(encoding="utf-8"))
    excl = pasta / "excluir.txt"
    r = calcular(pasta, carregar_padroes(excl if excl.exists() else None))
    falhas = []
    if r["arquivos"] != gab["arquivos"]:
        falhas.append(f"arquivos: {r['arquivos']} (esperado {gab['arquivos']})")
    obtidas = {(e["de"], e["para"]) for e in r["arestas"]}
    esperadas = {tuple(e) for e in gab["arestas"]}
    for e in sorted(esperadas - obtidas):
        falhas.append(f"aresta faltando: {e[0]} -> {e[1]}")
    for e in sorted(obtidas - esperadas):
        falhas.append(f"aresta a mais: {e[0]} -> {e[1]}")
    obtido_i = {m["modulo"]: m["I"] for m in r["modulos"]}
    for m, i in gab["I"].items():
        if obtido_i.get(m, "ausente") != i:
            falhas.append(f"I({m}) = {obtido_i.get(m, 'ausente')} (esperado {i})")
    inst = {(e["de"], e["para"]) for e in r["arestas"] if e["instavel"]}
    if inst != {tuple(e) for e in gab["instaveis"]}:
        falhas.append(f"instáveis: {sorted(inst)} (esperado {gab['instaveis']})")
    if r["proporcao_instaveis"] != gab["proporcao"]:
        falhas.append(f"proporção: {r['proporcao_instaveis']} (esperado {gab['proporcao']})")
    if r["erros_de_sintaxe"]:
        falhas.append(f"erros de sintaxe: {r['erros_de_sintaxe']}")
    return falhas


def main():
    total = 0
    for pasta in sorted(p for p in SINT.iterdir() if (p / "gabarito.json").exists()):
        falhas = verificar_instabilidade(pasta)
        total += len(falhas)
        print(f"[{'OK' if not falhas else 'FALHOU'}] instabilidade: {pasta.name}")
        for f in falhas:
            print("   ", f)
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
