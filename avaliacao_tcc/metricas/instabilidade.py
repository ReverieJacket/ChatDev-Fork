"""H2a: proporção de dependências instáveis (metodologia, seção 6).

Definições:
- Instabilidade I = Fan-Out / (Fan-In + Fan-Out) (Martin, 2003). Arquivo sem dependências internas: I indefinido
  (não participa de nenhuma aresta, então não afeta a razão).
- A dependência A -> B é instável se I(B) > I(A) (Unstable Dependency, Arcelli Fontana et al., 2017).
- Resultado: dependências instáveis / total de dependências, no sistema inteiro e sem limiar.
- Adaptações declaradas: (1) por arquivo, e não por pacote; (2) razão do sistema, sem o limiar de 30% do Arcan.

Grafo de imports: cópia do import_resolver.py da etapa 2 do agente de retrieval, com duas correções:
- leitura em utf-8-sig (arquivos com BOM eram descartados como erro de sintaxe);
- import relativo que sobe além do pacote de topo é inválido (o original aceitava um nível a mais);
- arquivos com erro de sintaxe são listados na saída, e não descartados em silêncio.

Regras do resolvedor (Python Language Reference, cap. 5; PEP 420):
- todo diretório sob a raiz é pacote (regular ou de namespace); id = caminho relativo com "." (pkg/__init__.py -> pkg);
- `import a.b.c` -> aresta para a.b.c (só o nome importado, convenção do grimp);
- `from X import n` -> X.n se for módulo do projeto; senão X;
- imports dentro de funções, try/except e `if TYPE_CHECKING` contam; imports dinâmicos (importlib, strings) não;
- alvos fora do escopo (bibliotecas, settings, migrations, testes) não geram aresta; arestas repetidas contam uma vez.

Uso:  python instabilidade.py <raiz_do_projeto> [--excluir padroes.txt] [--saida resultado.json]
"""
import argparse
import ast
import json
from pathlib import Path

from escopo import carregar_padroes, ler, listar_arquivos


def module_id(rel):
    p = rel[:-3].replace("/", ".")
    return p[: -len(".__init__")] if p.endswith(".__init__") else ("" if p == "__init__" else p)


def resolver_imports(raiz, rels):
    ids = {module_id(r): r for r in rels}
    arestas, erros = set(), []
    for rel in rels:
        mid = module_id(rel)
        pkg = mid if rel.endswith("__init__.py") else (mid.rsplit(".", 1)[0] if "." in mid else "")
        try:
            arvore = ast.parse(ler(raiz, rel))
        except SyntaxError as e:
            erros.append({"arquivo": rel, "erro": str(e)})
            continue
        for n in ast.walk(arvore):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in ids:
                        arestas.add((mid, a.name))
            elif isinstance(n, ast.ImportFrom):
                if n.level:
                    partes = pkg.split(".") if pkg else []
                    sobe = n.level - 1
                    if sobe >= len(partes):          # além do pacote de topo: ImportError no Python
                        continue
                    partes = partes[: len(partes) - sobe]
                    base = ".".join(partes + ([n.module] if n.module else []))
                else:
                    base = n.module or ""
                for a in n.names:
                    cand = f"{base}.{a.name}" if base else a.name
                    if a.name != "*" and cand in ids:
                        arestas.add((mid, cand))
                    elif base in ids:
                        arestas.add((mid, base))
    return sorted((a, b) for a, b in arestas if a != b), erros


def calcular(raiz, padroes_extras=()):
    rels = listar_arquivos(raiz, padroes_extras)
    arestas, erros = resolver_imports(raiz, rels)
    mods = [module_id(r) for r in rels]
    fan_in = {m: 0 for m in mods}
    fan_out = {m: 0 for m in mods}
    for a, b in arestas:
        fan_out[a] += 1
        fan_in[b] += 1
    inst = {m: (fan_out[m] / (fan_in[m] + fan_out[m]) if fan_in[m] + fan_out[m] else None) for m in mods}
    lista = [{"de": a, "para": b, "I_de": round(inst[a], 4), "I_para": round(inst[b], 4),
              "instavel": inst[b] > inst[a]} for a, b in arestas]
    n_inst = sum(e["instavel"] for e in lista)
    return {
        "raiz": str(raiz),
        "padroes_excluidos": list(padroes_extras),
        "arquivos": len(rels),
        "dependencias": len(arestas),
        "dependencias_instaveis": n_inst,
        "proporcao_instaveis": round(n_inst / len(arestas), 4) if arestas else None,
        "erros_de_sintaxe": erros,
        "modulos": [{"modulo": m, "fan_in": fan_in[m], "fan_out": fan_out[m],
                     "I": None if inst[m] is None else round(inst[m], 4)} for m in mods],
        "arestas": lista,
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
    print(f"arquivos: {r['arquivos']}  dependências: {r['dependencias']}  "
          f"instáveis: {r['dependencias_instaveis']}  proporção: {r['proporcao_instaveis']}")
    for e in r["arestas"]:
        if e["instavel"]:
            print(f"  instável: {e['de']} (I={e['I_de']}) -> {e['para']} (I={e['I_para']})")
    for e in r["erros_de_sintaxe"]:
        print(f"  ERRO DE SINTAXE (arquivo fora do grafo): {e['arquivo']}: {e['erro']}")


if __name__ == "__main__":
    main()
