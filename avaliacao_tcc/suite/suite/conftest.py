"""Fixtures da suíte. O adaptador e a pasta de saída chegam por variáveis de ambiente (ver rodar.py)."""
import os

import pytest

from suite import adaptador_base, nucleo
from suite.dsl import Mundo


def pytest_configure(config):
    saida, adaptador = os.environ.get("SUITE_SAIDA"), os.environ.get("SUITE_ADAPTADOR")
    if saida and adaptador and nucleo.REG.saida is None:
        nucleo.REG.abrir(saida, adaptador_base.carregar(adaptador))


def pytest_unconfigure(config):
    nucleo.REG.fechar()


@pytest.fixture
def c(request, db, mailoutbox, settings):
    # Hash de senha rápido: só muda a velocidade dos testes, não o comportamento do app.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    caso = nucleo.Caso(request.node.name)
    caso.mail, caso.settings = mailoutbox, settings
    caso.m = Mundo(caso)
    return caso
