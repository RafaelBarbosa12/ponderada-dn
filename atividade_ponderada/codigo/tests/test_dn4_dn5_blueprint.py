"""
test_blueprint.py - Testes unitários para o orquestrador blueprint_dn4_dn5.py
===============================================================================
Testa todas as funções do blueprint com mocks para evitar
chamadas reais a subprocess e à API ASIS TaxTech.

Cobre:
  - Parsing de cobertura e contagem de testes (_parse_coverage, _parse_test_count)
  - Execução de DN4 com subprocess mockado (run_dn4_tests)
  - Execução de DN5 com API client mockado (run_dn5_performance)
  - Orquestrador principal com todas as fases (run_blueprint)
  - Banner e resumo de performance (print_banner, _print_performance_summary)
  - Obtenção de informações Git (_get_git_info)

Autor: Grupo 01 - Inteli
"""

import os
import sys
import subprocess
import pytest
from unittest.mock import patch, MagicMock

# Adiciona diretório src/ ao path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from blueprint_dn4_dn5 import (
    _parse_coverage,
    _parse_test_count,
    _get_git_info,
    run_dn4_tests,
    run_dn5_performance,
    _print_performance_summary,
    print_banner,
    run_blueprint,
    EXECUTION_COUNT,
    LOAD_TEST_REQUESTS,
    MIN_COVERAGE,
)
from utils.reporter import PerformanceMetrics


# ===========================================================================
# TESTES DE PARSING
# ===========================================================================


class TestParseCoverage:
    """Testes para _parse_coverage - extração de % do output do pytest-cov."""

    def test_parse_standard_total_line(self):
        """Parseia formato padrão: TOTAL  500  100  80%"""
        output = "Name   Stmts   Miss  Cover\nTOTAL    500    100    80%"
        assert _parse_coverage(output) == 80.0

    def test_parse_high_coverage(self):
        """Parseia cobertura de 95%."""
        output = "TOTAL    1000    50    95%"
        assert _parse_coverage(output) == 95.0

    def test_parse_full_coverage(self):
        """Parseia cobertura de 100%."""
        output = "TOTAL    200    0    100%"
        assert _parse_coverage(output) == 100.0

    def test_parse_low_coverage(self):
        """Parseia cobertura baixa de 30%."""
        output = "TOTAL    300    210    30%"
        assert _parse_coverage(output) == 30.0

    def test_parse_alternative_percent_format(self):
        """Parseia formato alternativo com % no final da linha."""
        output = "some output\n85%\n"
        assert _parse_coverage(output) == 85.0

    def test_parse_alternative_decimal_format(self):
        """Parseia formato com casas decimais."""
        output = "coverage result: 78.5%\n"
        assert _parse_coverage(output) == 78.5

    def test_parse_no_coverage_returns_zero(self):
        """Retorna 0.0 quando não encontra cobertura no output."""
        output = "no coverage info here at all"
        assert _parse_coverage(output) == 0.0

    def test_parse_empty_output(self):
        """Retorna 0.0 para output vazio."""
        assert _parse_coverage("") == 0.0

    def test_parse_mixed_output_with_total(self):
        """Parseia cobertura em output com várias linhas de módulos."""
        output = (
            "Name                Stmts   Miss  Cover\n"
            "utils/api_client      96     22    77%\n"
            "utils/reporter       132     47    64%\n"
            "TOTAL                720    312    57%\n"
        )
        assert _parse_coverage(output) == 57.0


class TestParseTestCount:
    """Testes para _parse_test_count - extração de contagem de testes."""

    def test_parse_all_passed(self):
        """Parseia output com todos os testes passando."""
        output = "========= 45 passed in 10.5s ========="
        counts = _parse_test_count(output)
        assert counts["passed"] == 45
        assert counts["failed"] == 0
        assert counts["skipped"] == 0
        assert counts["total"] == 45

    def test_parse_mixed_results(self):
        """Parseia output com passed, failed e skipped."""
        output = "30 passed, 5 failed, 2 skipped in 25s"
        counts = _parse_test_count(output)
        assert counts["passed"] == 30
        assert counts["failed"] == 5
        assert counts["skipped"] == 2
        assert counts["total"] == 37

    def test_parse_only_failed(self):
        """Parseia output com apenas testes falhando."""
        output = "10 failed in 5s"
        counts = _parse_test_count(output)
        assert counts["passed"] == 0
        assert counts["failed"] == 10
        assert counts["total"] == 10

    def test_parse_passed_and_skipped(self):
        """Parseia output com passed e skipped (sem falhas)."""
        output = "40 passed, 3 skipped in 15s"
        counts = _parse_test_count(output)
        assert counts["passed"] == 40
        assert counts["skipped"] == 3
        assert counts["total"] == 43

    def test_parse_no_test_output(self):
        """Retorna zeros para output sem informação de testes."""
        output = "no tests collected"
        counts = _parse_test_count(output)
        assert counts["total"] == 0

    def test_parse_empty_output(self):
        """Retorna zeros para output vazio."""
        counts = _parse_test_count("")
        assert counts["total"] == 0


# ===========================================================================
# TESTES DE GIT INFO
# ===========================================================================


class TestGetGitInfo:
    """Testes para _get_git_info - obtém hash e branch do Git."""

    def test_returns_dict_with_keys(self):
        """Verifica que retorna dict com git_hash e git_branch."""
        info = _get_git_info()
        assert "git_hash" in info
        assert "git_branch" in info

    def test_returns_valid_hash_in_git_repo(self):
        """Em um repo Git, o hash não deve ser 'unknown'."""
        info = _get_git_info()
        # Estamos em um repo Git, então deve retornar um hash real
        assert info["git_hash"] != "unknown"
        assert len(info["git_hash"]) >= 7

    def test_returns_valid_branch_in_git_repo(self):
        """Em um repo Git, a branch não deve ser 'unknown'."""
        info = _get_git_info()
        assert info["git_branch"] != "unknown"
        assert len(info["git_branch"]) > 0

    @patch("blueprint_dn4_dn5.subprocess.check_output")
    def test_handles_git_failure_gracefully(self, mock_check):
        """Retorna 'unknown' quando Git não está disponível."""
        mock_check.side_effect = FileNotFoundError("git not found")
        info = _get_git_info()
        assert info["git_hash"] == "unknown"
        assert info["git_branch"] == "unknown"


# ===========================================================================
# TESTES DO ORQUESTRADOR DN4 (COM MOCKS)
# ===========================================================================


class TestRunDn4Tests:
    """Testes para run_dn4_tests com subprocess mockado."""

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_successful_run_high_coverage(self, mock_run):
        """Execução bem-sucedida com cobertura acima do mínimo."""
        mock_run.return_value = MagicMock(
            stdout="45 passed, 1 skipped\nTOTAL    720    144    80%",
            stderr="",
            returncode=0,
        )
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 80.0
        assert result["is_acceptable"] is True
        assert result["details"]["tests_passed"] == 45
        assert result["details"]["tests_skipped"] == 1

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_run_with_low_coverage(self, mock_run):
        """Execução com cobertura abaixo do mínimo gera alertas."""
        mock_run.return_value = MagicMock(
            stdout="10 passed\nTOTAL    100    60    40%",
            stderr="",
            returncode=0,
        )
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 40.0
        assert result["is_acceptable"] is False
        assert len(result["status"]["alerts"]) > 0
        assert "ALERTA DN4" in result["status"]["alerts"][0]

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_run_with_failures(self, mock_run):
        """Execução com testes falhando."""
        mock_run.return_value = MagicMock(
            stdout="8 passed, 2 failed\nTOTAL    500    100    80%",
            stderr="",
            returncode=1,
        )
        result = run_dn4_tests(2)
        assert result["details"]["tests_passed"] == 8
        assert result["details"]["tests_failed"] == 2
        assert result["details"]["exit_code"] == 1

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_timeout_handling(self, mock_run):
        """Trata timeout do subprocess retornando cobertura 0%."""
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="pytest", timeout=300
        )
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 0.0
        assert result["is_acceptable"] is False

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_generic_exception_handling(self, mock_run):
        """Trata exceção genérica retornando cobertura 0%."""
        mock_run.side_effect = RuntimeError("unexpected error")
        result = run_dn4_tests(3)
        assert result["coverage_percent"] == 0.0
        assert "error" in result["details"]

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_multiple_executions(self, mock_run):
        """Verifica execuções múltiplas (1, 2, 3)."""
        mock_run.return_value = MagicMock(
            stdout="20 passed\nTOTAL    100    15    85%",
            stderr="",
            returncode=0,
        )
        for i in range(1, 4):
            result = run_dn4_tests(i)
            assert result["coverage_percent"] == 85.0
            assert result["details"]["execution"] == i


# ===========================================================================
# TESTES DO ORQUESTRADOR DN5 (COM MOCKS)
# ===========================================================================


class TestRunDn5Performance:
    """Testes para run_dn5_performance com API client mockado."""

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_successful_load_test(self, MockClient):
        """Teste de carga bem-sucedido com todos os SLAs atendidos."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.return_value = {
            "available": True,
            "status_code": 200,
            "elapsed_ms": 100.0,
        }

        result = run_dn5_performance(1)
        assert "total_requests" in result
        assert result["total_requests"] == LOAD_TEST_REQUESTS
        assert result["sla_status"]["all_ok"] is True
        assert result["execution"] == 1
        assert result["errors"] == 0

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_with_partial_errors(self, MockClient):
        """Teste de carga com alguns erros (penalidade de 30s)."""
        mock_instance = MockClient.return_value
        call_count = {"n": 0}

        def side_effect():
            call_count["n"] += 1
            if call_count["n"] % 20 == 0:  # 5% de erro
                raise ConnectionError("Connection refused")
            return {"available": True, "status_code": 200, "elapsed_ms": 150.0}

        mock_instance.health_check.side_effect = side_effect
        result = run_dn5_performance(1)
        assert result["errors"] > 0
        assert result["total_requests"] == LOAD_TEST_REQUESTS

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_all_errors(self, MockClient):
        """Teste de carga com todas as requisições falhando."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.side_effect = ConnectionError("No connection")

        result = run_dn5_performance(1)
        assert result["errors"] == LOAD_TEST_REQUESTS
        # Deve ter response_times (penalidades) então não retorna erro
        assert result["total_requests"] == LOAD_TEST_REQUESTS

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_sla_violation(self, MockClient):
        """Teste de carga com violação de SLA (tempos altos)."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.return_value = {
            "available": True,
            "status_code": 200,
            "elapsed_ms": 3000.0,  # Acima do P95 SLA de 2000ms
        }

        result = run_dn5_performance(1)
        assert result["sla_status"]["p95_ok"] is False
        assert len(result["sla_status"]["alerts"]) > 0

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_status_codes_tracking(self, MockClient):
        """Verifica rastreamento de status codes."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.return_value = {
            "available": True,
            "status_code": 200,
            "elapsed_ms": 80.0,
        }

        result = run_dn5_performance(1)
        assert "status_codes" in result
        assert 200 in result["status_codes"]
        assert result["status_codes"][200] == LOAD_TEST_REQUESTS


# ===========================================================================
# TESTES DE SAÍDA / DISPLAY
# ===========================================================================


class TestPrintBanner:
    """Testes para print_banner."""

    def test_banner_contains_project_info(self, capsys):
        """Verifica que o banner contém informações do projeto."""
        print_banner()
        captured = capsys.readouterr()
        assert "BLUEPRINT DN4 & DN5" in captured.out
        assert "ASIS TaxTech" in captured.out
        assert "API v1" in captured.out

    def test_banner_shows_execution_count(self, capsys):
        """Verifica que o banner mostra número de execuções."""
        print_banner()
        captured = capsys.readouterr()
        assert str(EXECUTION_COUNT) in captured.out


class TestPrintPerformanceSummary:
    """Testes para _print_performance_summary."""

    def test_summary_pass_scenario(self, capsys):
        """Resumo de performance com SLA aprovado."""
        times = [100.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        _print_performance_summary(1, metrics, 0, sla)
        captured = capsys.readouterr()
        assert "DN5 - Execução 1" in captured.out
        assert "APROVADO" in captured.out
        assert "100 reqs" in captured.out

    def test_summary_fail_scenario(self, capsys):
        """Resumo de performance com SLA reprovado."""
        times = [3000.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        _print_performance_summary(2, metrics, 5, sla)
        captured = capsys.readouterr()
        assert "DN5 - Execução 2" in captured.out
        assert "REPROVADO" in captured.out

    def test_summary_shows_all_metrics(self, capsys):
        """Verifica que todos os campos de métricas aparecem."""
        times = [50.0] * 50 + [200.0] * 50
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        _print_performance_summary(1, metrics, 0, sla)
        captured = capsys.readouterr()
        assert "Média:" in captured.out
        assert "Mediana:" in captured.out
        assert "P90:" in captured.out
        assert "P95:" in captured.out
        assert "P99:" in captured.out
        assert "Violações:" in captured.out


# ===========================================================================
# TESTES DO ORQUESTRADOR PRINCIPAL (run_blueprint)
# ===========================================================================


class TestRunBlueprint:
    """Testes para run_blueprint - fluxo completo com mocks."""

    @patch("blueprint_dn4_dn5.generate_json_report")
    @patch("blueprint_dn4_dn5.generate_html_report")
    @patch("blueprint_dn4_dn5.run_dn5_performance")
    @patch("blueprint_dn4_dn5.run_dn4_tests")
    def test_full_blueprint_all_pass(
        self, mock_dn4, mock_dn5, mock_html, mock_json
    ):
        """Blueprint completo com todos os critérios atendidos -> exit 0."""
        mock_html.return_value = "reports/test.html"
        mock_json.return_value = "reports/test.json"

        mock_dn4.return_value = {
            "coverage_percent": 85.0,
            "is_acceptable": True,
            "min_required": 80.0,
            "status": {"alerts": []},
            "details": {},
        }
        mock_dn5.return_value = {
            "total_requests": 100,
            "mean_ms": 100,
            "p95_ms": 150,
            "p99_ms": 200,
            "sla_violations": 0,
            "critical_violations": 0,
            "sla_status": {"all_ok": True, "alerts": []},
        }

        exit_code = run_blueprint()
        assert exit_code == 0
        assert mock_dn4.call_count == EXECUTION_COUNT
        assert mock_dn5.call_count == EXECUTION_COUNT
        mock_html.assert_called_once()
        mock_json.assert_called_once()

    @patch("blueprint_dn4_dn5.generate_json_report")
    @patch("blueprint_dn4_dn5.generate_html_report")
    @patch("blueprint_dn4_dn5.run_dn5_performance")
    @patch("blueprint_dn4_dn5.run_dn4_tests")
    def test_blueprint_fail_low_coverage(
        self, mock_dn4, mock_dn5, mock_html, mock_json
    ):
        """Blueprint com cobertura insuficiente -> exit 1."""
        mock_html.return_value = "reports/test.html"
        mock_json.return_value = "reports/test.json"

        mock_dn4.return_value = {
            "coverage_percent": 50.0,
            "is_acceptable": False,
            "min_required": 80.0,
            "status": {
                "alerts": [
                    "[ALERTA DN4] Cobertura = 50.0% < mínimo exigido 80.0%"
                ]
            },
            "details": {},
        }
        mock_dn5.return_value = {
            "total_requests": 100,
            "mean_ms": 100,
            "p95_ms": 150,
            "p99_ms": 200,
            "sla_violations": 0,
            "critical_violations": 0,
            "sla_status": {"all_ok": True, "alerts": []},
        }

        exit_code = run_blueprint()
        assert exit_code == 1

    @patch("blueprint_dn4_dn5.generate_json_report")
    @patch("blueprint_dn4_dn5.generate_html_report")
    @patch("blueprint_dn4_dn5.run_dn5_performance")
    @patch("blueprint_dn4_dn5.run_dn4_tests")
    def test_blueprint_fail_sla_violated(
        self, mock_dn4, mock_dn5, mock_html, mock_json
    ):
        """Blueprint com SLA violado -> exit 1."""
        mock_html.return_value = "reports/test.html"
        mock_json.return_value = "reports/test.json"

        mock_dn4.return_value = {
            "coverage_percent": 90.0,
            "is_acceptable": True,
            "min_required": 80.0,
            "status": {"alerts": []},
            "details": {},
        }
        mock_dn5.return_value = {
            "total_requests": 100,
            "mean_ms": 3000,
            "p95_ms": 3500,
            "p99_ms": 6000,
            "sla_violations": 80,
            "critical_violations": 10,
            "sla_status": {
                "all_ok": False,
                "alerts": ["[ALERTA DN5] P95 = 3500 ms > SLA 2000 ms"],
            },
        }

        exit_code = run_blueprint()
        assert exit_code == 1

    @patch("blueprint_dn4_dn5.generate_json_report")
    @patch("blueprint_dn4_dn5.generate_html_report")
    @patch("blueprint_dn4_dn5.run_dn5_performance")
    @patch("blueprint_dn4_dn5.run_dn4_tests")
    def test_blueprint_both_fail(
        self, mock_dn4, mock_dn5, mock_html, mock_json
    ):
        """Blueprint com ambos DN4 e DN5 falhando -> exit 1."""
        mock_html.return_value = "reports/test.html"
        mock_json.return_value = "reports/test.json"

        mock_dn4.return_value = {
            "coverage_percent": 40.0,
            "is_acceptable": False,
            "min_required": 80.0,
            "status": {"alerts": ["[ALERTA DN4] Cobertura insuficiente"]},
            "details": {},
        }
        mock_dn5.return_value = {
            "total_requests": 100,
            "mean_ms": 4000,
            "p95_ms": 4500,
            "p99_ms": 7000,
            "sla_violations": 90,
            "critical_violations": 20,
            "sla_status": {
                "all_ok": False,
                "alerts": ["[ALERTA DN5] P95 violado", "[CRITICO DN5] P99 violado"],
            },
        }

        exit_code = run_blueprint()
        assert exit_code == 1
