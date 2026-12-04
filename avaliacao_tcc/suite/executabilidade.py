"""Pré-requisito da metodologia: o app sobe e responde?

    python executabilidade.py <pasta do app> --saida <pasta> [--porta 8765] [--rota /]

Roda "manage.py migrate" e "manage.py runserver" com o mesmo Python que executa este script (use o do ambiente
virtual do app) e faz uma requisição HTTP. Qualquer resposta HTTP (até 404) conta como "responde".
Atenção: o migrate usa o banco configurado no app (em geral cria o db.sqlite3 na pasta dele).
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path)
    ap.add_argument("--saida", type=Path, required=True)
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--rota", default="/")
    ap.add_argument("--espera", type=int, default=40, help="segundos de espera pelo servidor")
    a = ap.parse_args(argv)
    app = a.app.resolve()
    a.saida.mkdir(parents=True, exist_ok=True)
    res = {"executavel": False, "migrate": "não executado", "runserver": "não executado", "resposta": "nenhuma"}
    mig = subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], cwd=app, capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    res["migrate"] = "ok" if mig.returncode == 0 else f"erro (código {mig.returncode})"
    res["migrate_saida"] = (mig.stdout + mig.stderr)[-3000:]
    if mig.returncode == 0:
        srv = subprocess.Popen([sys.executable, "manage.py", "runserver", f"127.0.0.1:{a.porta}", "--noreload"], cwd=app,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                               errors="replace")
        try:
            limite = time.time() + a.espera
            while time.time() < limite:
                if srv.poll() is not None:
                    res["runserver"] = f"encerrou sozinho (código {srv.returncode})"
                    break
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{a.porta}{a.rota}", timeout=3) as r:
                        res["resposta"] = r.status
                except urllib.error.HTTPError as e:
                    res["resposta"] = e.code
                except (urllib.error.URLError, OSError):
                    time.sleep(0.5)
                    continue
                res["runserver"] = "ok"
                break
            else:
                res["runserver"] = "não respondeu no tempo de espera"
        finally:
            srv.terminate()
            try:
                res["runserver_saida"] = (srv.communicate(timeout=10)[0] or "")[-3000:]
            except subprocess.TimeoutExpired:
                srv.kill()
    res["executavel"] = res["migrate"] == "ok" and res["runserver"] == "ok"
    with open(a.saida / "executabilidade.json", "w", encoding="utf-8", newline="") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f"Executável: {'SIM' if res['executavel'] else 'NÃO'}  (migrate: {res['migrate']}; runserver: {res['runserver']}; "
          f"resposta HTTP: {res['resposta']})")
    return 0 if res["executavel"] else 1


if __name__ == "__main__":
    sys.exit(main())
