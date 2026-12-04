"""Testes unitários do validador do contrato: respostas sintéticas conformes e uma violação de cada regra."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from suite.contrato import validar  # noqa: E402

J = "application/json"


def corpo(x):
    return json.dumps(x).encode("utf-8")


def erro(code="validation_error", message="Invalid.", **extra):
    return corpo({"error": {"code": code, "message": message, **extra}})


def regras(v):
    return sorted({r for r, _ in v})


def test_respostas_conformes():
    assert validar("criacao", None, 201, J, corpo({"id": 1})) == []
    assert validar("leitura", None, 200, J, corpo([])) == []
    assert validar("atualizacao", None, 200, J + "; charset=utf-8", corpo({"id": 1})) == []
    assert validar("exclusao", None, 204, "", b"") == []
    assert validar("acao", None, 204, "", b"") == []
    assert validar("acao", None, 200, J, corpo({"ok": True})) == []
    assert validar("acao_cria", None, 201, J, corpo({"id": 1})) == []
    assert validar("criacao", "validation_error", 400, J, erro(fields={"title": ["Required."]})) == []
    assert validar("criacao", "validation_error", 400, J, erro(fields={"non_field": ["Bad."]}, details={"items": []})) == []
    assert validar("leitura", "not_found", 404, J, erro("not_found", "Not found.")) == []
    assert validar("leitura", "not_authenticated", 401, J, erro("not_authenticated", "No.")) == []
    assert validar("exclusao", "permission_denied", 403, J, erro("permission_denied", "No.")) == []
    assert validar("exclusao", "conflict", 409, J, erro("conflict", "No.")) == []
    assert validar("leitura", None, 405, J, erro("method_not_allowed", "No.")) == []


def test_c1_formato():
    assert regras(validar("leitura", None, 200, "text/html", b"<html></html>")) == ["C1"]
    assert regras(validar("leitura", None, 200, J, b"{nao e json")) == ["C1"]
    assert regras(validar("exclusao", None, 204, J, corpo({"ok": True}))) == ["C1"]
    assert regras(validar("leitura", None, 200, "text/plain", corpo({"a": 1}))) == ["C1"]


def test_c2_sucesso():
    assert regras(validar("criacao", None, 200, J, corpo({"id": 1}))) == ["C2"]
    assert regras(validar("exclusao", None, 200, J, corpo({"ok": True}))) == ["C2"]
    assert regras(validar("leitura", None, 201, J, corpo({}))) == ["C2"]
    assert regras(validar("atualizacao", None, 204, "", b"")) == ["C2"]
    assert regras(validar("leitura", None, 200, "", b"")) == ["C2"]
    assert regras(validar("acao", None, 201, J, corpo({}))) == ["C2"]


def test_c3_envelope():
    assert regras(validar("leitura", None, 404, J, corpo({"detail": "Not found."}))) == ["C3"]
    assert regras(validar("leitura", None, 404, "text/html", b"<h1>Not Found</h1>")) == ["C1", "C3"]
    assert regras(validar("leitura", None, 404, J, corpo({"error": {"message": "x"}}))) == ["C3"]
    assert regras(validar("leitura", None, 404, J, corpo({"error": {"code": "not_found", "message": ""}}))) == ["C3"]
    assert regras(validar("leitura", None, 404, J, erro("not_found", "x", fields={"a": ["b"]}))) == ["C3"]
    assert regras(validar("criacao", None, 400, J, erro(fields={"title": "Required."}))) == ["C3"]
    assert regras(validar("criacao", None, 400, J, erro(fields=["Required."]))) == ["C3"]
    assert regras(validar("criacao", None, 400, J, erro(details=["x"]))) == ["C3"]
    assert regras(validar("leitura", None, 403, "", b"")) == ["C3"]


def test_c4_codigo():
    assert regras(validar("criacao", "validation_error", 409, J, erro("conflict", "x"))) == ["C4"]
    assert regras(validar("criacao", "validation_error", 400, J, erro("bad_request", "x"))) == ["C4"]
    assert regras(validar("leitura", "not_found", 403, J, erro("permission_denied", "x"))) == ["C4"]
    assert regras(validar("leitura", "not_authenticated", 403, J, erro("not_authenticated", "x"))) == ["C4"]
    assert validar("leitura", ("permission_denied", "validation_error"), 400, J, erro()) == []
    assert regras(validar("leitura", ("permission_denied", "validation_error"), 404, J, erro("not_found", "x"))) == ["C4"]


def test_sucesso_onde_se_esperava_recusa_nao_e_violacao_de_contrato():
    assert validar("criacao", "permission_denied", 201, J, corpo({"id": 1})) == []
    assert validar("criacao", "permission_denied", 200, J, corpo({"id": 1})) == []


def test_5xx_fica_fora_da_conformidade():
    assert validar("leitura", "not_found", 500, "text/html", b"<h1>Server Error</h1>") == []
