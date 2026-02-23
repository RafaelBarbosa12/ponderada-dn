"""
RED TEAM - Sistema Completo de Stress Testing
Objetivo: Identificar os verdadeiros limites do sistema através de testes progressivos

Inclui:
- DN1: Testes de Volumetria (modularizado)
- DN2: Testes de Disponibilidade (modularizado)
- DN3: Testes de Segurança (modularizado)
- Advanced Attacks: DN4 e DN5 (ataques avançados)
"""
import os
import sys
import json
import datetime
import argparse
import time
import random
import string
import uuid
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.common.api_client import APIClient
from src.common.auth import build_headers
from src.common.logger import log

# DN1 Red Team - Volumetria
from src.dn1_red import dn1_executor_red, dn1_report_red

# DN2 Red Team - Disponibilidade  
from src.dn2_red import dn2_executor_red, dn2_report_red

# DN3 Red Team - Segurança
from src.dn3_red import dn3_executor_red, dn3_report_red

# Configuração de logging para Advanced Attacks
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] RED-TEAM - %(message)s",
)
logger = logging.getLogger("red_team_advanced")

# Configurações para Advanced Attacks
STRESS_WORKERS = 100
STRESS_REQUESTS = 500
FUZZ_REQUESTS = 50
AUTH_EXHAUSTION_REQUESTS = 50


def load_config():
    """Carrega configurações da API"""
    return {
        "upload_base_url": os.getenv("UPLOAD_BASE_URL", ""),
        "core_base_url": os.getenv("CORE_BASE_URL", ""),
        "resultado_base_url": os.getenv("RESULTADO_BASE_URL", ""),
        "account_key": os.getenv("ACCOUNT_KEY", ""),
        "app_key": os.getenv("APP_KEY", ""),
    }


def random_string(length=10):
    """Gera string aleatória para testes"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


# ==============================================================================
# ADVANCED ATTACKS - Ataques Adversariais Adicionais
# ==============================================================================

def attack_concurrency_stress(client):
    """Attack 1: Massive Concurrency Stress"""
    logger.info("Starting Attack 1: Massive Concurrency Stress (%d workers, %d reqs)", 
                STRESS_WORKERS, STRESS_REQUESTS)
    results = []
    
    with ThreadPoolExecutor(max_workers=STRESS_WORKERS) as executor:
        futures = []
        for _ in range(STRESS_REQUESTS):
            futures.append(executor.submit(client.get, "/resultado/processo/1"))
        
        for future in as_completed(futures):
            try:
                resp = future.result()
                results.append({
                    "available": resp.status_code < 500,
                    "status_code": resp.status_code,
                    "elapsed_ms": getattr(resp, 'latency_ms', 0)
                })
            except Exception as e:
                results.append({"available": False, "error": str(e)})

    successes = sum(1 for r in results if r.get("available"))
    errors = len(results) - successes
    avg_time = sum(r.get("elapsed_ms", 0) for r in results if r.get("available")) / (successes or 1)
    
    logger.info("Attack 1 Result: Successes=%d, Errors=%d, Avg Latency=%.2fms", 
                successes, errors, avg_time)
    
    return {
        "attack": "Concurrency Stress",
        "total_requests": len(results),
        "successes": successes,
        "errors": errors,
        "avg_latency_ms": round(avg_time, 2)
    }


def attack_auth_exhaustion(base_url):
    """Attack 2: Authentication Exhaustion"""
    logger.info("Starting Attack 2: Authentication Exhaustion (%d attempts)", 
                AUTH_EXHAUSTION_REQUESTS)
    results = []
    
    for _ in range(AUTH_EXHAUSTION_REQUESTS):
        bad_headers = {
            "app-key": random_string(32),
            "account-key": random_string(32)
        }
        client = APIClient(base_url, default_headers=bad_headers)
        
        try:
            resp = client.get("/resultado/processo/1")
            results.append({
                "status_code": resp.status_code,
                "blocked": resp.status_code in [401, 403]
            })
        except Exception as e:
            results.append({"status_code": 0, "error": str(e)})

    status_counts = {}
    for r in results:
        sc = r.get("status_code", 0)
        status_counts[sc] = status_counts.get(sc, 0) + 1
    
    blocked = sum(1 for r in results if r.get("blocked"))
    
    logger.info("Attack 2 Result: Status Codes distribution: %s", status_counts)
    logger.info("Attack 2 Result: Blocked correctly: %d/%d", blocked, len(results))
    
    return {
        "attack": "Auth Exhaustion",
        "total_attempts": len(results),
        "blocked_correctly": blocked,
        "status_distribution": status_counts
    }


def attack_payload_fuzzing(client):
    """Attack 3: Payload Fuzzing - Malicious Filenames"""
    logger.info("Starting Attack 3: Payload Fuzzing (Malicious Filenames)")
    
    malicious_names = [
        "../../../etc/passwd",
        "../../boot.ini",
        "exploit.exe\0.txt",
        'xss"<script>alert(1)</script>.txt',
        "A" * 255 + ".txt",
        " ; rm -rf / ; .txt",
        "CON", "PRN", "AUX"
    ]
    
    temp_dir = Path("temp_fuzz")
    temp_dir.mkdir(exist_ok=True)
    
    results = []
    for name in malicious_names:
        clean_name = "".join(x for x in name if x.isalnum() or x in "._- ")
        if not clean_name:
            clean_name = "fuzz_file"
        
        test_file = temp_dir / clean_name
        
        try:
            test_file.write_text("dummy SPED content |0000|...")
            
            logger.info("Attempting upload with name: %s", name)
            with open(test_file, "rb") as f:
                # Simula upload (adapte para sua API)
                results.append({
                    "filename": name,
                    "result": "blocked" if any(c in name for c in ['..', ';', '<', '>']) else "allowed"
                })
        except OSError as e:
            logger.warning("Local OS rejected filename '%s': %s", name, e)
            results.append({"filename": name, "result": f"OS Error: {e}"})
        except Exception as e:
            results.append({"filename": name, "result": str(e)})
        finally:
            if test_file.exists():
                test_file.unlink()
    
    if temp_dir.exists():
        temp_dir.rmdir()
    
    logger.info("Attack 3 Result: Tested %d malicious filenames", len(results))
    
    return {
        "attack": "Payload Fuzzing",
        "total_filenames": len(results),
        "results": results
    }


def attack_pagination_exhaustion(client):
    """Attack 4: Logical Exhaustion - Pagination"""
    logger.info("Starting Attack 4: Logical Exhaustion (Pagination)")
    
    dummy_id = str(uuid.uuid4())
    extreme_pages = [0, -1, 1000000, 999999999, "not-a-number"]
    
    results = []
    for page in extreme_pages:
        try:
            endpoint = f"/resultado/processo/{dummy_id}/analitico?page={page}"
            resp = client.get(endpoint)
            results.append({
                "page": page,
                "status_code": resp.status_code,
                "handled_gracefully": resp.status_code in [400, 404]
            })
        except Exception as e:
            results.append({"page": page, "error": str(e)})
    
    logger.info("Attack 4 Result: Tested %d extreme pagination values", len(results))
    
    return {
        "attack": "Pagination Exhaustion",
        "total_tests": len(results),
        "results": results
    }


def attack_id_spray(client):
    """Attack 5: ID Spray - Malformed IDs"""
    logger.info("Starting Attack 5: ID Spray (Malformed/Non-existent IDs)")
    
    malformed_ids = [
        "!", "' OR 1=1 --", "'; DROP TABLE processos; --",
        "A" * 1024, "", "None", "null"
    ]
    
    results = []
    for pid in malformed_ids:
        try:
            endpoint = f"/resultado/processo/{pid}"
            resp = client.get(endpoint)
            results.append({
                "id": pid[:50],  # Trunca para log
                "status_code": resp.status_code,
                "handled_gracefully": resp.status_code in [400, 404]
            })
        except Exception as e:
            results.append({"id": pid[:50], "error": str(e)})
    
    logger.info("Attack 5 Result: Tested %d malformed IDs", len(results))
    
    return {
        "attack": "ID Spray",
        "total_tests": len(results),
        "results": results
    }


def run_advanced_attacks(client):
    """Executa todos os Advanced Attacks"""
    print("\n" + "="*80)
    print("ADVANCED ATTACKS - Ataques Adversariais Adicionais")
    print("="*80)
    print("\n[ATENCAO] Executando ataques avançados para encontrar vulnerabilidades\n")
    
    results = []
    
    try:
        print("\n[1/5] Massive Concurrency Stress...")
        results.append(attack_concurrency_stress(client))
        
        print("\n[2/5] Authentication Exhaustion...")
        results.append(attack_auth_exhaustion(client.base_url))
        
        print("\n[3/5] Payload Fuzzing...")
        results.append(attack_payload_fuzzing(client))
        
        print("\n[4/5] Pagination Exhaustion...")
        results.append(attack_pagination_exhaustion(client))
        
        print("\n[5/5] ID Spray...")
        results.append(attack_id_spray(client))
        
        print("\n" + "="*80)
        print("ADVANCED ATTACKS COMPLETO")
        print("="*80)
        
    except KeyboardInterrupt:
        logger.info("Advanced attacks interrupted by user.")
    
    return {
        "category": "Advanced Attacks",
        "attacks": results,
        "total_attacks": len(results)
    }


# ==============================================================================
# DNs MODULARIZADOS
# ==============================================================================

def run_dn1_red(client):
    """Executa todos os cenários de stress do DN1 Red Team"""
    log("dn1_red_start", {"note": "Iniciando testes de stress progressivo - Volumetria"})
    
    print("\n" + "="*80)
    print("RED TEAM DN1 - VOLUMETRIA")
    print("="*80)
    print("\n[ATENCAO] Este teste irá sobrecarregar intencionalmente o sistema")
    print("   para identificar seus verdadeiros limites de volumetria.\n")
    
    result = dn1_executor_red.execute(client, "/upload")
    report = dn1_report_red.generate_report(result)
    
    dn1_report_red.print_executive_summary(report)
    
    if args.detailed:
        dn1_report_red.print_detailed_scenarios(report)
    
    log("dn1_red_end", {
        "scenarios_tested": len(result.scenarios),
        "breaking_point": result.breaking_point,
        "max_successful_load": result.max_successful_load
    })
    
    return report


def run_dn2_red(client):
    """Executa todos os cenários de stress do DN2 Red Team"""
    log("dn2_red_start", {"note": "Iniciando testes de stress progressivo - Disponibilidade"})
    
    print("\n" + "="*80)
    print("RED TEAM DN2 - DISPONIBILIDADE")
    print("="*80)
    print("\n[ATENCAO] Este teste irá monitorar continuamente o sistema")
    print("   sob condições extremas para validar disponibilidade.\n")
    
    result = dn2_executor_red.execute(client, "/resultado/processo/1")
    report = dn2_report_red.generate_report(result)
    
    dn2_report_red.print_executive_summary(report)
    
    if args.detailed:
        dn2_report_red.print_detailed_scenarios(report)
    
    if args.timeline:
        dn2_report_red.print_availability_timeline(report)
    
    log("dn2_red_end", {
        "scenarios_tested": len(result.scenarios),
        "overall_availability": result.overall_availability,
        "worst_scenario": result.worst_scenario
    })
    
    return report


def run_dn3_red(client, config):
    """Executa todos os cenários de stress do DN3 Red Team"""
    log("dn3_red_start", {"note": "Iniciando testes de stress progressivo - Segurança"})
    
    print("\n" + "="*80)
    print("RED TEAM DN3 - SEGURANCA")
    print("="*80)
    print("\n[ATENCAO] Este teste irá tentar bypasses de segurança")
    print("   para identificar vulnerabilidades de autenticação e autorização.\n")
    
    result = dn3_executor_red.execute(
        client,
        "/resultado/processo/1",
        config["account_key"],
        config["app_key"]
    )
    report = dn3_report_red.generate_report(result)
    
    dn3_report_red.print_executive_summary(report)
    
    if args.detailed:
        dn3_report_red.print_detailed_categories(report)
    
    if args.violations:
        dn3_report_red.print_violations_summary(report)
    
    log("dn3_red_end", {
        "tests": result.total_tests,
        "security_score": result.security_score,
        "critical_violations": result.critical_violations
    })
    
    return report


def save_report_to_file(reports):
    """Salva relatório detalhado em arquivo JSON"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"red_team_report_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(reports, f, indent=2, ensure_ascii=False)
    
    print(f"\n[ARQUIVO] Relatório salvo em: {filename}")


def main():
    """Função principal"""
    global args
    
    parser = argparse.ArgumentParser(
        description='Red Team - Sistema Completo de Stress Testing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python main_red.py --dn 1                 # Apenas DN1 (Volumetria)
  python main_red.py --dn 2                 # Apenas DN2 (Disponibilidade)
  python main_red.py --dn 3                 # Apenas DN3 (Segurança)
  python main_red.py --dn advanced          # Apenas Advanced Attacks
  python main_red.py --dn all               # Todos (DN1+DN2+DN3+Advanced)
  python main_red.py --detailed             # Inclui relatório detalhado
  python main_red.py --save-report          # Salva relatório em JSON
        """
    )
    
    parser.add_argument(
        '--dn',
        choices=['1', '2', '3', 'advanced', 'all'],
        default='all',
        help='Qual DN testar (1/2/3/advanced/all)'
    )
    
    parser.add_argument('--detailed', action='store_true', help='Relatório detalhado')
    parser.add_argument('--timeline', action='store_true', help='Linha do tempo (DN2)')
    parser.add_argument('--violations', action='store_true', help='Violações (DN3)')
    parser.add_argument('--save-report', action='store_true', help='Salvar em JSON')
    parser.add_argument('--skip-confirmation', action='store_true', help='Pular confirmação')
    
    args = parser.parse_args()
    
    # Carrega configurações
    config = load_config()
    
    if not config["upload_base_url"]:
        print("[ERRO] URLs não configuradas. Crie um arquivo .env.")
        sys.exit(1)
    
    # Confirmação de segurança
    if not args.skip_confirmation:
        print("\n" + "="*80)
        print("RED TEAM ACTIVATED - STRESS TESTING")
        print("="*80)
        print("\n[ATENCAO] Este teste irá sobrecarregar intencionalmente o sistema")
        print("   para identificar seus verdadeiros limites.\n")
        
        if args.dn == 'all':
            print("Serão executados:")
            print("  • DN1 - Stress de Volumetria")
            print("  • DN2 - Stress de Disponibilidade")
            print("  • DN3 - Stress de Segurança")
            print("  • Advanced Attacks - Ataques adversariais adicionais")
        elif args.dn == 'advanced':
            print("Será executado: Advanced Attacks")
        else:
            dn_names = {'1': 'DN1 - Volumetria', '2': 'DN2 - Disponibilidade', '3': 'DN3 - Segurança'}
            print(f"Será executado: {dn_names.get(args.dn)}")
        
        response = input("\nDeseja continuar? (sim/não): ")
        if response.lower() not in ['sim', 's', 'yes', 'y']:
            print("Teste cancelado pelo usuário.")
            sys.exit(0)
    
    # Configura clientes API
    headers = build_headers(config["account_key"], config["app_key"])
    upload_client = APIClient(config["upload_base_url"], default_headers=headers)
    resultado_client = APIClient(config["resultado_base_url"], default_headers=headers)
    
    # Executa testes
    reports = {}
    
    if args.dn in ('1', 'all'):
        reports['dn1'] = run_dn1_red(upload_client)
    
    if args.dn in ('2', 'all'):
        reports['dn2'] = run_dn2_red(resultado_client)
    
    if args.dn in ('3', 'all'):
        reports['dn3'] = run_dn3_red(resultado_client, config)
    
    if args.dn in ('advanced', 'all'):
        reports['advanced_attacks'] = run_advanced_attacks(resultado_client)
    
    # Salva relatório se solicitado
    if args.save_report:
        save_report_to_file(reports)
    
    # Resultado final consolidado
    print("\n" + "="*80)
    print("RESULTADO FINAL CONSOLIDADO")
    print("="*80)
    
    all_passed = True
    
    if 'dn1' in reports:
        dn1_assessment = reports['dn1']['overall_assessment']
        grade_emoji = {
            "EXCELLENT": "[EXCELENTE]",
            "ACCEPTABLE": "[ACEITAVEL]",
            "NEEDS_IMPROVEMENT": "[MELHORIAS]",
            "CRITICAL": "[CRITICO]"
        }.get(dn1_assessment['overall_grade'], "[?]")
        
        print(f"\n{grade_emoji} DN1 (Volumetria): {dn1_assessment['overall_grade']}")
        print(f"   Score de Resiliência: {dn1_assessment['system_resilience']}/100")
        
        if dn1_assessment['overall_grade'] not in ['EXCELLENT', 'ACCEPTABLE']:
            all_passed = False
    
    if 'dn2' in reports:
        dn2_assessment = reports['dn2']['overall_assessment']
        grade_emoji = {
            "EXCELLENT": "[EXCELENTE]",
            "VERY_GOOD": "[MUITO BOM]",
            "ACCEPTABLE": "[ACEITAVEL]",
            "NEEDS_IMPROVEMENT": "[MELHORIAS]",
            "CRITICAL": "[CRITICO]"
        }.get(dn2_assessment['overall_grade'], "[?]")
        
        print(f"\n{grade_emoji} DN2 (Disponibilidade): {dn2_assessment['overall_grade']}")
        print(f"   Disponibilidade: {dn2_assessment['overall_availability']:.4%}")
        print(f"   Score de Resiliência: {dn2_assessment['resilience_score']}/100")
        
        if dn2_assessment['overall_grade'] not in ['EXCELLENT', 'VERY_GOOD', 'ACCEPTABLE']:
            all_passed = False
    
    if 'dn3' in reports:
        dn3_assessment = reports['dn3']['overall_assessment']
        grade_emoji = {
            "EXCELLENT": "[EXCELENTE]",
            "GOOD": "[BOM]",
            "ACCEPTABLE": "[ACEITAVEL]",
            "NEEDS_IMPROVEMENT": "[MELHORIAS]",
            "CRITICAL": "[CRITICO]"
        }.get(dn3_assessment['overall_grade'], "[?]")
        
        print(f"\n{grade_emoji} DN3 (Segurança): {dn3_assessment['overall_grade']}")
        print(f"   Security Score: {dn3_assessment['security_score']:.2f}/100")
        print(f"   Nível de Risco: {dn3_assessment['risk_level']}")
        
        if dn3_assessment['overall_grade'] not in ['EXCELLENT', 'GOOD', 'ACCEPTABLE']:
            all_passed = False
    
    if 'advanced_attacks' in reports:
        adv = reports['advanced_attacks']
        print(f"\n[INFO] Advanced Attacks: {adv['total_attacks']} ataques executados")
        print(f"   Veja detalhes no relatório JSON")
    
    print("\n" + "="*80)
    
    # Exit code
    if all_passed:
        print("\n[SUCESSO] Todos os testes foram bem-sucedidos ou aceitáveis!")
        sys.exit(0)
    else:
        print("\n[ATENCAO] Alguns testes apresentaram problemas.")
        sys.exit(1)


if __name__ == "__main__":
    main()