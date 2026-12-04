"""Ponto de entrada da suíte.

    python rodar.py <pasta do app> --adaptador <arquivo.py> --saida <pasta> [--cobertura] [--excluir PADRÃO ...]

A pasta do app é a que contém o manage.py. Rode com o Python do ambiente virtual do app.
"""
import argparse
import contextlib
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
OMITIR = ["*/migrations/*", "*/settings.py", "*/settings/*", "*/manage.py", "*/tests/*", "*/test_*.py",
          "*/tests.py", "*/conftest.py", "*/venv/*", "*/.venv/*", "*/env/*", "*/site-packages/*",
          "*/node_modules/*", "*/__pycache__/*"]


def descobrir_settings(app: Path) -> str:
    texto = (app / "manage.py").read_text(encoding="utf-8-sig")
    m = re.search(r"DJANGO_SETTINGS_MODULE['\"]\s*,\s*['\"]([\w.]+)['\"]", texto)
    if not m:
        raise SystemExit("Não encontrei DJANGO_SETTINGS_MODULE no manage.py do app.")
    return m.group(1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path, help="pasta do app (a que tem o manage.py)")
    ap.add_argument("--adaptador", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--cobertura", action="store_true", help="grava .coverage com contexto por requisição")
    ap.add_argument("--excluir", action="append", default=[], help="padrão extra de arquivo fora da cobertura")
    ap.add_argument("-k", dest="filtro", default=None, help="roda só os testes cujo nome casa com a expressão")
    a = ap.parse_args(argv)

    app = a.app.resolve()
    if not (app / "manage.py").exists():
        raise SystemExit(f"{app} não tem manage.py.")
    saida = a.saida.resolve()
    saida.mkdir(parents=True, exist_ok=True)
    os.environ["DJANGO_SETTINGS_MODULE"] = descobrir_settings(app)
    os.environ["SUITE_SAIDA"] = str(saida)
    os.environ["SUITE_ADAPTADOR"] = str(a.adaptador.resolve())
    for pasta in (str(RAIZ), str(app)):
        if pasta not in sys.path:
            sys.path.insert(0, pasta)

    cov = None
    if a.cobertura:
        import coverage
        dados = saida / ".coverage"
        if dados.exists():
            dados.unlink()
        cov = coverage.Coverage(data_file=str(dados), source=[str(app)], omit=OMITIR + a.excluir)
        cov.start()

    import pytest
    from suite import nucleo
    nucleo.REG.cov = cov
    args = [str(RAIZ / "suite"), "-c", str(RAIZ / "pytest.ini"), f"--rootdir={RAIZ}", "-p", "no:cacheprovider",
            "-q", "--tb=short", "-rN", "--capture=no"]
    if a.filtro:
        args += ["-k", a.filtro]
    print(f"App: {app}\nAdaptador: {a.adaptador}\nSaída: {saida}\n")
    with open(saida / "pytest.txt", "w", encoding="utf-8", newline="") as f, contextlib.redirect_stdout(f):
        codigo = pytest.main(args)
    if cov:
        cov.stop()
        cov.save()
    import relatorio
    print()
    print(relatorio.resumo_console(saida))
    return 0 if codigo in (0, 1) else int(codigo)


if __name__ == "__main__":
    sys.exit(main())
