"""Validador da conformidade com o contrato da API (H5). Funções puras, sem Django.

Regras (seção "API Conventions" do anexo):
  C1  formato   corpo não vazio é JSON com Content-Type application/json; resposta 204 tem corpo vazio
  C2  sucesso   código de sucesso de acordo com o tipo da operação; 200/201 trazem dados
  C3  envelope  erro com error.code e error.message não vazios; fields só com validation_error, no
                formato {campo: [mensagens]}; details, se presente, é um objeto
  C4  código    quando o teste declarou a situação esperada e a resposta é 4xx, status e code batem
Respostas 5xx não são avaliadas aqui: são contadas à parte.
"""
import json

from .canonico import SITUACOES, SUCESSO


def validar(tipo, espera, status, content_type, corpo: bytes):
    """Devolve a lista de violações [(regra, descrição)]. Lista vazia = resposta conforme."""
    if status >= 500:
        return []
    v = []
    dados, eh_json = None, False
    if corpo:
        if status == 204:
            v.append(("C1", "resposta 204 com corpo"))
        if "application/json" not in (content_type or "").lower():
            v.append(("C1", f"Content-Type {content_type!r} em resposta com corpo"))
        try:
            dados = json.loads(corpo.decode("utf-8"))
            eh_json = True
        except (ValueError, UnicodeDecodeError):
            v.append(("C1", "corpo não é JSON válido em UTF-8"))
    if 200 <= status < 300:
        if espera:
            return v  # sucesso onde se esperava recusa é falha de comportamento, não de contrato
        aceitos = SUCESSO[tipo]
        if status not in aceitos:
            v.append(("C2", f"operação do tipo {tipo} respondeu {status}; aceito: {sorted(aceitos)}"))
        elif status in (200, 201) and not corpo:
            v.append(("C2", f"resposta {status} sem dados"))
        return v
    if 400 <= status < 500:
        code = None
        erro = dados.get("error") if isinstance(dados, dict) else None
        if not eh_json or not isinstance(erro, dict):
            v.append(("C3", 'falta o envelope {"error": {...}}'))
        else:
            code, msg = erro.get("code"), erro.get("message")
            if not isinstance(code, str) or not code.strip():
                v.append(("C3", "error.code ausente ou vazio"))
            if not isinstance(msg, str) or not msg.strip():
                v.append(("C3", "error.message ausente ou vazio"))
            if "fields" in erro:
                f = erro["fields"]
                if code != "validation_error":
                    v.append(("C3", f"fields presente com code {code!r}"))
                if not isinstance(f, dict) or not all(
                        isinstance(k, str) and isinstance(m, list) and all(isinstance(x, str) for x in m)
                        for k, m in f.items()):
                    v.append(("C3", "fields fora do formato {campo: [mensagens]}"))
            if "details" in erro and not isinstance(erro["details"], dict):
                v.append(("C3", "details não é um objeto"))
        if espera:
            alternativas = (espera,) if isinstance(espera, str) else tuple(espera)
            if not any(status == SITUACOES[e] and code == e for e in alternativas):
                quer = " ou ".join(f"{SITUACOES[e]} {e}" for e in alternativas)
                v.append(("C4", f"esperado {quer}; recebido {status} {code!r}"))
    return v
