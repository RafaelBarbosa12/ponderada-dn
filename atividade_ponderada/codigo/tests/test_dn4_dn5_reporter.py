"""
test_reporter.py - Testes unitários para o módulo de relatórios
================================================================
Testa geração de relatórios HTML/JSON, sistema de alertas e
funções auxiliares do reporter.py.

Autor: Grupo 01 - Inteli
"""

import os
import sys
import json
import logging
import pytest
from unittest.mock import patch

# Adiciona diretório src/ ao path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from utils.reporter import (
    PerformanceMetrics,
    CoverageMetrics,
    generate_html_report,
    generate_json_report,
    emit_alerts,
    ensure_reports_dir,
    REPORTS_DIR,
)


# ===========================================================================
# TESTES DE GERAÇÃO DE RELATÓRIO HTML
# ===========================================================================


class TestGenerateHtmlReport:
    """Testes para generate_html_report."""

    def test_generates_html_file(self, tmp_path):
        """Verifica que o relatório HTML é gerado como arquivo."""
        dn4 = [
            {
                "coverage_percent": 85.0,
                "is_acceptable": True,
                "min_required": 80.0,
                "status": {"alerts": []},
            }
        ]
        dn5 = [
            {
                "total_requests": 100,
                "mean_ms": 100,
                "p50_ms": 95,
                "p90_ms": 110,
                "p95_ms": 120,
                "p99_ms": 150,
                "sla_violations": 0,
                "critical_violations": 0,
                "sla_status": {"all_ok": True, "alerts": []},
            }
        ]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 1)

        assert os.path.exists(path)
        assert path.endswith(".html")

    def test_html_contains_project_info(self, tmp_path):
        """Verifica que o HTML contém informações do projeto."""
        dn4 = [
            {
                "coverage_percent": 90.0,
                "is_acceptable": True,
                "min_required": 80.0,
                "status": {"alerts": []},
            }
        ]
        dn5 = [
            {
                "total_requests": 100,
                "mean_ms": 80,
                "p50_ms": 75,
                "p90_ms": 100,
                "p95_ms": 110,
                "p99_ms": 130,
                "sla_violations": 0,
                "critical_violations": 0,
                "sla_status": {"all_ok": True, "alerts": []},
            }
        ]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 1)

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "Blueprint DN4" in content
        assert "90.0%" in content
        assert "alert-success" in content
        assert "PASS" in content

    def test_html_with_alerts_shows_danger(self, tmp_path):
        """Verifica que alertas aparecem com estilo danger."""
        dn4 = [
            {
                "coverage_percent": 50.0,
                "is_acceptable": False,
                "min_required": 80.0,
                "status": {"alerts": ["[ALERTA DN4] Cobertura insuficiente"]},
            }
        ]
        dn5 = [
            {
                "total_requests": 100,
                "mean_ms": 3000,
                "p50_ms": 2500,
                "p90_ms": 3500,
                "p95_ms": 4000,
                "p99_ms": 5500,
                "sla_violations": 40,
                "critical_violations": 5,
                "sla_status": {
                    "all_ok": False,
                    "alerts": ["[ALERTA DN5] P95 = 4000 ms > SLA 2000 ms"],
                },
            }
        ]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 1)

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "alert-danger" in content
        assert "FAIL" in content
        assert "ALERTA DN4" in content

    def test_html_multiple_executions(self, tmp_path):
        """Verifica relatório com múltiplas execuções."""
        dn4 = [
            {"coverage_percent": 80.0, "is_acceptable": True, "min_required": 80.0, "status": {"alerts": []}},
            {"coverage_percent": 82.0, "is_acceptable": True, "min_required": 80.0, "status": {"alerts": []}},
            {"coverage_percent": 81.0, "is_acceptable": True, "min_required": 80.0, "status": {"alerts": []}},
        ]
        dn5 = [
            {"total_requests": 100, "mean_ms": 100, "p50_ms": 90, "p90_ms": 120, "p95_ms": 130, "p99_ms": 150, "sla_violations": 0, "critical_violations": 0, "sla_status": {"all_ok": True, "alerts": []}},
            {"total_requests": 100, "mean_ms": 110, "p50_ms": 95, "p90_ms": 130, "p95_ms": 140, "p99_ms": 160, "sla_violations": 0, "critical_violations": 0, "sla_status": {"all_ok": True, "alerts": []}},
            {"total_requests": 100, "mean_ms": 105, "p50_ms": 92, "p90_ms": 125, "p95_ms": 135, "p99_ms": 155, "sla_violations": 0, "critical_violations": 0, "sla_status": {"all_ok": True, "alerts": []}},
        ]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 3)

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        # Deve ter 3 linhas de dados em cada tabela
        assert "80.0%" in content
        assert "82.0%" in content
        assert "81.0%" in content


# ===========================================================================
# TESTES DE GERAÇÃO DE RELATÓRIO JSON
# ===========================================================================


class TestGenerateJsonReport:
    """Testes para generate_json_report."""

    def test_generates_valid_json_file(self, tmp_path):
        """Verifica que o JSON gerado é válido e contém campos esperados."""
        dn4 = [{"coverage_percent": 85.0}]
        dn5 = [{"p95_ms": 100}]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_json_report(dn4, dn5, 1)

        assert os.path.exists(path)
        assert path.endswith(".json")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["api_version"] == "v1"
        assert data["environment"] == "staging"
        assert data["execution_count"] == 1
        assert len(data["dn4_coverage"]) == 1
        assert len(data["dn5_performance"]) == 1

    def test_json_with_metadata(self, tmp_path):
        """Verifica que o JSON inclui metadados opcionais."""
        dn4 = [{"coverage_percent": 90.0}]
        dn5 = [{"p95_ms": 120}]
        metadata = {"git_hash": "abc1234", "git_branch": "main"}

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_json_report(dn4, dn5, 3, metadata=metadata)

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["metadata"]["git_hash"] == "abc1234"
        assert data["metadata"]["git_branch"] == "main"

    def test_json_timestamp_format(self, tmp_path):
        """Verifica formato ISO do timestamp."""
        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_json_report([], [], 1)

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Timestamp deve ser ISO format (ex: 2025-01-01T12:00:00.000000)
        assert "T" in data["timestamp"]

    def test_json_preserves_unicode(self, tmp_path):
        """Verifica que caracteres acentuados são preservados."""
        dn4 = [{"info": "Cobertura de código atinge 85%"}]

        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_json_report(dn4, [], 1)

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "Cobertura de código" in content


# ===========================================================================
# TESTES DO SISTEMA DE ALERTAS
# ===========================================================================


class TestEmitAlerts:
    """Testes para emit_alerts."""

    def test_no_alerts_logs_success(self, caplog):
        """Sem alertas, loga mensagem de sucesso."""
        with caplog.at_level(logging.INFO, logger="reporter"):
            emit_alerts([])
        assert "Nenhum alerta" in caplog.text

    def test_with_alerts_logs_warnings(self, caplog):
        """Com alertas, loga cada alerta como warning."""
        alerts = [
            "[ALERTA DN5] P95 = 2500 ms > SLA 2000 ms",
            "[CRITICO DN5] 3 requisições > 5000 ms",
        ]
        with caplog.at_level(logging.WARNING, logger="reporter"):
            emit_alerts(alerts)
        assert "ALERTAS DE AFERIÇÃO" in caplog.text
        assert "P95 = 2500" in caplog.text
        assert "3 requisições" in caplog.text

    def test_single_alert(self, caplog):
        """Emite um único alerta corretamente."""
        with caplog.at_level(logging.WARNING, logger="reporter"):
            emit_alerts(["[ALERTA DN4] Cobertura baixa"])
        assert "Cobertura baixa" in caplog.text


# ===========================================================================
# TESTES DE FUNÇÕES AUXILIARES
# ===========================================================================


class TestEnsureReportsDir:
    """Testes para ensure_reports_dir."""

    def test_creates_new_directory(self, tmp_path):
        """Cria diretório quando não existe."""
        new_dir = str(tmp_path / "new_reports")
        assert not os.path.exists(new_dir)

        with patch("utils.reporter.REPORTS_DIR", new_dir):
            ensure_reports_dir()

        assert os.path.isdir(new_dir)

    def test_no_error_if_directory_exists(self, tmp_path):
        """Não gera erro se diretório já existe."""
        existing = str(tmp_path / "existing")
        os.makedirs(existing)

        with patch("utils.reporter.REPORTS_DIR", existing):
            ensure_reports_dir()  # Não deve levantar exceção

        assert os.path.isdir(existing)


# ===========================================================================
# TESTES ADICIONAIS DE PERFORMANCE METRICS (propriedades não cobertas)
# ===========================================================================


class TestPerformanceMetricsExtended:
    """Testes adicionais para PerformanceMetrics - propriedades auxiliares."""

    def test_std_deviation(self):
        """Verifica cálculo do desvio padrão."""
        times = [100.0] * 100  # Todos iguais -> std = 0
        metrics = PerformanceMetrics(times)
        assert metrics.std == 0.0

    def test_std_deviation_with_variance(self):
        """Verifica desvio padrão com variância."""
        times = [100.0] * 50 + [200.0] * 50
        metrics = PerformanceMetrics(times)
        assert metrics.std > 0

    def test_p90_calculation(self):
        """Verifica cálculo do P90."""
        times = list(range(1, 101))
        metrics = PerformanceMetrics(times)
        assert metrics.p90 == pytest.approx(90.1, abs=1)

    def test_min_max_times(self):
        """Verifica tempos mínimo e máximo."""
        times = [50.0, 100.0, 200.0, 500.0, 1000.0]
        metrics = PerformanceMetrics(times)
        assert metrics.min_time == 50.0
        assert metrics.max_time == 1000.0

    def test_sla_p99_violation(self):
        """Verifica detecção de violação P99."""
        times = [100.0] * 98 + [6000.0] * 2  # P99 > 5000
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["p99_ok"] is False

    def test_all_sla_checks_pass(self):
        """Verifica que todas as checks de SLA passam."""
        times = [50.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["p95_ok"] is True
        assert sla["p99_ok"] is True
        assert sla["critical_ok"] is True
        assert sla["violation_rate_ok"] is True
        assert sla["all_ok"] is True
        assert len(sla["alerts"]) == 0
