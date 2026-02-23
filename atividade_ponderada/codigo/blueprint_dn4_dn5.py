#!/usr/bin/env python3
"""
blueprint_dn4_dn5.py - Script Principal de Aferição DN4 e DN5
==============================================================
Blueprint Code para aferição de regras de negócio dos direcionadores:

  DN4 - Cobertura de Qualidade como Ativo de Software
    - Executa testes TDD com pytest
    - Mede cobertura de código com pytest-cov
    - Exige cobertura mínima de 80%
    - Gera relatórios versionados

  DN5 - Performance, SLA e Observabilidade
    - Simula carga com 100 requisições
    - Calcula percentis P50, P90, P95, P99
    - Verifica SLAs: P95 <= 2000ms, P99 <= 5000ms
    - Alerta se >30% das requisições violam SLA

Uso:
    python blueprint_dn4_dn5.py

    O script executa a aferição 3 vezes, verifica retornos,
    emite alertas e gera relatórios HTML e JSON unificados.

Variáveis de ambiente (carregadas do .env):
    UPLOAD_BASE_URL    - URL base do serviço de upload
    CORE_BASE_URL      - URL base do serviço core
    RESULTADO_BASE_URL - URL base do serviço de resultados
    APP_KEY            - Chave app-key para autenticação
    ACCOUNT_KEY        - Chave account-key para autenticação

Autor: Grupo 01 - Inteli
Versão: 1.0.0
API: ASIS TaxTech v1 (staging)
"""

import os
import sys
import time
import json
import subprocess
import logging
import re
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
from dotenv import load_dotenv

# Carrega variáveis do .env antes de qualquer import interno
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Adiciona diretório src/ ao path para imports de utils
sys.path.insert(0, os.path.dirname(__file__))

from utils.api_client import AsisApiClient, API_VERSION, BASE_URL_UPLOAD, BASE_URL_CORE, BASE_URL_RESULTADO
from utils.reporter import (
    PerformanceMetrics,
    CoverageMetrics,
    generate_html_report,
    generate_json_report,
    emit_alerts,
)

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("blueprint")

# Configurações do blueprint
EXECUTION_COUNT = 3           # Número de execuções da aferição
LOAD_TEST_REQUESTS = 100      # Requisições por teste de carga (DN5)
MIN_COVERAGE = 80.0           # Cobertura mínima exigida (DN4)
# PROJECT_ROOT aponta para a raiz do repositório (pai de src/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
SPED_SAMPLE = os.path.join(DATA_DIR, "SPED-EFD.txt")


def print_banner():
    """Exibe banner inicial do blueprint."""
    print("\n" + "=" * 70)
    print("  BLUEPRINT DN4 & DN5 - AFERIÇÃO DE REGRAS DE NEGÓCIO")
    print("  ASIS TaxTech - API v1 (staging)")
    print(f"  Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"  Execuções programadas: {EXECUTION_COUNT}")
    print("=" * 70 + "\n")


# ===========================================================================
# DN4 - COBERTURA DE QUALIDADE
# ===========================================================================

def run_dn4_tests(execution_num: int) -> dict:
    """
    Executa testes TDD com pytest e mede cobertura de código.

    Args:
        execution_num: Número da execução atual (1, 2, 3...).

    Returns:
        Dicionário com métricas de cobertura e status.
    """
    logger.info(
        "DN4 - Execução %d/%d: Rodando testes com cobertura...",
        execution_num,
        EXECUTION_COUNT,
    )

    # Comando pytest com cobertura
    cmd = [
        sys.executable, "-m", "pytest",
        "tests/test_dn4_dn5_api.py",
        "--cov=src",
        "--cov-report=term-missing",
        "--cov-report=html:reports/htmlcov",
        "--tb=short",
        "-q",
        "--timeout=60",
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=PROJECT_ROOT,
            timeout=300,  # 5 minutos máximo
        )

        # Parse da cobertura do output do pytest-cov
        coverage_percent = _parse_coverage(result.stdout + result.stderr)
        tests_passed = "passed" in result.stdout or "passed" in result.stderr
        tests_failed = "failed" in result.stdout or "failed" in result.stderr

        # Conta testes
        test_count = _parse_test_count(result.stdout + result.stderr)

        metrics = CoverageMetrics(
            coverage_percent=coverage_percent,
            details={
                "execution": execution_num,
                "tests_total": test_count.get("total", 0),
                "tests_passed": test_count.get("passed", 0),
                "tests_failed": test_count.get("failed", 0),
                "tests_skipped": test_count.get("skipped", 0),
                "exit_code": result.returncode,
            },
        )

        result_dict = metrics.to_dict()

        # Log
        logger.info(
            "DN4 Execução %d: Cobertura = %.1f%% | Testes: %d total | Status: %s",
            execution_num,
            coverage_percent,
            test_count.get("total", 0),
            "PASS" if metrics.is_acceptable else "FAIL",
        )

        # Exibe alertas se houver
        check = metrics.check_coverage()
        if check["alerts"]:
            for alert in check["alerts"]:
                logger.warning(alert)

        return result_dict

    except subprocess.TimeoutExpired:
        logger.error("DN4 Execução %d: Timeout ao executar testes", execution_num)
        return CoverageMetrics(0.0, {"error": "timeout"}).to_dict()
    except Exception as e:
        logger.error("DN4 Execução %d: Erro - %s", execution_num, e)
        return CoverageMetrics(0.0, {"error": str(e)}).to_dict()


def _parse_coverage(output: str) -> float:
    """
    Extrai percentual de cobertura do output do pytest-cov.

    Procura por linhas como "TOTAL    500    100    80%"
    """
    # Padrão: linha TOTAL com percentual
    match = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", output)
    if match:
        return float(match.group(1))

    # Padrão alternativo: "X% " no final
    match = re.search(r"(\d+(?:\.\d+)?)%\s*$", output, re.MULTILINE)
    if match:
        return float(match.group(1))

    logger.warning("Não foi possível extrair cobertura do output")
    return 0.0


def _parse_test_count(output: str) -> dict:
    """Extrai contagem de testes do output do pytest."""
    counts = {"total": 0, "passed": 0, "failed": 0, "skipped": 0}

    # Padrão: "X passed, Y failed, Z skipped"
    passed = re.search(r"(\d+)\s+passed", output)
    failed = re.search(r"(\d+)\s+failed", output)
    skipped = re.search(r"(\d+)\s+skipped", output)

    if passed:
        counts["passed"] = int(passed.group(1))
    if failed:
        counts["failed"] = int(failed.group(1))
    if skipped:
        counts["skipped"] = int(skipped.group(1))

    counts["total"] = counts["passed"] + counts["failed"] + counts["skipped"]
    return counts


# ===========================================================================
# DN5 - PERFORMANCE, SLA E OBSERVABILIDADE
# ===========================================================================

# Número de workers paralelos para o teste de carga
DN5_MAX_WORKERS = 10


def _single_health_check(client):
    """
    Executa um health-check individual para teste de carga paralelo.

    Args:
        client: Instância do AsisApiClient.

    Returns:
        Dicionário com resultado ou erro.
    """
    try:
        result = client.health_check()
        return {
            "ok": True,
            "elapsed_ms": result["elapsed_ms"],
            "status_code": result["status_code"],
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run_dn5_performance(execution_num: int) -> dict:
    """
    Executa teste de carga PARALELO e verifica SLAs de performance.

    Utiliza ThreadPoolExecutor para simular volumetria real,
    com DN5_MAX_WORKERS threads concorrentes enviando
    LOAD_TEST_REQUESTS requisições ao endpoint de upload.

    Calcula percentis P50, P90, P95, P99 e verifica SLAs.

    Args:
        execution_num: Número da execução atual (1, 2, 3...).

    Returns:
        Dicionário com métricas de performance e status dos SLAs.
    """
    logger.info(
        "DN5 - Execução %d/%d: Teste de carga paralelo "
        "(%d requisições, %d workers)...",
        execution_num,
        EXECUTION_COUNT,
        LOAD_TEST_REQUESTS,
        DN5_MAX_WORKERS,
    )

    client = AsisApiClient()
    response_times = []
    errors = 0
    status_codes = {}

    # Executa requisições em paralelo com ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=DN5_MAX_WORKERS) as executor:
        futures = [
            executor.submit(_single_health_check, client)
            for _ in range(LOAD_TEST_REQUESTS)
        ]

        completed = 0
        for future in as_completed(futures):
            completed += 1
            result = future.result()

            if result["ok"]:
                elapsed = result["elapsed_ms"]
                response_times.append(elapsed)

                # Contabiliza status codes
                sc = result["status_code"]
                status_codes[sc] = status_codes.get(sc, 0) + 1
            else:
                errors += 1
                response_times.append(30000.0)  # Penalidade: 30s para erros
                logger.warning(
                    "  DN5 Erro na requisição %d: %s",
                    completed,
                    result.get("error"),
                )

            # Log a cada 25 requisições
            if completed % 25 == 0:
                logger.info(
                    "  DN5 Progresso: %d/%d",
                    completed,
                    LOAD_TEST_REQUESTS,
                )

    # Calcula métricas
    if not response_times:
        logger.error("DN5 Execução %d: Nenhuma resposta obtida", execution_num)
        return {"error": "no_responses", "execution": execution_num}

    metrics = PerformanceMetrics(response_times)
    sla = metrics.check_sla()
    result_dict = metrics.to_dict()
    result_dict["execution"] = execution_num
    result_dict["errors"] = errors
    result_dict["status_codes"] = status_codes

    # Exibe resumo
    _print_performance_summary(execution_num, metrics, errors, sla)

    # Emite alertas
    if sla["alerts"]:
        emit_alerts(sla["alerts"])

    return result_dict


def _print_performance_summary(
    execution_num: int,
    metrics: PerformanceMetrics,
    errors: int,
    sla: dict,
):
    """Exibe resumo formatado do teste de performance."""
    print(f"\n{'─' * 55}")
    print(f"  DN5 - Execução {execution_num} | Carga: {metrics.total_requests} reqs")
    print(f"{'─' * 55}")
    print(f"  Média:     {metrics.mean:>8.0f} ms")
    print(f"  Mediana:   {metrics.p50:>8.0f} ms")
    print(f"  P90:       {metrics.p90:>8.0f} ms")
    print(f"  P95:       {metrics.p95:>8.0f} ms   (SLA: <= 2.000 ms) {'✓' if sla['p95_ok'] else '✗'}")
    print(f"  P99:       {metrics.p99:>8.0f} ms   (SLA: <= 5.000 ms) {'✓' if sla['p99_ok'] else '✗'}")
    print(f"  Min:       {metrics.min_time:>8.0f} ms")
    print(f"  Max:       {metrics.max_time:>8.0f} ms")
    print(f"  Violações: {metrics.sla_violations_count:>8d}     ({metrics.sla_violation_rate:.1%})")
    print(f"  Críticas:  {metrics.critical_violations_count:>8d}     (> 5.000 ms)")
    print(f"  Erros:     {errors:>8d}")
    print(f"  SLA Geral: {'APROVADO' if sla['all_ok'] else 'REPROVADO'}")
    print(f"{'─' * 55}\n")


# ===========================================================================
# VERSIONAMENTO GIT
# ===========================================================================


def _get_git_info() -> dict:
    """
    Obtém informações de versionamento do Git para rastreabilidade.

    Returns:
        Dicionário com git_hash e git_branch, ou 'unknown' se indisponível.
    """
    try:
        git_hash = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        git_branch = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=PROJECT_ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return {"git_hash": git_hash, "git_branch": git_branch}
    except Exception:
        return {"git_hash": "unknown", "git_branch": "unknown"}


# ===========================================================================
# ORQUESTRADOR PRINCIPAL
# ===========================================================================


def run_blueprint():
    """
    Função principal: executa aferição completa de DN4 e DN5.

    Fluxo:
    1. Exibe informações de configuração
    2. Executa DN4 (testes + cobertura) 3 vezes
    3. Executa DN5 (performance + SLA) 3 vezes
    4. Consolida alertas
    5. Gera relatórios HTML e JSON
    """
    print_banner()

    # Informações de ambiente
    logger.info("Ambiente:")
    logger.info("  Python: %s", sys.version.split()[0])
    logger.info("  API Version: %s", API_VERSION)
    logger.info("  Upload URL: %s", BASE_URL_UPLOAD)
    logger.info("  Core URL: %s", BASE_URL_CORE)
    logger.info("  Resultado URL: %s", BASE_URL_RESULTADO)
    logger.info("  Arquivo SPED: %s", SPED_SAMPLE)
    logger.info("  Execuções: %d", EXECUTION_COUNT)
    logger.info("  Carga DN5: %d requisições", LOAD_TEST_REQUESTS)

    # ------------------------------------------------------------------
    # DN4 - Cobertura de Qualidade
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("  FASE 1: DN4 - Cobertura de Qualidade como Ativo de Software")
    print("=" * 70)

    dn4_results = []
    for i in range(1, EXECUTION_COUNT + 1):
        result = run_dn4_tests(i)
        dn4_results.append(result)
        logger.info(
            "DN4 Execução %d concluída | Cobertura: %.1f%%",
            i,
            result.get("coverage_percent", 0),
        )

    # ------------------------------------------------------------------
    # DN5 - Performance e SLA
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("  FASE 2: DN5 - Performance, SLA e Observabilidade")
    print("=" * 70)

    dn5_results = []
    for i in range(1, EXECUTION_COUNT + 1):
        result = run_dn5_performance(i)
        dn5_results.append(result)

    # ------------------------------------------------------------------
    # Consolidação de Alertas
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("  FASE 3: Consolidação e Relatórios")
    print("=" * 70)

    all_alerts = []
    for r in dn4_results:
        all_alerts.extend(r.get("status", {}).get("alerts", []))
    for r in dn5_results:
        all_alerts.extend(r.get("sla_status", {}).get("alerts", []))

    emit_alerts(all_alerts)

    # ------------------------------------------------------------------
    # Geração de Relatórios
    # ------------------------------------------------------------------
    # Versionamento: inclui hash e branch Git nos relatórios
    git_info = _get_git_info()
    logger.info("Git: %s @ %s", git_info["git_hash"], git_info["git_branch"])

    html_path = generate_html_report(dn4_results, dn5_results, EXECUTION_COUNT)
    json_path = generate_json_report(
        dn4_results, dn5_results, EXECUTION_COUNT, metadata=git_info
    )

    # ------------------------------------------------------------------
    # Resumo Final
    # ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print("  RESUMO FINAL DA AFERIÇÃO")
    print("=" * 70)

    # DN4
    avg_coverage = np.mean(
        [r.get("coverage_percent", 0) for r in dn4_results]
    )
    dn4_ok = avg_coverage >= MIN_COVERAGE
    print(f"\n  DN4 - Cobertura Média: {avg_coverage:.1f}% "
          f"(mínimo: {MIN_COVERAGE}%) -> {'APROVADO' if dn4_ok else 'REPROVADO'}")

    # DN5
    dn5_all_ok = all(
        r.get("sla_status", {}).get("all_ok", False) for r in dn5_results
    )
    print(f"  DN5 - SLAs Atendidos: {'SIM' if dn5_all_ok else 'NÃO'}")

    # Relatórios
    print(f"\n  Relatório HTML: {html_path}")
    print(f"  Relatório JSON: {json_path}")
    print(f"  Cobertura HTML: reports/htmlcov/index.html")

    # Alertas
    if all_alerts:
        print(f"\n  ATENÇÃO: {len(all_alerts)} alerta(s) emitido(s)!")
    else:
        print(f"\n  Todos os critérios de aferição foram atendidos.")

    print("\n" + "=" * 70)
    print("  FIM DA AFERIÇÃO")
    print("=" * 70 + "\n")

    # Retorna código de saída baseado nos resultados
    return 0 if (dn4_ok and dn5_all_ok) else 1


# ===========================================================================
# PONTO DE ENTRADA
# ===========================================================================

if __name__ == "__main__":
    try:
        exit_code = run_blueprint()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("Aferição interrompida pelo usuário")
        sys.exit(130)
    except Exception as e:
        logger.error("Erro fatal na aferição: %s", e, exc_info=True)
        sys.exit(1)
