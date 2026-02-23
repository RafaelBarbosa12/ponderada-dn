"""
conftest.py - Fixtures compartilhadas para testes pytest
=========================================================
Define fixtures reutilizáveis para o cliente da API, caminhos de
arquivos de teste e configurações comuns.

As configurações são carregadas automaticamente do .env pelo
módulo utils.api_client (via python-dotenv).

Autor: Grupo 01 - Inteli
"""

import os
import sys
import pytest

# ---------------------------------------------------------------------------
# Caminhos (project root = 4 níveis acima de tests/conftest.py)
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

# Adiciona o diretório src/ ao path para imports
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from utils.api_client import AsisApiClient, DEFAULT_HEADERS

SPED_SAMPLE = os.path.join(DATA_DIR, "SPED-EFD.txt")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def api_client():
    """Cliente da API ASIS TaxTech configurado via .env."""
    return AsisApiClient()


@pytest.fixture(scope="session")
def sped_filepath():
    """Caminho do arquivo SPED de amostra para testes."""
    assert os.path.exists(SPED_SAMPLE), (
        f"Arquivo de amostra não encontrado: {SPED_SAMPLE}"
    )
    return SPED_SAMPLE


@pytest.fixture(scope="session")
def sped_files():
    """
    Lista de arquivos SPED disponíveis na pasta data/.
    Usado para testes data-driven (parametrize).
    """
    files = []
    for f in os.listdir(DATA_DIR):
        if f.endswith(".txt"):
            files.append(os.path.join(DATA_DIR, f))
    return files


@pytest.fixture(scope="session")
def api_headers():
    """Headers de autenticação carregados do .env."""
    return DEFAULT_HEADERS.copy()
