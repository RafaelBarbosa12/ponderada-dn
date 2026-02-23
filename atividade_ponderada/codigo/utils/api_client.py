"""
api_client.py - Cliente HTTP para a API REST da ASIS TaxTech
=============================================================
Encapsula chamadas aos endpoints de upload, consulta de processo
e obtenção de resultados (sintético/analítico).

As configurações (URLs e chaves) são carregadas do arquivo .env
na raiz do projeto via python-dotenv.

Variáveis esperadas no .env:
    UPLOAD_BASE_URL    - URL base do serviço de upload
    CORE_BASE_URL      - URL base do serviço core
    RESULTADO_BASE_URL - URL base do serviço de resultados
    ACCOUNT_KEY        - Chave account-key para autenticação
    APP_KEY            - Chave app-key para autenticação

Versão da API: v1 (staging)
Autor: Grupo 01 - Inteli
"""

import os
import time
import logging
from typing import Optional
from pathlib import Path

import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Carrega variáveis do .env (raiz do projeto)
# ---------------------------------------------------------------------------
_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(_ENV_PATH)

# ---------------------------------------------------------------------------
# Configuração de logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("api_client")

# ---------------------------------------------------------------------------
# Constantes / Configuração (carregadas do .env)
# ---------------------------------------------------------------------------
API_VERSION = "v1"

# URLs dos micro-serviços ASIS TaxTech (staging)
BASE_URL_UPLOAD = os.getenv("UPLOAD_BASE_URL") or "https://upload.stg.asistaxtech.com.br/api/v1"
BASE_URL_CORE = os.getenv("CORE_BASE_URL") or "https://core.stg.asistaxtech.com.br/api/v1"
BASE_URL_RESULTADO = os.getenv("RESULTADO_BASE_URL") or "https://resultado.stg.asistaxtech.com.br/api/v1"


# Chaves de autenticação (staging)
DEFAULT_HEADERS = {
    "app-key": os.getenv("APP_KEY", ""),
    "account-key": os.getenv("ACCOUNT_KEY", ""),
}

# Validação: garante que as variáveis essenciais foram carregadas
if not BASE_URL_UPLOAD or not BASE_URL_RESULTADO:
    logger.warning(
        "URLs da API não configuradas. Verifique o arquivo .env em: %s",
        _ENV_PATH,
    )
if not DEFAULT_HEADERS["app-key"] or not DEFAULT_HEADERS["account-key"]:
    logger.warning(
        "Chaves de autenticação não configuradas. Verifique APP_KEY e "
        "ACCOUNT_KEY no arquivo .env em: %s",
        _ENV_PATH,
    )

# Timeout padrão para requisições HTTP (segundos)
REQUEST_TIMEOUT = 30

# Polling de status do processo
POLL_INTERVAL = 2       # segundos entre cada verificação
POLL_MAX_RETRIES = 60   # máximo de tentativas (2 min)


class AsisApiClient:
    """Cliente de alto nível para a API ASIS TaxTech."""

    def __init__(self, headers: Optional[dict] = None):
        self.headers = headers or DEFAULT_HEADERS.copy()
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        logger.info(
            "AsisApiClient inicializado | API %s | Upload: %s | Resultado: %s",
            API_VERSION,
            BASE_URL_UPLOAD,
            BASE_URL_RESULTADO,
        )

    # ------------------------------------------------------------------
    # Upload de arquivo SPED
    # ------------------------------------------------------------------
    def upload_file(self, filepath: str) -> dict:
        """
        Envia um arquivo SPED para processamento assíncrono.

        Retorna o JSON de resposta contendo o ID do processo.
        Levanta exceção em caso de falha HTTP.
        """
        url = f"{BASE_URL_UPLOAD}/upload"
        logger.info("POST %s | arquivo: %s", url, filepath)

        with open(filepath, "rb") as f:
            files = {"file": (os.path.basename(filepath), f)}
            start = time.time()
            response = self.session.post(
                url, files=files, timeout=REQUEST_TIMEOUT
            )
            elapsed_ms = (time.time() - start) * 1000

        logger.info(
            "Upload concluído | status=%s | tempo=%.0f ms",
            response.status_code,
            elapsed_ms,
        )
        response.raise_for_status()
        return response.json()

    # ------------------------------------------------------------------
    # Consulta de status do processo
    # ------------------------------------------------------------------
    def get_process_status(self, process_id: str) -> dict:
        """
        Consulta o status de processamento de um SPED.

        Status 201 indica processamento concluído.
        """
        url = f"{BASE_URL_RESULTADO}/processo/{process_id}"
        logger.info("GET %s", url)

        start = time.time()
        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
        elapsed_ms = (time.time() - start) * 1000

        logger.info(
            "Processo %s | status_http=%s | tempo=%.0f ms",
            process_id,
            response.status_code,
            elapsed_ms,
        )
        try:
            body = response.json() if response.content else {}
        except (ValueError, requests.exceptions.JSONDecodeError):
            body = {"raw": response.text}

        return {
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "body": body,
        }

    # ------------------------------------------------------------------
    # Polling: aguarda conclusão do processamento
    # ------------------------------------------------------------------
    def wait_for_completion(self, process_id: str) -> dict:
        """
        Faz polling até que o processo retorne status 201 (concluído)
        ou atinja o limite de tentativas.
        """
        for attempt in range(1, POLL_MAX_RETRIES + 1):
            result = self.get_process_status(process_id)
            if result["status_code"] == 201:
                logger.info(
                    "Processo %s concluído na tentativa %d", process_id, attempt
                )
                return result
            logger.info(
                "Processo %s ainda em andamento (tentativa %d/%d)",
                process_id,
                attempt,
                POLL_MAX_RETRIES,
            )
            time.sleep(POLL_INTERVAL)

        raise TimeoutError(
            f"Processo {process_id} não concluiu após "
            f"{POLL_MAX_RETRIES * POLL_INTERVAL}s"
        )

    # ------------------------------------------------------------------
    # Resultado sintético
    # ------------------------------------------------------------------
    def get_synthetic_result(self, process_id: str) -> dict:
        """Obtém o resultado sintético (resumo) de auditorias."""
        url = f"{BASE_URL_RESULTADO}/resultado/processo/{process_id}"
        logger.info("GET %s", url)

        start = time.time()
        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
        elapsed_ms = (time.time() - start) * 1000

        logger.info(
            "Resultado sintético | status=%s | tempo=%.0f ms",
            response.status_code,
            elapsed_ms,
        )
        response.raise_for_status()
        return {
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "body": response.json() if response.content else {},
        }

    # ------------------------------------------------------------------
    # Resultado analítico
    # ------------------------------------------------------------------
    def get_analytical_result(self, process_id: str, page: int = 1) -> dict:
        """Obtém o resultado analítico (detalhado) de auditorias."""
        url = (
            f"{BASE_URL_RESULTADO}/resultado/processo/{process_id}"
            f"/analitico?page={page}"
        )
        logger.info("GET %s", url)

        start = time.time()
        response = self.session.get(url, timeout=REQUEST_TIMEOUT)
        elapsed_ms = (time.time() - start) * 1000

        logger.info(
            "Resultado analítico | status=%s | tempo=%.0f ms",
            response.status_code,
            elapsed_ms,
        )
        response.raise_for_status()
        return {
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "body": response.json() if response.content else {},
        }

    # ------------------------------------------------------------------
    # Health-check simples
    # ------------------------------------------------------------------
    def health_check(self) -> dict:
        """Verifica conectividade básica com o serviço de upload."""
        url = f"{BASE_URL_UPLOAD}/upload"
        logger.info("OPTIONS %s (health-check)", url)

        try:
            start = time.time()
            response = self.session.options(url, timeout=10)
            elapsed_ms = (time.time() - start) * 1000
            return {
                "available": response.status_code < 500,
                "status_code": response.status_code,
                "elapsed_ms": elapsed_ms,
            }
        except requests.RequestException as exc:
            logger.warning("Health-check falhou: %s", exc)
            return {"available": False, "status_code": 0, "elapsed_ms": 0}

    # ------------------------------------------------------------------
    # Chamada genérica cronometrada (para testes de performance)
    # ------------------------------------------------------------------
    def timed_request(self, method: str, url: str, **kwargs) -> dict:
        """
        Executa uma requisição HTTP genérica e retorna o tempo de
        resposta em milissegundos junto com status e corpo.
        """
        kwargs.setdefault("timeout", REQUEST_TIMEOUT)
        start = time.time()
        response = self.session.request(method, url, **kwargs)
        elapsed_ms = (time.time() - start) * 1000

        return {
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "body": response.json() if response.content else {},
        }
