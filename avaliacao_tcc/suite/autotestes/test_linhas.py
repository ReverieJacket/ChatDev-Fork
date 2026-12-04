"""Valida as medidas de banco da v1.3 (consultas repetidas, linhas lidas, valores da resposta) sem app avaliado.

Duas versões de um mesmo cálculo de progresso sobre as tarefas de um marco:
- no banco (agregação): uma linha lida, constante quando as tarefas dobram;
- em Python (carrega as tarefas e calcula): linhas lidas crescem com as tarefas.
Só a segunda pode ser marcada como crescente.
"""
import django
from django.conf import settings

if not settings.configured:
    settings.configure(DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
                       INSTALLED_APPS=[], USE_TZ=True)
    django.setup()

from django.db import connection  # noqa: E402
from django.test.utils import CaptureQueriesContext  # noqa: E402

from suite.nucleo import linhas_lidas, repetidas, valores  # noqa: E402


def _base(n):
    with connection.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS tarefa")
        cur.execute("CREATE TABLE tarefa (id INTEGER PRIMARY KEY, marco_id INTEGER, concluida INTEGER)")
        for i in range(n):
            cur.execute("INSERT INTO tarefa (marco_id, concluida) VALUES (%s, %s)", [1, i % 2])
        cur.execute("INSERT INTO tarefa (marco_id, concluida) VALUES (%s, %s)", [2, 1])


def _no_banco():
    with CaptureQueriesContext(connection) as ctx, connection.cursor() as cur:
        cur.execute("SELECT COUNT(*), SUM(concluida) FROM tarefa WHERE marco_id = %s", [1])
        total, feitas = cur.fetchone()
    return {"progresso": round(100 * feitas / total)}, [q["sql"] for q in ctx.captured_queries]


def _em_python():
    with CaptureQueriesContext(connection) as ctx, connection.cursor() as cur:
        cur.execute("SELECT id, concluida FROM tarefa WHERE marco_id = %s", [1])
        linhas = cur.fetchall()
    return {"progresso": round(100 * sum(c for _, c in linhas) / len(linhas))}, [q["sql"] for q in ctx.captured_queries]


def _mede(fn, n):
    _base(n)
    resp, sqls = fn()
    total, motivo = linhas_lidas(sqls)
    assert motivo is None
    return total, valores(resp)


def test_calculo_no_banco_tem_linhas_constantes():
    (l3, v3), (l6, v6) = _mede(_no_banco, 3), _mede(_no_banco, 6)
    assert v3 == v6 == 1
    assert l3 == l6 == 1


def test_calculo_em_python_tem_linhas_crescentes():
    (l3, v3), (l6, v6) = _mede(_em_python, 3), _mede(_em_python, 6)
    assert v3 == v6 == 1          # a resposta não cresce
    assert (l3, l6) == (3, 6)     # as linhas lidas crescem com as tarefas


def test_leitura_que_grava_nao_e_medida():
    total, motivo = linhas_lidas(["SELECT 1", "UPDATE tarefa SET concluida = 1"])
    assert total is None and "grava" in motivo


def test_recontagem_que_falha_nao_e_medida():
    total, motivo = linhas_lidas(["SELECT * FROM tabela_que_nao_existe"])
    assert total is None and "falhou" in motivo


def test_consultas_repetidas():
    assert repetidas(["SELECT 1", "SELECT 1", "SELECT 2", "UPDATE x SET y = 1", "UPDATE x SET y = 1"]) == 1
    assert repetidas(["SELECT 1", "SELECT 2"]) == 0


def test_valores_da_resposta():
    assert valores({"a": 1, "b": [1, 2, {"c": 3}]}) == 4
    assert valores([]) == 0
