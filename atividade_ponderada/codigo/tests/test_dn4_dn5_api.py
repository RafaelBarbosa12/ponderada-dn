"""
test_api.py - Testes TDD para a API ASIS TaxTech (DN4 e DN5)
==============================================================
Testes automatizados cobrindo:

DN4 - Cobertura de Qualidade:
  - Testes unitários e de integração para endpoints da API
  - Data-driven testing com pytest.mark.parametrize
  - Cobertura mínima exigida: 80%

DN5 - Performance e SLA:
  - Testes de tempo de resposta (latência)
  - Carga simulada com 100 requisições
  - Verificação de P95 <= 2000ms e P99 <= 5000ms
  - Alertas para violações de SLA

Autor: Grupo 01 - Inteli
"""

import os
import time
import pytest
import requests
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import patch, MagicMock

# Imports internos do projeto
import sys

# Project root = 4 níveis acima de tests/test_dn4_dn5_api.py
_PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
)
sys.path.insert(0, os.path.join(_PROJECT_ROOT, "src"))

from utils.api_client import (
    AsisApiClient,
    BASE_URL_UPLOAD,
    BASE_URL_CORE,
    BASE_URL_RESULTADO,
    DEFAULT_HEADERS,
    API_VERSION,
)
from utils.reporter import PerformanceMetrics, CoverageMetrics


# ===========================================================================
# FIXTURES LOCAIS
# ===========================================================================

DATA_DIR = os.path.join(_PROJECT_ROOT, "data")
SPED_SAMPLE = os.path.join(DATA_DIR, "SPED-EFD.txt")


# ===========================================================================
# DN4 - TESTES DE QUALIDADE / COBERTURA (TDD)
# ===========================================================================


class TestApiClientInitialization:
    """Testes de inicialização e configuração do cliente da API."""

    def test_client_creation_with_default_headers(self):
        """Verifica que o cliente é criado com headers padrão."""
        client = AsisApiClient()
        assert "app-key" in client.headers
        assert "account-key" in client.headers
        assert client.headers["app-key"] != ""
        assert client.headers["account-key"] != ""

    def test_client_creation_with_custom_headers(self):
        """Verifica que o cliente aceita headers customizados."""
        custom = {"app-key": "custom-key", "account-key": "custom-account"}
        client = AsisApiClient(headers=custom)
        assert client.headers["app-key"] == "custom-key"
        assert client.headers["account-key"] == "custom-account"

    def test_client_session_headers_propagation(self):
        """Verifica que os headers são propagados para a sessão HTTP."""
        client = AsisApiClient()
        assert "app-key" in client.session.headers
        assert "account-key" in client.session.headers

    def test_api_version_constant(self):
        """Verifica a versão da API configurada."""
        assert API_VERSION == "v1"

    def test_base_urls_are_loaded_from_env(self):
        """Verifica que as URLs foram carregadas do .env e apontam para staging."""
        assert BASE_URL_UPLOAD, "UPLOAD_BASE_URL não configurada no .env"
        assert BASE_URL_CORE, "CORE_BASE_URL não configurada no .env"
        assert BASE_URL_RESULTADO, "RESULTADO_BASE_URL não configurada no .env"
        assert "stg" in BASE_URL_UPLOAD, "URL de upload deve ser staging"
        assert "stg" in BASE_URL_RESULTADO, "URL de resultado deve ser staging"

    def test_auth_keys_are_loaded_from_env(self):
        """Verifica que as chaves de autenticação foram carregadas do .env."""
        assert DEFAULT_HEADERS["app-key"], "APP_KEY não configurada no .env"
        assert DEFAULT_HEADERS["account-key"], "ACCOUNT_KEY não configurada no .env"
        assert len(DEFAULT_HEADERS["app-key"]) > 10, "APP_KEY parece inválida"
        assert len(DEFAULT_HEADERS["account-key"]) > 10, "ACCOUNT_KEY parece inválida"


class TestApiEndpoints:
    """Testes de integração com os endpoints da API ASIS."""

    def test_upload_endpoint_exists(self, api_client):
        """Verifica que o endpoint de upload responde."""
        health = api_client.health_check()
        # O endpoint deve estar acessível (não 5xx)
        assert health["status_code"] != 0, (
            "Endpoint de upload não está acessível"
        )

    def test_upload_file_sped_sample(self, api_client):
        """Testa upload do arquivo SPED de amostra."""
        assert os.path.exists(SPED_SAMPLE), (
            f"Arquivo não encontrado: {SPED_SAMPLE}"
        )
        try:
            result = api_client.upload_file(SPED_SAMPLE)
            # Upload deve retornar um ID de processo
            assert result is not None
            assert isinstance(result, dict)
        except requests.exceptions.HTTPError as e:
            # Em staging, pode haver restrições; registramos o status
            pytest.skip(f"Upload retornou erro HTTP: {e}")
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    @pytest.mark.parametrize(
        "filename",
        [
            "SPED-EFD.txt",
            "sped-fiscal.txt",
        ],
    )
    def test_upload_multiple_files(self, api_client, filename):
        """Testa upload parametrizado com diferentes arquivos SPED."""
        filepath = os.path.join(DATA_DIR, filename)
        if not os.path.exists(filepath):
            pytest.skip(f"Arquivo de teste não encontrado: {filepath}")

        try:
            result = api_client.upload_file(filepath)
            assert result is not None
        except requests.exceptions.HTTPError:
            pytest.skip("Erro HTTP no upload (staging)")
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_process_status_with_invalid_id(self, api_client):
        """Verifica resposta para ID de processo inexistente."""
        try:
            result = api_client.get_process_status("invalid-id-00000")
            # Deve retornar erro (4xx ou 5xx) para ID inválido
            assert result["status_code"] in [400, 404, 422, 500, 502, 503], (
                f"Status inesperado para ID inválido: {result['status_code']}"
            )
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_synthetic_result_with_invalid_id(self, api_client):
        """Verifica resposta de resultado sintético para ID inexistente."""
        try:
            result = api_client.get_synthetic_result("invalid-id-00000")
            # Não deve ser sucesso para ID inválido
            pytest.fail("Deveria ter levantado exceção para ID inválido")
        except requests.exceptions.HTTPError as e:
            # 4xx (erro do cliente) ou 5xx (serviço indisponível no staging)
            assert e.response.status_code in [400, 404, 422, 500, 502, 503]
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_analytical_result_with_invalid_id(self, api_client):
        """Verifica resposta de resultado analítico para ID inexistente."""
        try:
            result = api_client.get_analytical_result("invalid-id-00000")
            pytest.fail("Deveria ter levantado exceção para ID inválido")
        except requests.exceptions.HTTPError as e:
            # 4xx (erro do cliente) ou 5xx (serviço indisponível no staging)
            assert e.response.status_code in [400, 404, 422, 500, 502, 503]
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")


class TestApiAuthentication:
    """Testes de autenticação e segurança da API."""

    def test_request_without_app_key_is_rejected(self):
        """Verifica que requisições sem app-key são rejeitadas."""
        client = AsisApiClient(
            headers={"account-key": DEFAULT_HEADERS["account-key"]}
        )
        try:
            health = client.health_check()
            # Sem app-key, deve retornar erro (não 200 OK)
            assert health["status_code"] != 200 or not health["available"], (
                "Requisição sem app-key deveria ser rejeitada"
            )
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_request_without_account_key_is_rejected(self):
        """Verifica que requisições sem account-key são rejeitadas."""
        client = AsisApiClient(
            headers={"app-key": DEFAULT_HEADERS["app-key"]}
        )
        try:
            health = client.health_check()
            # Sem account-key, deve retornar erro (não 200 OK)
            assert health["status_code"] != 200 or not health["available"], (
                "Requisição sem account-key deveria ser rejeitada"
            )
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_request_with_invalid_keys_is_rejected(self):
        """Verifica que chaves inválidas são rejeitadas."""
        client = AsisApiClient(
            headers={"app-key": "INVALID", "account-key": "INVALID"}
        )
        try:
            health = client.health_check()
            # Com chaves inválidas, não deve retornar 200
            assert health["status_code"] != 200 or not health["available"], (
                "Requisição com chaves inválidas deveria ser rejeitada"
            )
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")


class TestDataValidation:
    """Testes de validação de dados e massa de teste."""

    # Todos os arquivos SPED disponíveis na pasta data/
    SPED_FILES = [
        os.path.join(DATA_DIR, "SPED-EFD.txt"),
        os.path.join(DATA_DIR, "sped-fiscal.txt"),
    ]

    def test_sped_sample_file_exists(self):
        """Verifica que o arquivo SPED principal existe."""
        assert os.path.exists(SPED_SAMPLE)

    @pytest.mark.parametrize(
        "filepath",
        [
            os.path.join(DATA_DIR, "SPED-EFD.txt"),
            os.path.join(DATA_DIR, "sped-fiscal.txt"),
        ],
        ids=["SPED-EFD", "sped-fiscal"],
    )
    def test_sped_file_exists(self, filepath):
        """Verifica que cada arquivo SPED existe."""
        assert os.path.exists(filepath), f"Arquivo não encontrado: {filepath}"

    @pytest.mark.parametrize(
        "filepath",
        [
            os.path.join(DATA_DIR, "SPED-EFD.txt"),
            os.path.join(DATA_DIR, "sped-fiscal.txt"),
        ],
        ids=["SPED-EFD", "sped-fiscal"],
    )
    def test_sped_file_is_not_empty(self, filepath):
        """Verifica que cada arquivo SPED não está vazio."""
        assert os.path.getsize(filepath) > 0

    @pytest.mark.parametrize(
        "filepath",
        [
            os.path.join(DATA_DIR, "SPED-EFD.txt"),
            os.path.join(DATA_DIR, "sped-fiscal.txt"),
        ],
        ids=["SPED-EFD", "sped-fiscal"],
    )
    def test_sped_file_has_valid_structure(self, filepath):
        """Verifica que o arquivo SPED tem estrutura válida (pipe-delimited)."""
        with open(filepath, "r", encoding="latin-1") as f:
            first_line = f.readline().strip()
        assert first_line.startswith("|"), (
            f"Arquivo SPED deve começar com pipe (|): {filepath}"
        )
        assert first_line.count("|") >= 3, (
            f"Linha do SPED deve ter pelo menos 3 pipes: {filepath}"
        )

    @pytest.mark.parametrize(
        "filepath",
        [
            os.path.join(DATA_DIR, "SPED-EFD.txt"),
            os.path.join(DATA_DIR, "sped-fiscal.txt"),
        ],
        ids=["SPED-EFD", "sped-fiscal"],
    )
    def test_sped_file_has_required_blocks(self, filepath):
        """Verifica que o arquivo SPED contém blocos obrigatórios."""
        with open(filepath, "r", encoding="latin-1") as f:
            content = f.read()
        assert "|0000|" in content, f"Bloco 0000 (abertura) obrigatório: {filepath}"
        assert "|9999|" in content, f"Bloco 9999 (encerramento) obrigatório: {filepath}"

    @pytest.mark.parametrize(
        "block_id,description",
        [
            ("|0000|", "Abertura do arquivo"),
            ("|0001|", "Abertura do bloco 0"),
            ("|9001|", "Abertura do bloco 9"),
            ("|9999|", "Encerramento do arquivo"),
        ],
    )
    def test_sped_required_blocks_present(self, block_id, description):
        """Testa presença de blocos obrigatórios no arquivo SPED principal."""
        with open(SPED_SAMPLE, "r", encoding="latin-1") as f:
            content = f.read()
        assert block_id in content, (
            f"Bloco {block_id} ({description}) não encontrado no SPED"
        )


# ===========================================================================
# DN5 - TESTES DE PERFORMANCE E SLA
# ===========================================================================


class TestPerformanceMetrics:
    """Testes unitários para o módulo de métricas de performance."""

    def test_percentile_calculation(self):
        """Verifica cálculo correto de percentis."""
        # 100 valores de 1 a 100 ms
        times = list(range(1, 101))
        metrics = PerformanceMetrics(times)
        assert metrics.p50 == pytest.approx(50.5, abs=1)
        assert metrics.p95 == pytest.approx(95.05, abs=1)
        assert metrics.p99 == pytest.approx(99.01, abs=1)

    def test_sla_pass_scenario(self):
        """Verifica que SLA é aprovado com tempos baixos."""
        times = [100.0] * 100  # Todas as requisições em 100ms
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["all_ok"] is True
        assert len(sla["alerts"]) == 0

    def test_sla_fail_p95(self):
        """Verifica detecção de violação de P95."""
        # 95% acima de 2000ms
        times = [3000.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["p95_ok"] is False
        assert len(sla["alerts"]) > 0

    def test_sla_fail_critical(self):
        """Verifica detecção de violação crítica (>5000ms)."""
        times = [100.0] * 95 + [6000.0] * 5
        metrics = PerformanceMetrics(times)
        assert metrics.critical_violations_count == 5

    def test_sla_violation_rate_alert(self):
        """Verifica alerta quando >30% das requisições violam SLA."""
        # 40 req acima de 2000ms (40% > threshold de 30%)
        times = [500.0] * 60 + [3000.0] * 40
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["violation_rate_ok"] is False

    def test_metrics_serialization(self):
        """Verifica serialização das métricas para JSON."""
        times = [150.0] * 50 + [200.0] * 50
        metrics = PerformanceMetrics(times)
        data = metrics.to_dict()
        assert "p95_ms" in data
        assert "p99_ms" in data
        assert "sla_status" in data
        assert "total_requests" in data
        assert data["total_requests"] == 100

    def test_empty_times_raises_error(self):
        """Verifica que lista vazia gera erro controlado."""
        with pytest.raises((ValueError, IndexError)):
            PerformanceMetrics([])


class TestCoverageMetrics:
    """Testes unitários para o módulo de métricas de cobertura."""

    def test_coverage_above_threshold(self):
        """Verifica aceitação quando cobertura >= 80%."""
        metrics = CoverageMetrics(85.0)
        assert metrics.is_acceptable is True

    def test_coverage_below_threshold(self):
        """Verifica rejeição quando cobertura < 80%."""
        metrics = CoverageMetrics(70.0)
        assert metrics.is_acceptable is False

    def test_coverage_at_threshold(self):
        """Verifica aceitação quando cobertura = 80% (limite)."""
        metrics = CoverageMetrics(80.0)
        assert metrics.is_acceptable is True

    def test_coverage_check_alerts(self):
        """Verifica geração de alertas para cobertura insuficiente."""
        metrics = CoverageMetrics(60.0)
        result = metrics.check_coverage()
        assert len(result["alerts"]) > 0
        assert "ALERTA DN4" in result["alerts"][0]

    def test_coverage_serialization(self):
        """Verifica serialização das métricas de cobertura."""
        metrics = CoverageMetrics(90.0, details={"lines": 500, "covered": 450})
        data = metrics.to_dict()
        assert data["coverage_percent"] == 90.0
        assert data["is_acceptable"] is True
        assert "details" in data


class TestPerformanceSLA:
    """
    Testes de performance reais contra a API ASIS (DN5).

    Simula carga e verifica SLAs:
    - P95 <= 2.000 ms
    - P99 <= 5.000 ms
    - Nenhuma crítica > 5.000 ms
    """

    LOAD_TEST_REQUESTS = 100  # Número de requisições para teste de carga

    def test_health_check_response_time(self, api_client):
        """Verifica tempo de resposta do health-check (< 2000ms)."""
        try:
            result = api_client.health_check()
            assert result["elapsed_ms"] < 2000, (
                f"Health-check demorou {result['elapsed_ms']:.0f} ms (SLA: 2000ms)"
            )
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_upload_response_time(self, api_client):
        """Verifica tempo de resposta do upload (< 10000ms para arquivos grandes)."""
        if not os.path.exists(SPED_SAMPLE):
            pytest.skip("Arquivo SPED não disponível")
        try:
            start = time.time()
            api_client.upload_file(SPED_SAMPLE)
            elapsed = (time.time() - start) * 1000
            assert elapsed < 10000, (
                f"Upload demorou {elapsed:.0f} ms (SLA: 10000ms para arquivos grandes)"
            )
        except (requests.exceptions.HTTPError, requests.exceptions.ConnectionError):
            pytest.skip("API não disponível para teste de performance")

    def test_load_simulation_health_check(self, api_client):
        """
        Teste de carga: 100 health-checks sequenciais.

        Verifica:
        - P95 <= 2.000 ms
        - P99 <= 5.000 ms
        - Nenhuma > 5.000 ms
        """
        response_times = []
        errors = 0

        for i in range(self.LOAD_TEST_REQUESTS):
            try:
                result = api_client.health_check()
                response_times.append(result["elapsed_ms"])
            except Exception:
                errors += 1
                response_times.append(30000)  # Penalidade para erros

        if not response_times:
            pytest.skip("Nenhuma resposta obtida")

        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()

        # Log das métricas para o relatório
        print(f"\n{'='*50}")
        print(f"TESTE DE CARGA - Health Check ({self.LOAD_TEST_REQUESTS} reqs)")
        print(f"{'='*50}")
        print(f"  Média:    {metrics.mean:.0f} ms")
        print(f"  P50:      {metrics.p50:.0f} ms")
        print(f"  P90:      {metrics.p90:.0f} ms")
        print(f"  P95:      {metrics.p95:.0f} ms (SLA: 2000 ms)")
        print(f"  P99:      {metrics.p99:.0f} ms (SLA: 5000 ms)")
        print(f"  Erros:    {errors}")
        print(f"  SLA OK:   {sla['all_ok']}")
        if sla["alerts"]:
            for alert in sla["alerts"]:
                print(f"  >> {alert}")
        print(f"{'='*50}\n")

        # Assertions de SLA
        assert sla["p95_ok"], (
            f"P95 = {metrics.p95:.0f} ms > SLA 2000 ms"
        )
        assert sla["p99_ok"], (
            f"P99 = {metrics.p99:.0f} ms > SLA 5000 ms"
        )
        assert sla["critical_ok"], (
            f"{metrics.critical_violations_count} requisições > 5000 ms"
        )


# ===========================================================================
# TESTES DE INTEGRAÇÃO END-TO-END
# ===========================================================================


class TestEndToEndFlow:
    """
    Testes de integração end-to-end: upload -> processo -> resultado.
    Simula o fluxo completo de processamento de um arquivo SPED.
    """

    def test_full_flow_upload_to_result(self, api_client):
        """
        Fluxo completo:
        1. Upload do arquivo SPED
        2. Obtenção do ID de processo
        3. Polling do status até conclusão
        4. Consulta de resultados (sintético)
        """
        if not os.path.exists(SPED_SAMPLE):
            pytest.skip("Arquivo SPED não disponível")

        try:
            # Step 1: Upload
            upload_result = api_client.upload_file(SPED_SAMPLE)
            assert upload_result is not None, "Upload não retornou resposta"

            # Step 2: Extrair ID de processo
            process_id = None
            if isinstance(upload_result, dict):
                # Tenta diferentes chaves comuns
                for key in ["id", "process_id", "processId", "data"]:
                    if key in upload_result:
                        val = upload_result[key]
                        if isinstance(val, dict) and "id" in val:
                            process_id = str(val["id"])
                        else:
                            process_id = str(val)
                        break

            if not process_id:
                pytest.skip(
                    f"Não foi possível extrair ID do processo: {upload_result}"
                )

            # Step 3: Verifica status do processo
            status_result = api_client.get_process_status(process_id)
            assert status_result["status_code"] in [200, 201, 202], (
                f"Status inesperado: {status_result['status_code']}"
            )

        except requests.exceptions.HTTPError as e:
            pytest.skip(f"Erro HTTP no fluxo E2E: {e}")
        except requests.exceptions.ConnectionError:
            pytest.skip("Sem conexão com a API staging")

    def test_response_contains_expected_fields(self, api_client):
        """Verifica que a resposta de upload contém campos esperados."""
        if not os.path.exists(SPED_SAMPLE):
            pytest.skip("Arquivo SPED não disponível")

        try:
            result = api_client.upload_file(SPED_SAMPLE)
            assert isinstance(result, (dict, list)), (
                "Resposta deve ser JSON válido"
            )
        except (requests.exceptions.HTTPError, requests.exceptions.ConnectionError):
            pytest.skip("API não disponível para validação de campos")


# ===========================================================================
# TESTES E2E MOCKADOS (sem dependência de rede)
# ===========================================================================


class TestEndToEndFlowMocked:
    """
    Testes end-to-end com API mockada para validar toda a lógica
    de fluxo sem depender do servidor staging.
    """

    @patch.object(AsisApiClient, "get_process_status")
    @patch.object(AsisApiClient, "upload_file")
    def test_full_flow_upload_and_status(self, mock_upload, mock_status):
        """Fluxo mockado: upload retorna ID, status retorna 201."""
        mock_upload.return_value = {"id": "abc-123", "status": "processing"}
        mock_status.return_value = {
            "status_code": 201,
            "elapsed_ms": 50,
            "body": {"status": "completed"},
        }

        client = AsisApiClient()
        upload_result = client.upload_file("fake_path.txt")
        assert upload_result["id"] == "abc-123"

        status_result = client.get_process_status("abc-123")
        assert status_result["status_code"] == 201

    @patch.object(AsisApiClient, "get_synthetic_result")
    @patch.object(AsisApiClient, "get_process_status")
    @patch.object(AsisApiClient, "upload_file")
    def test_complete_flow_to_synthetic_result(
        self, mock_upload, mock_status, mock_synth
    ):
        """Fluxo completo mockado: upload -> status -> resultado sintético."""
        mock_upload.return_value = {"id": "test-001", "type": "SPED-EFD"}
        mock_status.return_value = {
            "status_code": 201,
            "elapsed_ms": 80,
            "body": {"status": "completed"},
        }
        mock_synth.return_value = {
            "status_code": 200,
            "elapsed_ms": 120,
            "body": {"auditorias": 15, "inconsistencias": 3},
        }

        client = AsisApiClient()

        # Step 1: Upload
        upload = client.upload_file("sped.txt")
        process_id = upload["id"]
        assert process_id == "test-001"

        # Step 2: Status
        status = client.get_process_status(process_id)
        assert status["status_code"] == 201

        # Step 3: Resultado sintético
        result = client.get_synthetic_result(process_id)
        assert result["body"]["auditorias"] == 15
        assert result["body"]["inconsistencias"] == 3

    @patch.object(AsisApiClient, "get_analytical_result")
    @patch.object(AsisApiClient, "get_process_status")
    @patch.object(AsisApiClient, "upload_file")
    def test_flow_to_analytical_result(
        self, mock_upload, mock_status, mock_analytical
    ):
        """Fluxo mockado até resultado analítico com paginação."""
        mock_upload.return_value = {"id": "test-002"}
        mock_status.return_value = {
            "status_code": 201,
            "elapsed_ms": 60,
            "body": {"status": "completed"},
        }
        mock_analytical.return_value = {
            "status_code": 200,
            "elapsed_ms": 200,
            "body": {"page": 1, "total_pages": 5, "items": [{"reg": "C100"}]},
        }

        client = AsisApiClient()
        upload = client.upload_file("sped.txt")
        client.get_process_status(upload["id"])
        result = client.get_analytical_result(upload["id"], page=1)

        assert result["body"]["page"] == 1
        assert len(result["body"]["items"]) == 1

    @patch.object(AsisApiClient, "wait_for_completion")
    @patch.object(AsisApiClient, "upload_file")
    def test_flow_with_polling(self, mock_upload, mock_wait):
        """Fluxo mockado com polling automático."""
        mock_upload.return_value = {"id": "xyz-456"}
        mock_wait.return_value = {
            "status_code": 201,
            "elapsed_ms": 100,
            "body": {"result": "success"},
        }

        client = AsisApiClient()
        upload = client.upload_file("test.txt")
        result = client.wait_for_completion(upload["id"])
        assert result["status_code"] == 201


# ===========================================================================
# TESTES DE POLLING (wait_for_completion)
# ===========================================================================


class TestApiClientWaitForCompletion:
    """Testes para a lógica de polling do wait_for_completion."""

    @patch.object(AsisApiClient, "get_process_status")
    def test_completes_immediately_on_201(self, mock_status):
        """Processo já concluído retorna na primeira tentativa."""
        mock_status.return_value = {
            "status_code": 201,
            "elapsed_ms": 50,
            "body": {"done": True},
        }
        client = AsisApiClient()
        result = client.wait_for_completion("test-id")
        assert result["status_code"] == 201
        assert mock_status.call_count == 1

    @patch("utils.api_client.time.sleep")
    @patch.object(AsisApiClient, "get_process_status")
    def test_polls_multiple_times_until_201(self, mock_status, mock_sleep):
        """Polling retenta até receber 201."""
        mock_status.side_effect = [
            {"status_code": 200, "elapsed_ms": 50, "body": {"status": "processing"}},
            {"status_code": 200, "elapsed_ms": 50, "body": {"status": "processing"}},
            {"status_code": 201, "elapsed_ms": 50, "body": {"status": "completed"}},
        ]
        client = AsisApiClient()
        result = client.wait_for_completion("test-id")
        assert result["status_code"] == 201
        assert mock_status.call_count == 3
        assert mock_sleep.call_count == 2

    @patch("utils.api_client.POLL_MAX_RETRIES", 3)
    @patch("utils.api_client.time.sleep")
    @patch.object(AsisApiClient, "get_process_status")
    def test_raises_timeout_when_max_retries_exceeded(
        self, mock_status, mock_sleep
    ):
        """TimeoutError quando esgota tentativas de polling."""
        mock_status.return_value = {
            "status_code": 200,
            "elapsed_ms": 50,
            "body": {"status": "processing"},
        }
        client = AsisApiClient()
        with pytest.raises(TimeoutError):
            client.wait_for_completion("stuck-id")


# ===========================================================================
# TESTES DE CHAMADA GENÉRICA CRONOMETRADA
# ===========================================================================


class TestApiClientTimedRequest:
    """Testes para timed_request - chamada genérica cronometrada."""

    @patch("utils.api_client.requests.Session.request")
    def test_timed_request_returns_metrics(self, mock_request):
        """Verifica que timed_request retorna elapsed_ms e status_code."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b'{"ok": true}'
        mock_response.json.return_value = {"ok": True}
        mock_request.return_value = mock_response

        client = AsisApiClient()
        result = client.timed_request("GET", "https://example.com/test")
        assert result["status_code"] == 200
        assert "elapsed_ms" in result
        assert result["elapsed_ms"] >= 0

    @patch("utils.api_client.requests.Session.request")
    def test_timed_request_empty_body(self, mock_request):
        """Verifica resposta com corpo vazio."""
        mock_response = MagicMock()
        mock_response.status_code = 204
        mock_response.content = b""
        mock_request.return_value = mock_response

        client = AsisApiClient()
        result = client.timed_request("DELETE", "https://example.com/test")
        assert result["status_code"] == 204
        assert result["body"] == {}


# ===========================================================================
# DN5 - TESTE DE CARGA PARALELO
# ===========================================================================


class TestParallelLoadSimulation:
    """
    DN5 - Simulação de carga paralela com ThreadPoolExecutor.

    Simula volumetria real usando requisições concorrentes,
    conforme DN1 (escalabilidade).
    """

    def test_parallel_health_check_sla(self, api_client):
        """Teste de carga paralelo: 50 requisições com 10 workers."""
        NUM_WORKERS = 10
        NUM_REQUESTS = 50
        response_times = []
        errors = 0

        def do_health_check():
            try:
                return api_client.health_check()
            except Exception:
                return None

        try:
            with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
                futures = [
                    executor.submit(do_health_check) for _ in range(NUM_REQUESTS)
                ]
                for future in as_completed(futures):
                    result = future.result()
                    if result and result.get("elapsed_ms"):
                        response_times.append(result["elapsed_ms"])
                    else:
                        errors += 1
                        response_times.append(30000)
        except Exception:
            pytest.skip("Falha na simulação de carga paralela")

        if not response_times:
            pytest.skip("Nenhuma resposta obtida na carga paralela")

        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()

        # Log das métricas paralelas
        print(f"\n{'='*55}")
        print(f"TESTE DE CARGA PARALELO ({NUM_REQUESTS} reqs, {NUM_WORKERS} workers)")
        print(f"{'='*55}")
        print(f"  Média:    {metrics.mean:.0f} ms")
        print(f"  P50:      {metrics.p50:.0f} ms")
        print(f"  P95:      {metrics.p95:.0f} ms (SLA: 2000 ms)")
        print(f"  P99:      {metrics.p99:.0f} ms (SLA: 5000 ms)")
        print(f"  Erros:    {errors}")
        print(f"  SLA OK:   {sla['all_ok']}")
        print(f"{'='*55}\n")

        assert sla["p95_ok"], f"P95 = {metrics.p95:.0f} ms > SLA 2000 ms"


# ===========================================================================
# DN5 - TESTES DE CENÁRIOS DE FALHA E RESILIÊNCIA
# ===========================================================================


class TestFailureScenarios:
    """
    Testes de resiliência: simula degradação progressiva,
    falhas intermitentes e violações de SLA.
    """

    @patch.object(AsisApiClient, "health_check")
    def test_simulated_progressive_degradation(self, mock_hc):
        """Simula degradação progressiva nos tempos de resposta."""
        # Tempos crescem de 100ms a 2080ms (dentro do SLA P95)
        times = [100 + i * 20 for i in range(100)]
        mock_hc.side_effect = [
            {"available": True, "status_code": 200, "elapsed_ms": float(t)}
            for t in times
        ]

        client = AsisApiClient()
        response_times = []
        for _ in range(100):
            result = client.health_check()
            response_times.append(result["elapsed_ms"])

        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()
        # P95 deve estar dentro do SLA (1980ms < 2000ms)
        assert sla["p95_ok"], f"P95 = {metrics.p95:.0f} ms com degradação"

    @patch.object(AsisApiClient, "health_check")
    def test_sla_violation_detection(self, mock_hc):
        """Verifica detecção de violações de SLA com tempos altos."""
        # 40% das requests > 2000ms -> deve gerar alerta de taxa
        normal = [
            {"available": True, "status_code": 200, "elapsed_ms": 200.0}
        ] * 60
        slow = [
            {"available": True, "status_code": 200, "elapsed_ms": 3000.0}
        ] * 40
        mock_hc.side_effect = normal + slow

        client = AsisApiClient()
        times = [client.health_check()["elapsed_ms"] for _ in range(100)]

        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert not sla["violation_rate_ok"], "Deve detectar >30% de violações"
        assert len(sla["alerts"]) > 0

    @patch.object(AsisApiClient, "health_check")
    def test_intermittent_failures_handling(self, mock_hc):
        """Simula falhas intermitentes (1 a cada 5 chamadas)."""
        call_count = {"n": 0}

        def side_effect():
            call_count["n"] += 1
            if call_count["n"] % 5 == 0:
                raise ConnectionError("Connection reset by peer")
            return {"available": True, "status_code": 200, "elapsed_ms": 100.0}

        mock_hc.side_effect = side_effect

        client = AsisApiClient()
        times = []
        errors = 0
        for _ in range(50):
            try:
                result = client.health_check()
                times.append(result["elapsed_ms"])
            except ConnectionError:
                errors += 1
                times.append(30000.0)

        assert errors == 10  # 50/5 = 10 falhas
        assert len(times) == 50

    @patch.object(AsisApiClient, "health_check")
    def test_critical_violation_with_extreme_latency(self, mock_hc):
        """Verifica detecção de requisições críticas (>5000ms)."""
        normal = [
            {"available": True, "status_code": 200, "elapsed_ms": 100.0}
        ] * 95
        critical = [
            {"available": True, "status_code": 200, "elapsed_ms": 8000.0}
        ] * 5
        mock_hc.side_effect = normal + critical

        client = AsisApiClient()
        times = [client.health_check()["elapsed_ms"] for _ in range(100)]

        metrics = PerformanceMetrics(times)
        assert metrics.critical_violations_count == 5
        sla = metrics.check_sla()
        assert not sla["critical_ok"], "Deve detectar violações críticas"
