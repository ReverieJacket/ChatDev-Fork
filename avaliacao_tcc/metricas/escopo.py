"""Escopo comum das métricas de código (metodologia, seção 6).

Entram os arquivos .py do projeto. Ficam de fora:
- migrations, settings, manage.py e testes;
- pastas de ambiente e cache;
- padrões extras passados pelo usuário (ex.: scripts auxiliares deixados pelos agentes).

Compatível com Windows: caminhos com pathlib, ids sempre com "/" e leitura em utf-8-sig
(o ChatDev no Windows grava BOM em arquivos editados; sem utf-8-sig o ast recusa o arquivo).
"""
from fnmatch import fnmatch
from pathlib import Path

PASTAS_EXCLUIDAS = {"migrations", "tests", "test", "__pycache__", ".venv", "venv", "env",
                    "node_modules", "site-packages", "build", "dist"}
ARQUIVOS_EXCLUIDOS = {"manage.py", "settings.py", "conftest.py", "tests.py"}


def _excluido(rel: str, padroes_extras) -> bool:
    partes = rel.split("/")
    nome = partes[-1]
    if any(p in PASTAS_EXCLUIDAS or p.startswith(".") for p in partes[:-1]):
        return True
    if "settings" in partes[:-1]:                      # pacote settings/ (base.py, dev.py...)
        return True
    if nome in ARQUIVOS_EXCLUIDOS or nome.startswith("test_") or nome.endswith("_test.py"):
        return True
    return any(fnmatch(rel, p) for p in padroes_extras)


def listar_arquivos(raiz, padroes_extras=()):
    """Devolve os caminhos relativos (com "/") dos .py no escopo, em ordem."""
    raiz = Path(raiz)
    out = []
    for p in raiz.rglob("*.py"):
        rel = p.relative_to(raiz).as_posix()
        if not _excluido(rel, padroes_extras):
            out.append(rel)
    return sorted(out)


def ler(raiz, rel):
    return (Path(raiz) / rel).read_text(encoding="utf-8-sig", errors="replace")


def carregar_padroes(arquivo):
    """Lê um arquivo de padrões (um por linha, '#' comenta). Ex.: check_*.py"""
    if not arquivo:
        return []
    linhas = Path(arquivo).read_text(encoding="utf-8-sig").splitlines()
    return [l.strip() for l in linhas if l.strip() and not l.strip().startswith("#")]
