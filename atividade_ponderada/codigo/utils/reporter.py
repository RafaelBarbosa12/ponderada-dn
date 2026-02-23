"""
reporter.py - Geração de relatórios e sistema de alertas
=========================================================
Gera relatórios HTML unificados para DN4 (cobertura) e DN5 (performance),
incluindo sistema de alertas quando SLAs são violados.

Autor: Grupo 01 - Inteli
"""

import os
import json
import logging
from typing import Optional, List
from datetime import datetime

import numpy as np

logger = logging.getLogger("reporter")

# ---------------------------------------------------------------------------
# Diretório padrão para relatórios
# ---------------------------------------------------------------------------
REPORTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "reports"
)


def ensure_reports_dir():
    """Cria o diretório de relatórios se não existir."""
    os.makedirs(REPORTS_DIR, exist_ok=True)


# ===========================================================================
# DN5 - Métricas de Performance
# ===========================================================================

class PerformanceMetrics:
    """Calcula e armazena métricas de performance (SLA / Percentis)."""

    # SLAs do DN5
    SLA_P95_MS = 2000   # 95% das requisições < 2.000 ms
    SLA_P99_MS = 5000   # Nenhuma requisição crítica > 5.000 ms
    SLA_VIOLATION_THRESHOLD = 0.30  # Alerta se >30% violam SLA

    def __init__(self, response_times_ms: List[float]):
        if not response_times_ms:
            raise ValueError("Lista de tempos de resposta não pode ser vazia")
        self.response_times = np.array(response_times_ms)
        self.total_requests = len(response_times_ms)

    @property
    def p50(self) -> float:
        """Mediana (percentil 50)."""
        return float(np.percentile(self.response_times, 50))

    @property
    def p90(self) -> float:
        """Percentil 90."""
        return float(np.percentile(self.response_times, 90))

    @property
    def p95(self) -> float:
        """Percentil 95."""
        return float(np.percentile(self.response_times, 95))

    @property
    def p99(self) -> float:
        """Percentil 99."""
        return float(np.percentile(self.response_times, 99))

    @property
    def mean(self) -> float:
        """Média."""
        return float(np.mean(self.response_times))

    @property
    def std(self) -> float:
        """Desvio padrão."""
        return float(np.std(self.response_times))

    @property
    def min_time(self) -> float:
        """Tempo mínimo."""
        return float(np.min(self.response_times))

    @property
    def max_time(self) -> float:
        """Tempo máximo."""
        return float(np.max(self.response_times))

    @property
    def sla_violations_count(self) -> int:
        """Número de requisições que violaram o SLA P95 (>2000ms)."""
        return int(np.sum(self.response_times > self.SLA_P95_MS))

    @property
    def sla_violation_rate(self) -> float:
        """Proporção de violações de SLA."""
        return self.sla_violations_count / self.total_requests

    @property
    def critical_violations_count(self) -> int:
        """Número de requisições críticas (>5000ms)."""
        return int(np.sum(self.response_times > self.SLA_P99_MS))

    def check_sla(self) -> dict:
        """
        Verifica conformidade com todos os SLAs do DN5.

        Retorna um dicionário com status de cada critério e alertas.
        """
        alerts = []

        p95_ok = self.p95 <= self.SLA_P95_MS
        p99_ok = self.p99 <= self.SLA_P99_MS
        critical_ok = self.critical_violations_count == 0
        violation_rate_ok = self.sla_violation_rate <= self.SLA_VIOLATION_THRESHOLD

        if not p95_ok:
            alerts.append(
                f"[ALERTA DN5] P95 = {self.p95:.0f} ms > SLA {self.SLA_P95_MS} ms"
            )
        if not p99_ok:
            alerts.append(
                f"[ALERTA DN5] P99 = {self.p99:.0f} ms > SLA {self.SLA_P99_MS} ms"
            )
        if not critical_ok:
            alerts.append(
                f"[CRITICO DN5] {self.critical_violations_count} requisições "
                f"> {self.SLA_P99_MS} ms"
            )
        if not violation_rate_ok:
            alerts.append(
                f"[ALERTA DN5] {self.sla_violation_rate:.1%} das requisições "
                f"violam SLA (limiar: {self.SLA_VIOLATION_THRESHOLD:.0%})"
            )

        return {
            "p95_ok": p95_ok,
            "p99_ok": p99_ok,
            "critical_ok": critical_ok,
            "violation_rate_ok": violation_rate_ok,
            "all_ok": all([p95_ok, p99_ok, critical_ok, violation_rate_ok]),
            "alerts": alerts,
        }

    def to_dict(self) -> dict:
        """Serializa as métricas para inclusão em relatórios."""
        sla = self.check_sla()
        return {
            "total_requests": self.total_requests,
            "mean_ms": round(self.mean, 2),
            "std_ms": round(self.std, 2),
            "min_ms": round(self.min_time, 2),
            "max_ms": round(self.max_time, 2),
            "p50_ms": round(self.p50, 2),
            "p90_ms": round(self.p90, 2),
            "p95_ms": round(self.p95, 2),
            "p99_ms": round(self.p99, 2),
            "sla_violations": self.sla_violations_count,
            "sla_violation_rate": round(self.sla_violation_rate, 4),
            "critical_violations": self.critical_violations_count,
            "sla_status": sla,
        }


# ===========================================================================
# DN4 - Métricas de Cobertura
# ===========================================================================

class CoverageMetrics:
    """Armazena e avalia métricas de cobertura de código (DN4)."""

    MIN_COVERAGE = 80.0  # Cobertura mínima aceitável (%)

    def __init__(self, coverage_percent: float, details: Optional[dict] = None):
        self.coverage_percent = coverage_percent
        self.details = details or {}

    @property
    def is_acceptable(self) -> bool:
        """Verifica se a cobertura atinge o mínimo exigido."""
        return self.coverage_percent >= self.MIN_COVERAGE

    def check_coverage(self) -> dict:
        """Verifica critérios de cobertura do DN4."""
        alerts = []
        if not self.is_acceptable:
            alerts.append(
                f"[ALERTA DN4] Cobertura = {self.coverage_percent:.1f}% "
                f"< mínimo exigido {self.MIN_COVERAGE}%"
            )

        return {
            "coverage_percent": round(self.coverage_percent, 2),
            "min_required": self.MIN_COVERAGE,
            "is_acceptable": self.is_acceptable,
            "alerts": alerts,
        }

    def to_dict(self) -> dict:
        """Serializa as métricas para inclusão em relatórios."""
        return {
            "coverage_percent": round(self.coverage_percent, 2),
            "min_required": self.MIN_COVERAGE,
            "is_acceptable": self.is_acceptable,
            "details": self.details,
            "status": self.check_coverage(),
        }


# ===========================================================================
# Geração de Relatório HTML Unificado
# ===========================================================================

def generate_html_report(
    dn4_results: List[dict],
    dn5_results: List[dict],
    execution_count: int = 3,
) -> str:
    """
    Gera um relatório HTML unificado com os resultados de DN4 e DN5.

    Args:
        dn4_results: Lista de dicts com resultados de cobertura por execução.
        dn5_results: Lista de dicts com métricas de performance por execução.
        execution_count: Número de execuções realizadas.

    Returns:
        Caminho do arquivo HTML gerado.
    """
    ensure_reports_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(REPORTS_DIR, f"blueprint_report_{timestamp}.html")

    # Coleta de alertas
    all_alerts = []
    for r in dn4_results:
        all_alerts.extend(r.get("status", {}).get("alerts", []))
    for r in dn5_results:
        all_alerts.extend(r.get("sla_status", {}).get("alerts", []))

    alert_class = "alert-danger" if all_alerts else "alert-success"
    alert_text = (
        "<br>".join(all_alerts) if all_alerts else "Todos os SLAs atendidos."
    )

    # Monta tabelas DN5
    dn5_rows = ""
    for i, m in enumerate(dn5_results, 1):
        status = "PASS" if m.get("sla_status", {}).get("all_ok") else "FAIL"
        badge = "badge-success" if status == "PASS" else "badge-danger"
        dn5_rows += f"""
        <tr>
            <td>{i}</td>
            <td>{m.get('total_requests', 'N/A')}</td>
            <td>{m.get('mean_ms', 'N/A')}</td>
            <td>{m.get('p50_ms', 'N/A')}</td>
            <td>{m.get('p90_ms', 'N/A')}</td>
            <td>{m.get('p95_ms', 'N/A')}</td>
            <td>{m.get('p99_ms', 'N/A')}</td>
            <td>{m.get('sla_violations', 'N/A')}</td>
            <td>{m.get('critical_violations', 'N/A')}</td>
            <td><span class="badge {badge}">{status}</span></td>
        </tr>"""

    # Monta tabelas DN4
    dn4_rows = ""
    for i, c in enumerate(dn4_results, 1):
        cov = c.get("coverage_percent", "N/A")
        ok = c.get("is_acceptable", False)
        badge = "badge-success" if ok else "badge-danger"
        status = "PASS" if ok else "FAIL"
        dn4_rows += f"""
        <tr>
            <td>{i}</td>
            <td>{cov}%</td>
            <td>{c.get('min_required', 80)}%</td>
            <td><span class="badge {badge}">{status}</span></td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Blueprint DN4/DN5 - Relatório de Aferição</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
               background: #f5f7fa; color: #333; padding: 20px; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        h1 {{ color: #2c3e50; margin-bottom: 5px; }}
        h2 {{ color: #34495e; margin: 25px 0 10px; border-bottom: 2px solid #3498db;
              padding-bottom: 5px; }}
        .meta {{ color: #7f8c8d; font-size: 0.9em; margin-bottom: 20px; }}
        .alert {{ padding: 15px; border-radius: 6px; margin: 15px 0;
                  font-weight: 500; }}
        .alert-success {{ background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }}
        .alert-danger {{ background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }}
        table {{ width: 100%; border-collapse: collapse; margin: 10px 0 20px;
                 background: #fff; border-radius: 6px; overflow: hidden;
                 box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        th {{ background: #3498db; color: #fff; padding: 12px 10px;
              text-align: left; font-size: 0.85em; }}
        td {{ padding: 10px; border-bottom: 1px solid #ecf0f1;
              font-size: 0.9em; }}
        tr:hover {{ background: #f8f9fa; }}
        .badge {{ padding: 4px 10px; border-radius: 12px; font-size: 0.8em;
                  font-weight: 600; }}
        .badge-success {{ background: #27ae60; color: #fff; }}
        .badge-danger {{ background: #e74c3c; color: #fff; }}
        .summary-box {{ background: #fff; border-radius: 8px; padding: 20px;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin: 10px 0; }}
        .footer {{ text-align: center; color: #95a5a6; margin-top: 30px;
                   font-size: 0.8em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Blueprint DN4 &amp; DN5 - Relatório de Aferição</h1>
        <p class="meta">
            Gerado em: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")} |
            Execuções: {execution_count} |
            API Version: v1 (staging)
        </p>

        <div class="alert {alert_class}">
            <strong>Status Geral:</strong><br>{alert_text}
        </div>

        <h2>DN4 - Cobertura de Qualidade como Ativo de Software</h2>
        <div class="summary-box">
            <p><strong>Objetivo:</strong> Cobertura de testes TDD &ge; 80%</p>
            <p><strong>Critério:</strong> Testes data-driven, cobertura mínima 80%,
               relatórios versionados</p>
        </div>
        <table>
            <thead>
                <tr>
                    <th>Execução</th>
                    <th>Cobertura</th>
                    <th>Mínimo</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>{dn4_rows}</tbody>
        </table>

        <h2>DN5 - Performance, SLA e Observabilidade</h2>
        <div class="summary-box">
            <p><strong>SLAs:</strong> P95 &le; 2.000 ms | P99 &le; 5.000 ms |
               Nenhuma crítica &gt; 5.000 ms | Alerta se &gt; 30% violam SLA</p>
        </div>
        <table>
            <thead>
                <tr>
                    <th>Exec</th>
                    <th>Reqs</th>
                    <th>Média (ms)</th>
                    <th>P50 (ms)</th>
                    <th>P90 (ms)</th>
                    <th>P95 (ms)</th>
                    <th>P99 (ms)</th>
                    <th>Violações</th>
                    <th>Críticas</th>
                    <th>SLA</th>
                </tr>
            </thead>
            <tbody>{dn5_rows}</tbody>
        </table>

        <div class="footer">
            <p>ASIS TaxTech &mdash; Blueprint de Aferição DN4/DN5 &mdash;
               Grupo 01 &mdash; Inteli 2025</p>
        </div>
    </div>
</body>
</html>"""

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info("Relatório HTML gerado: %s", filepath)
    return filepath


# ===========================================================================
# Relatório JSON (para CI/CD e versionamento)
# ===========================================================================

def generate_json_report(
    dn4_results: List[dict],
    dn5_results: List[dict],
    execution_count: int = 3,
    metadata: Optional[dict] = None,
) -> str:
    """
    Gera relatório JSON para integração com CI/CD.

    Args:
        dn4_results: Resultados de cobertura por execução.
        dn5_results: Métricas de performance por execução.
        execution_count: Número de execuções realizadas.
        metadata: Metadados opcionais (ex: git_hash, git_branch).

    Returns:
        Caminho do arquivo JSON gerado.
    """
    ensure_reports_dir()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(REPORTS_DIR, f"blueprint_report_{timestamp}.json")

    report = {
        "timestamp": datetime.now().isoformat(),
        "api_version": "v1",
        "environment": "staging",
        "execution_count": execution_count,
        "metadata": metadata or {},
        "dn4_coverage": dn4_results,
        "dn5_performance": dn5_results,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    logger.info("Relatório JSON gerado: %s", filepath)
    return filepath


# ===========================================================================
# Sistema de Alertas
# ===========================================================================

def emit_alerts(alerts: List[str]) -> None:
    """
    Emite alertas para console (e futuramente para Slack/email).

    Em CI/CD, esses alertas podem ser capturados pelo pipeline para
    notificações automáticas.
    """
    if not alerts:
        logger.info("Nenhum alerta emitido - todos os critérios atendidos.")
        return

    logger.warning("=" * 60)
    logger.warning("  ALERTAS DE AFERIÇÃO DN4/DN5")
    logger.warning("=" * 60)
    for alert in alerts:
        logger.warning("  >> %s", alert)
    logger.warning("=" * 60)
