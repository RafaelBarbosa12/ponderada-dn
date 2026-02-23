<Table>
  <tr>
    <td><a href="https://asisprojetos.com.br/"><img src="../img/logo-asis.png" alt="Asis" border="0"></td>
    <td><a href="https://www.inteli.edu.br/"><img src="../img/logo-Inteli.png" alt="Inteli - Instituto de Tecnologia e Liderança" border="0"></a></td>
  </tr>
</table>
---

## Sumário

1. [Mapa dos Business Drivers](#1-mapa-dos-business-drivers)
   - 1.1 [DN4 — Cobertura de Qualidade como Ativo de Software](#11-dn4--cobertura-de-qualidade-como-ativo-de-software)
   - 1.2 [DN5 — Performance, SLA e Observabilidade](#12-dn5--performance-sla-e-observabilidade)
   - 1.3 [Matriz de Rastreabilidade: Regra de Negócio → Teste](#13-matriz-de-rastreabilidade-regra-de-negócio--teste)
2. [Estratégia e Massa de Testes](#2-estratégia-e-massa-de-testes)
   - 2.1 [Estratégia Geral](#21-estratégia-geral)
   - 2.2 [Blue Team — Testes de Validação DN4](#22-blue-team--testes-de-validação-dn4)
   - 2.3 [Blue Team — Testes de Validação DN5](#23-blue-team--testes-de-validação-dn5)
   - 2.4 [Red Team — Testes de Estresse DN4 e DN5](#24-red-team--testes-de-estresse-dn4-e-dn5)
   - 2.5 [Massa de Testes](#25-massa-de-testes)
   - 2.6 [Pipeline CI/CD](#26-pipeline-cicd)
   - 2.7 [Resultados Consolidados](#27-resultados-consolidados)
3. [Codificação como Documentação de Testes](#3-codificação-como-documentação-de-testes)
   - 3.1 [Estrutura dos Arquivos Entregues](#31-estrutura-dos-arquivos-entregues)
   - 3.2 [Módulo de Métricas — reporter.py](#32-módulo-de-métricas--reporterpy)
   - 3.3 [Testes Blue Team — DN4 (Cobertura)](#33-testes-blue-team--dn4-cobertura)
   - 3.4 [Testes Blue Team — DN5 (Performance)](#34-testes-blue-team--dn5-performance)
   - 3.5 [Testes Red Team — Vetores de Ataque](#35-testes-red-team--vetores-de-ataque)
   - 3.6 [Orquestrador Blueprint](#36-orquestrador-blueprint)
   - 3.7 [Pipeline CI/CD — test.yml](#37-pipeline-cicd--testyml)
   - 3.8 [Relatórios Gerados](#38-relatórios-gerados)

---

## Estrutura dos Arquivos Entregues

Todos os arquivos de código referenciados neste documento estão incluídos na pasta `codigo/` desta entrega:

```
atividade_ponderada/
├── entrega_dn4_dn5.md              ← Este documento
└── codigo/
    ├── blueprint_dn4_dn5.py        ← Orquestrador principal (DN4 + DN5)
    ├── test.yml                     ← Pipeline CI/CD (GitHub Actions)
    ├── tests/
    │   ├── conftest.py              ← Fixtures compartilhadas do pytest
    │   ├── test_dn4_dn5_api.py      ← 60 testes: API, autenticação, SLA, E2E
    │   ├── test_dn4_dn5_blueprint.py← 39 testes: parsing, orquestrador, Git
    │   ├── test_dn4_dn5_reporter.py ← 22 testes: relatórios, alertas, métricas
    │   └── main_red.py              ← Red Team: 5 vetores de ataque
    └── utils/
        ├── api_client.py            ← Cliente HTTP para API ASIS TaxTech
        └── reporter.py              ← Métricas de performance/cobertura + relatórios
```

---

## 1. Mapa dos Business Drivers

Os Business Drivers (Direcionadores de Negócio) representam os fatores estratégicos e operacionais que orientam as decisões do projeto. Esta seção mapeia os dois direcionadores selecionados — DN4 e DN5.

### 1.1 DN4 — Cobertura de Qualidade como Ativo de Software

| Atributo | Descrição |
|----------|-----------|
| **Código** | DN4 |
| **Nome** | Cobertura de Qualidade como Ativo de Software |
| **Categoria** | Qualidade / Manutenibilidade |
| **Prioridade** | Alta |

#### Descrição

Estabelecer a qualidade do software como um ativo estratégico, garantindo manutenibilidade, previsibilidade e evolução segura da plataforma ASIS TaxTech. A qualidade deixa de ser uma preocupação informal e passa a ser **mensurada, versionada e acompanhada** ao longo do ciclo de desenvolvimento.

#### Justificativa de Negócio

Com a evolução contínua da plataforma, a ausência de testes automatizados aumenta o risco de regressões, falhas em produção e dificuldades de manutenção. A ASIS opera com dados fiscais sensíveis (250 TB armazenados, ~300 GB/semana de novos dados), onde uma falha pode significar penalidades legais para seus 4.400+ clientes. Tratar qualidade como ativo significa **medir, acompanhar e versionar** a qualidade do código, garantindo crescimento controlado e seguro.

#### Regras de Negócio

| ID | Regra | Valor |
|----|-------|-------|
| RN-DN4-01 | Implementar testes automatizados baseados em dados (TDD – Test Data Driven) | Obrigatório |
| RN-DN4-02 | Cobertura mínima de código | ≥ 80% |
| RN-DN4-03 | Execução automática na pipeline CI | Em todo push/PR |
| RN-DN4-04 | Relatórios de cobertura versionados | Por commit Git |

#### Critérios de Aceitação

| ID | Critério | Como é Verificado |
|----|----------|-------------------|
| CA-DN4-01 | Execução automática dos testes na pipeline de integração contínua | A pipeline do GitHub Actions executa `pytest` automaticamente a cada push nas branches `main`, `dev` e `feat/*` |
| CA-DN4-02 | Geração de relatórios de cobertura versionados | A pipeline gera artefatos nomeados `reports-{sha}` contendo relatórios HTML e XML de cobertura |
| CA-DN4-03 | Cobertura de código ≥ 80% | O parâmetro `--cov-fail-under=80` no pytest faz o build falhar automaticamente se a cobertura ficar abaixo do limiar |
| CA-DN4-04 | Replicabilidade do modelo de testes | A arquitetura modular com `conftest.py` e fixtures separadas permite reutilização em outros módulos |

---

### 1.2 DN5 — Performance, SLA e Observabilidade

| Atributo | Descrição |
|----------|-----------|
| **Código** | DN5 |
| **Nome** | Performance, SLA e Observabilidade |
| **Categoria** | Performance / Monitoramento |
| **Prioridade** | Alta |

#### Descrição

Garantir desempenho consistente da ASIS API sob carga real, tratando performance e monitoramento contínuo como ativos de software. A observabilidade garante que problemas de desempenho sejam detectados **antes** de impactarem os clientes.

#### Justificativa de Negócio

Mesmo com alta disponibilidade (DN2), um sistema com respostas lentas compromete a experiência do usuário e a eficiência operacional dos clientes. A ASIS processa operações fiscais com prazos legais rígidos — atrasos podem significar penalidades. Sem observabilidade, problemas de performance só são percebidos quando já impactaram o negócio.

#### Regras de Negócio

| ID | Regra | Valor |
|----|-------|-------|
| RN-DN5-01 | Percentil 95 das requisições deve responder em até | ≤ 2.000 ms |
| RN-DN5-02 | Nenhuma requisição crítica pode exceder | ≤ 5.000 ms (P99) |
| RN-DN5-03 | Alerta automático quando taxa de violação exceder | > 30% |
| RN-DN5-04 | Métricas calculadas incluem | P50, P90, P95, P99 |
| RN-DN5-05 | Relatórios de performance versionados | Por commit Git (hash + branch) |

#### Critérios de Aceitação

| ID | Critério | Como é Verificado |
|----|----------|-------------------|
| CA-DN5-01 | Percentil 95 inferior ou igual a 2.000 ms | O método `check_sla()` da classe `PerformanceMetrics` verifica se `p95 <= 2000` e retorna `p95_ok: True/False` |
| CA-DN5-02 | Percentil 99 inferior ou igual a 5.000 ms | O mesmo método verifica se `p99 <= 5000` e retorna `p99_ok: True/False` |
| CA-DN5-03 | Geração automática de alertas em caso de degradação | A função `emit_alerts()` dispara `WARNING` no log quando a taxa de violação ultrapassa 30% |
| CA-DN5-04 | Relatórios com rastreabilidade Git | A função `generate_json_report()` inclui os campos `metadata.git_hash` e `metadata.git_branch` |
| CA-DN5-05 | Carga paralela simula cenário real | O orquestrador executa 100 health-checks com `ThreadPoolExecutor` (10 workers), repetido 3 vezes |

---

### 1.3 Matriz de Rastreabilidade: Regra de Negócio → Teste

A tabela abaixo mapeia cada regra de negócio até o teste que a valida.

#### DN4

| Regra | Critério | Teste que Valida | Como Funciona |
|-------|----------|-----------------|---------------|
| RN-DN4-01: Testes TDD Data-Driven | CA-DN4-04 | `TestDataValidation` (13 testes) | Usa `@pytest.mark.parametrize` para rodar o mesmo teste com 2 arquivos SPED diferentes e 4 blocos obrigatórios, validando que a massa de dados segue o formato esperado |
| RN-DN4-02: Cobertura ≥ 80% | CA-DN4-03 | `TestRunDn4Tests` (6 testes) | Mocka o `subprocess.run` que executa o pytest, simula diferentes outputs de cobertura (40%, 80%, 85%) e verifica se o sistema aceita/rejeita conforme o limiar |
| RN-DN4-02: Cobertura ≥ 80% | CA-DN4-03 | `TestCoverageMetrics` (5 testes) | Instancia a classe `CoverageMetrics` com valores 60%, 70%, 80%, 85%, 90% e verifica as propriedades `is_acceptable` e alertas gerados |
| RN-DN4-03: Execução automática CI | CA-DN4-01 | `test.yml` (pipeline) | O arquivo YAML configura triggers para `push` e `pull_request` nas branches `main`, `dev`, `feat/*` |
| RN-DN4-04: Relatórios versionados | CA-DN4-02 | `TestGenerateHtmlReport` (4 testes) | Gera relatórios HTML em diretório temporário e verifica se o arquivo é criado, se contém informações do projeto e se badges PASS/FAIL aparecem |
| RN-DN4-04: Relatórios versionados | CA-DN4-02 | `TestGenerateJsonReport` (4 testes) | Gera relatórios JSON e verifica campos: `api_version`, `environment`, `execution_count`, `metadata.git_hash` |

#### DN5

| Regra | Critério | Teste que Valida | Como Funciona |
|-------|----------|-----------------|---------------|
| RN-DN5-01: P95 ≤ 2.000 ms | CA-DN5-01 | `TestPerformanceMetrics` (7 testes) | Cria listas de tempos controlados (ex: `[100.0] * 100` para SLA OK, `[3000.0] * 100` para SLA violado) e verifica se `check_sla()` retorna os valores corretos |
| RN-DN5-01: P95 ≤ 2.000 ms | CA-DN5-01 | `TestPerformanceSLA.test_load_simulation_health_check` | Faz 100 requisições reais à API staging, coleta os tempos e verifica que P95 ≤ 2.000 ms |
| RN-DN5-02: P99 ≤ 5.000 ms | CA-DN5-02 | `TestPerformanceMetricsExtended.test_sla_p99_violation` | Cria `[100.0]*98 + [6000.0]*2` (2 requisições críticas) e verifica que `p99_ok` retorna `False` |
| RN-DN5-03: Alerta > 30% | CA-DN5-03 | `TestPerformanceMetrics.test_sla_violation_rate_alert` | Cria `[500.0]*60 + [3000.0]*40` (40% acima do SLA) e verifica que `violation_rate_ok` retorna `False` |
| RN-DN5-03: Alerta > 30% | CA-DN5-03 | `TestEmitAlerts` (3 testes) | Chama `emit_alerts()` com listas vazias e com alertas, verifica se o log contém as mensagens corretas |
| RN-DN5-04: Métricas P50/P90/P95/P99 | — | `TestPerformanceMetrics.test_percentile_calculation` | Cria lista de 1 a 100 e verifica que P50 ≈ 50.5, P95 ≈ 95.05, P99 ≈ 99.01 usando `pytest.approx` |
| RN-DN5-05: Rastreabilidade Git | CA-DN5-04 | `TestGetGitInfo` (4 testes) | Chama `_get_git_info()` e verifica que retorna `git_hash` e `git_branch` válidos; mocka falha de Git para testar fallback |
| RN-DN5-05: Carga paralela | CA-DN5-05 | `TestParallelLoadSimulation` | Dispara 50 health-checks com 10 workers via `ThreadPoolExecutor`, coleta tempos e verifica P95 |
| RN-DN5-05: Carga paralela | CA-DN5-05 | `TestRunDn5Performance` (5 testes) | Mocka o `AsisApiClient` para simular cenários: sucesso total, erros parciais, todos falhando, SLA violado |

---

## 2. Estratégia e Massa de Testes

### 2.1 Estratégia Geral

A estratégia adota o modelo **Blue Team / Red Team**, onde cada time possui um papel complementar:

| Aspecto | Blue Team (Defesa) | Red Team (Ataque) |
|---------|-------------------|-------------------|
| **Objetivo** | Validar que o sistema atende às regras de negócio | Encontrar os limites de ruptura do sistema |
| **Abordagem** | Testes TDD, validação de SLA, cobertura | Stress progressivo, ataques adversariais |
| **Resultado esperado** | PASS/FAIL por critério de aceitação | Ponto de quebra, vulnerabilidades |
| **Ferramentas** | pytest, pytest-cov, pytest-html, NumPy | Scripts customizados, ThreadPoolExecutor, fuzzing |
| **Automatização** | GitHub Actions (CI/CD) | Execução manual com `main_red.py` |

#### Pirâmide de Testes Aplicada

```
         ┌───────────────┐
         │   E2E / Red   │  ← Testes de estresse, ataques adversariais
         │    Team        │     (main_red.py: 5 vetores de ataque)
         ├───────────────┤
         │  Integração   │  ← Testes contra API real (staging)
         │  Blue Team    │     (TestApiEndpoints, TestEndToEndFlow,
         │               │      TestPerformanceSLA)
         ├───────────────┤
         │   Unitários   │  ← Testes com mocks/fixtures isolados
         │   Blue Team   │     (TestParseCoverage, TestRunDn4Tests,
         │               │      TestPerformanceMetrics, TestCoverageMetrics)
         └───────────────┘
```

#### Fluxo de Execução

```
┌─────────────┐     ┌───────────────┐     ┌──────────────┐     ┌────────────────┐
│  Developer   │────▶│ git push/PR   │────▶│ GitHub       │────▶│ pytest         │
│  Code Change │     │               │     │ Actions CI   │     │ + cov + html   │
└─────────────┘     └───────────────┘     └──────────────┘     └────────────────┘
                                                                        │
                                              ┌─────────────────────────┤
                                              ▼                         ▼
                                     ┌────────────────┐     ┌────────────────────┐
                                     │  Cobertura     │     │  Relatórios        │
                                     │  ≥ 80%?        │     │  HTML/JSON/XML     │
                                     │  (fail-under)  │     │  (artefatos)       │
                                     └────────────────┘     └────────────────────┘
                                              │
                                   ┌──────────┴──────────┐
                                   ▼                      ▼
                              ✅ Build OK            ❌ Build FAIL
                              (merge permitido)     (merge bloqueado)
```

---

### 2.2 Blue Team — Testes de Validação DN4

**Objetivo:** Validar que a suíte de testes TDD cobre ≥ 80% do código e que o modelo é replicável.

**Técnicas utilizadas:**

| Técnica | O que é | Como usamos |
|---------|---------|-------------|
| **Data-driven testing** | Rodar o mesmo teste com diferentes entradas | `@pytest.mark.parametrize` com 2 arquivos SPED e 4 blocos obrigatórios |
| **Mocking** | Substituir dependências reais por objetos controlados | `unittest.mock.patch` para isolar subprocess, API e rede |
| **Fixtures** | Objetos reutilizáveis criados uma vez por sessão | `conftest.py` com `api_client`, `sped_filepath`, `sped_files` |
| **Testes de borda** | Validar comportamento nos limites | Cobertura em 80% (exatamente no limiar), 79.9% (abaixo), 80.1% (acima) |

**Como funciona o teste de cobertura — `TestCoverageMetrics`:**

A classe `CoverageMetrics` (no arquivo `codigo/utils/reporter.py`) encapsula a regra RN-DN4-02. Ela recebe um percentual de cobertura e verifica se atinge o mínimo de 80%. Os testes instanciam essa classe com diferentes valores para garantir que o limiar funciona corretamente:

```python
class TestCoverageMetrics:
    def test_coverage_above_threshold(self):
        """Instancia CoverageMetrics com 85%. Espera que is_acceptable = True."""
        metrics = CoverageMetrics(85.0)
        assert metrics.is_acceptable is True

    def test_coverage_below_threshold(self):
        """Instancia com 70%. Espera que is_acceptable = False."""
        metrics = CoverageMetrics(70.0)
        assert metrics.is_acceptable is False

    def test_coverage_at_threshold(self):
        """Instancia com exatamente 80% (limite). Espera que is_acceptable = True."""
        metrics = CoverageMetrics(80.0)
        assert metrics.is_acceptable is True

    def test_coverage_check_alerts(self):
        """Instancia com 60% e chama check_coverage(). 
        Espera que gere pelo menos 1 alerta contendo '[ALERTA DN4]'."""
        metrics = CoverageMetrics(60.0)
        result = metrics.check_coverage()
        assert len(result["alerts"]) > 0
        assert "ALERTA DN4" in result["alerts"][0]

    def test_coverage_serialization(self):
        """Instancia com 90% e detalhes. Verifica que to_dict() retorna
        o percentual, is_acceptable=True e os detalhes fornecidos."""
        metrics = CoverageMetrics(90.0, details={"lines": 500, "covered": 450})
        data = metrics.to_dict()
        assert data["coverage_percent"] == 90.0
        assert data["is_acceptable"] is True
        assert "details" in data
```

**Como funciona o teste do orquestrador DN4 — `TestRunDn4Tests`:**

O orquestrador `blueprint_dn4_dn5.py` executa o pytest via `subprocess.run`. Os testes mockam essa chamada para simular diferentes resultados sem precisar rodar o pytest de verdade:

```python
class TestRunDn4Tests:
    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_successful_run_high_coverage(self, mock_run):
        """Simula o subprocess retornando output com 80% de cobertura e 45 testes.
        O mock substitui o subprocess.run real por um objeto que retorna
        stdout com '45 passed, 1 skipped' e 'TOTAL 720 144 80%'.
        Verifica: cobertura = 80%, is_acceptable = True, testes passed = 45."""
        mock_run.return_value = MagicMock(
            stdout="45 passed, 1 skipped\nTOTAL    720    144    80%",
            stderr="",
            returncode=0,
        )
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 80.0
        assert result["is_acceptable"] is True
        assert result["details"]["tests_passed"] == 45

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_run_with_low_coverage(self, mock_run):
        """Simula subprocess com cobertura de 40% (abaixo do mínimo).
        Verifica: is_acceptable = False e alerta '[ALERTA DN4]' gerado."""
        mock_run.return_value = MagicMock(
            stdout="10 passed\nTOTAL    100    60    40%",
            stderr="",
            returncode=0,
        )
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 40.0
        assert result["is_acceptable"] is False
        assert "ALERTA DN4" in result["status"]["alerts"][0]

    @patch("blueprint_dn4_dn5.subprocess.run")
    def test_timeout_handling(self, mock_run):
        """Simula timeout do subprocess (5 minutos).
        Verifica: retorna cobertura 0% e is_acceptable = False, sem crash."""
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="pytest", timeout=300)
        result = run_dn4_tests(1)
        assert result["coverage_percent"] == 0.0
        assert result["is_acceptable"] is False
```

**Como funciona o teste de parsing — `TestParseCoverage`:**

A função `_parse_coverage()` extrai o percentual de cobertura do output textual do pytest-cov. Os testes validam que ela funciona com diferentes formatos de saída:

```python
class TestParseCoverage:
    def test_parse_standard_total_line(self):
        """O pytest-cov imprime 'TOTAL  500  100  80%'. O parse deve extrair 80.0."""
        output = "Name   Stmts   Miss  Cover\nTOTAL    500    100    80%"
        assert _parse_coverage(output) == 80.0

    def test_parse_no_coverage_returns_zero(self):
        """Se o output não contiver informação de cobertura, retorna 0.0."""
        output = "no coverage info here at all"
        assert _parse_coverage(output) == 0.0

    def test_parse_mixed_output_with_total(self):
        """Output com vários módulos listados. Deve pegar o TOTAL do final."""
        output = (
            "Name                Stmts   Miss  Cover\n"
            "utils/api_client      96     22    77%\n"
            "utils/reporter       132     47    64%\n"
            "TOTAL                720    312    57%\n"
        )
        assert _parse_coverage(output) == 57.0
```

**Como funciona o data-driven testing — `TestDataValidation`:**

Os testes usam `@pytest.mark.parametrize` para rodar a mesma lógica de validação com diferentes arquivos SPED. Isso garante que a massa de dados está íntegra e no formato correto:

```python
class TestDataValidation:
    @pytest.mark.parametrize(
        "filepath",
        [
            os.path.join(DATA_DIR, "SPED-EFD.txt"),
            os.path.join(DATA_DIR, "sped-fiscal.txt"),
        ],
        ids=["SPED-EFD", "sped-fiscal"],
    )
    def test_sped_file_has_valid_structure(self, filepath):
        """Abre cada arquivo SPED e verifica que a primeira linha
        começa com '|' (pipe) e tem pelo menos 3 pipes.
        Isso garante que a massa de teste segue o formato SPED."""
        with open(filepath, "r", encoding="latin-1") as f:
            first_line = f.readline().strip()
        assert first_line.startswith("|")
        assert first_line.count("|") >= 3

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
        """Verifica que o arquivo SPED principal contém os blocos obrigatórios.
        O parametrize documenta quais blocos são obrigatórios e o que cada um significa."""
        with open(SPED_SAMPLE, "r", encoding="latin-1") as f:
            content = f.read()
        assert block_id in content
```

**Suíte completa — 121 testes em 29 classes:**

| Arquivo | Classes | Testes | Cobertura |
|---------|---------|--------|-----------|
| `test_dn4_dn5_api.py` | 13 classes | 60 testes | 89% |
| `test_dn4_dn5_blueprint.py` | 10 classes | 39 testes | 100% |
| `test_dn4_dn5_reporter.py` | 6 classes | 22 testes | 100% |
| **TOTAL** | **29 classes** | **121 testes** | **94%** |

---

### 2.3 Blue Team — Testes de Validação DN5

**Objetivo:** Validar que a API ASIS responde dentro dos SLAs definidos e que alertas são emitidos quando há degradação.

**Como funciona o teste de SLA — `TestPerformanceMetrics`:**

A classe `PerformanceMetrics` (em `codigo/utils/reporter.py`) recebe uma lista de tempos de resposta em milissegundos e calcula percentis usando NumPy. O método `check_sla()` verifica se os percentis estão dentro dos limites definidos. Os testes criam listas controladas de tempos para validar cada cenário:

```python
class TestPerformanceMetrics:
    def test_percentile_calculation(self):
        """Cria lista de 1 a 100 ms. Verifica que os percentis são calculados
        corretamente: P50 ≈ 50.5, P95 ≈ 95.05, P99 ≈ 99.01."""
        times = list(range(1, 101))
        metrics = PerformanceMetrics(times)
        assert metrics.p50 == pytest.approx(50.5, abs=1)
        assert metrics.p95 == pytest.approx(95.05, abs=1)
        assert metrics.p99 == pytest.approx(99.01, abs=1)

    def test_sla_pass_scenario(self):
        """100 requisições com 100ms cada. Todos os SLAs devem ser atendidos.
        P95 = 100ms (< 2000ms), P99 = 100ms (< 5000ms), 0 violações."""
        times = [100.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["all_ok"] is True
        assert len(sla["alerts"]) == 0

    def test_sla_fail_p95(self):
        """100 requisições com 3000ms cada. P95 = 3000ms > SLA de 2000ms.
        Verifica que p95_ok = False e que alertas são gerados."""
        times = [3000.0] * 100
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["p95_ok"] is False
        assert len(sla["alerts"]) > 0

    def test_sla_fail_critical(self):
        """95 requisições normais (100ms) + 5 críticas (6000ms).
        Verifica que detecta exatamente 5 violações críticas (> 5000ms)."""
        times = [100.0] * 95 + [6000.0] * 5
        metrics = PerformanceMetrics(times)
        assert metrics.critical_violations_count == 5

    def test_sla_violation_rate_alert(self):
        """60 normais (500ms) + 40 lentas (3000ms) = 40% de violações.
        Como 40% > limiar de 30%, violation_rate_ok deve ser False."""
        times = [500.0] * 60 + [3000.0] * 40
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert sla["violation_rate_ok"] is False
```

**Como funciona o teste de carga real — `TestPerformanceSLA`:**

Este teste roda contra a API staging de verdade. Faz 100 health-checks sequenciais, coleta os tempos e verifica os SLAs:

```python
class TestPerformanceSLA:
    LOAD_TEST_REQUESTS = 100

    def test_load_simulation_health_check(self, api_client):
        """Faz 100 chamadas OPTIONS ao endpoint de upload (health-check).
        Cada chamada é cronometrada. Se uma falha, recebe penalidade de 30s.
        No final, cria PerformanceMetrics com os tempos coletados e verifica:
        - P95 ≤ 2.000 ms
        - P99 ≤ 5.000 ms
        - 0 requisições críticas (> 5.000 ms)"""
        response_times = []
        errors = 0

        for i in range(self.LOAD_TEST_REQUESTS):
            try:
                result = api_client.health_check()
                response_times.append(result["elapsed_ms"])
            except Exception:
                errors += 1
                response_times.append(30000)  # Penalidade para erros

        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()

        assert sla["p95_ok"], f"P95 = {metrics.p95:.0f} ms > SLA 2000 ms"
        assert sla["p99_ok"], f"P99 = {metrics.p99:.0f} ms > SLA 5000 ms"
        assert sla["critical_ok"]
```

**Como funciona o teste de carga paralela — `TestParallelLoadSimulation`:**

Diferente do anterior (sequencial), este teste usa `ThreadPoolExecutor` para simular 10 clientes fazendo requisições ao mesmo tempo:

```python
class TestParallelLoadSimulation:
    def test_parallel_health_check_sla(self, api_client):
        """Dispara 50 health-checks em paralelo com 10 workers.
        Usa ThreadPoolExecutor — 10 threads executam simultaneamente.
        Cada thread chama api_client.health_check() e retorna o tempo.
        Se alguma falha, recebe penalidade de 30s.
        No final verifica que P95 ≤ 2.000 ms."""
        NUM_WORKERS = 10
        NUM_REQUESTS = 50
        response_times = []

        def do_health_check():
            try:
                return api_client.health_check()
            except Exception:
                return None

        with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
            futures = [executor.submit(do_health_check) for _ in range(NUM_REQUESTS)]
            for future in as_completed(futures):
                result = future.result()
                if result and result.get("elapsed_ms"):
                    response_times.append(result["elapsed_ms"])
                else:
                    response_times.append(30000)

        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()
        assert sla["p95_ok"], f"P95 = {metrics.p95:.0f} ms > SLA 2000 ms"
```

**Como funciona o teste de cenários de falha — `TestFailureScenarios`:**

Estes testes simulam condições adversas que podem ocorrer em produção, usando mocks para controlar o comportamento da API:

```python
class TestFailureScenarios:
    @patch.object(AsisApiClient, "health_check")
    def test_simulated_progressive_degradation(self, mock_hc):
        """Simula degradação progressiva: tempos crescem de 100ms a 2080ms.
        Cria 100 tempos onde cada um é 20ms maior que o anterior (100, 120, 140...).
        O mock faz health_check() retornar esses tempos em sequência.
        Verifica que P95 ≈ 1980ms (ainda dentro do SLA de 2000ms)."""
        times = [100 + i * 20 for i in range(100)]
        mock_hc.side_effect = [
            {"available": True, "status_code": 200, "elapsed_ms": float(t)}
            for t in times
        ]
        client = AsisApiClient()
        response_times = [client.health_check()["elapsed_ms"] for _ in range(100)]
        metrics = PerformanceMetrics(response_times)
        sla = metrics.check_sla()
        assert sla["p95_ok"]

    @patch.object(AsisApiClient, "health_check")
    def test_sla_violation_detection(self, mock_hc):
        """40% das requisições demoram 3000ms (> SLA de 2000ms).
        Cria 60 respostas normais (200ms) e 40 lentas (3000ms).
        Verifica que violation_rate_ok = False (40% > limiar de 30%)
        e que alertas são gerados."""
        normal = [{"available": True, "status_code": 200, "elapsed_ms": 200.0}] * 60
        slow = [{"available": True, "status_code": 200, "elapsed_ms": 3000.0}] * 40
        mock_hc.side_effect = normal + slow
        client = AsisApiClient()
        times = [client.health_check()["elapsed_ms"] for _ in range(100)]
        metrics = PerformanceMetrics(times)
        sla = metrics.check_sla()
        assert not sla["violation_rate_ok"]
        assert len(sla["alerts"]) > 0

    @patch.object(AsisApiClient, "health_check")
    def test_intermittent_failures_handling(self, mock_hc):
        """Simula falhas intermitentes: 1 a cada 5 chamadas lança ConnectionError.
        Usa um contador para rastrear o número da chamada.
        Quando n é múltiplo de 5, lança exceção. Caso contrário, retorna 100ms.
        Em 50 chamadas, espera exatamente 10 falhas (50/5 = 10)."""
        call_count = {"n": 0}
        def side_effect():
            call_count["n"] += 1
            if call_count["n"] % 5 == 0:
                raise ConnectionError("Connection reset by peer")
            return {"available": True, "status_code": 200, "elapsed_ms": 100.0}

        mock_hc.side_effect = side_effect
        client = AsisApiClient()
        errors = 0
        for _ in range(50):
            try:
                client.health_check()
            except ConnectionError:
                errors += 1
        assert errors == 10

    @patch.object(AsisApiClient, "health_check")
    def test_critical_violation_with_extreme_latency(self, mock_hc):
        """5 requisições com 8000ms (> 5000ms = crítico).
        Cria 95 normais (100ms) + 5 extremas (8000ms).
        Verifica: critical_violations_count = 5 e critical_ok = False."""
        normal = [{"available": True, "status_code": 200, "elapsed_ms": 100.0}] * 95
        critical = [{"available": True, "status_code": 200, "elapsed_ms": 8000.0}] * 5
        mock_hc.side_effect = normal + critical
        client = AsisApiClient()
        times = [client.health_check()["elapsed_ms"] for _ in range(100)]
        metrics = PerformanceMetrics(times)
        assert metrics.critical_violations_count == 5
        sla = metrics.check_sla()
        assert not sla["critical_ok"]
```

---

### 2.4 Red Team — Testes de Estresse DN4 e DN5

O Red Team executa 5 vetores de ataque para encontrar os verdadeiros limites do sistema. O script está no arquivo `codigo/tests/main_red.py`.

#### Vetor 1 — Concurrency Stress (DN5)

**O que faz:** Dispara 500 requisições simultâneas com 100 workers (threads).
**Como funciona:** Usa `ThreadPoolExecutor` com `max_workers=100`. Cada thread faz um GET no endpoint de resultado. Conta quantas retornam status < 500 (sucesso) e quantas falham.
**Resultado encontrado:** O sistema degradou com 503 Service Unavailable a partir de 100 threads simultâneas.

```python
STRESS_WORKERS = 100
STRESS_REQUESTS = 500

def attack_concurrency_stress(client):
    results = []
    with ThreadPoolExecutor(max_workers=STRESS_WORKERS) as executor:
        futures = [
            executor.submit(client.get, "/resultado/processo/1")
            for _ in range(STRESS_REQUESTS)
        ]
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
    return {
        "attack": "Concurrency Stress",
        "total_requests": len(results),
        "successes": successes,
        "errors": errors,
    }
```

#### Vetor 2 — Auth Exhaustion (DN4)

**O que faz:** Envia 50 requisições com chaves de autenticação aleatórias.
**Como funciona:** Gera strings aleatórias de 32 caracteres para `app-key` e `account-key`. Para cada tentativa, cria um novo `APIClient` com essas chaves falsas e faz uma requisição.
**Resultado encontrado:** Todas as tentativas foram rejeitadas com 401 Unauthorized. Nenhum vazamento de dados.

```python
def attack_auth_exhaustion(base_url):
    results = []
    for _ in range(AUTH_EXHAUSTION_REQUESTS):
        bad_headers = {
            "app-key": random_string(32),      # Chave aleatória
            "account-key": random_string(32)   # Chave aleatória
        }
        client = APIClient(base_url, default_headers=bad_headers)
        try:
            resp = client.get("/resultado/processo/1")
            results.append({
                "status_code": resp.status_code,
                "blocked": resp.status_code in [401, 403]  # Esperado: bloqueado
            })
        except Exception as e:
            results.append({"status_code": 0, "error": str(e)})

    blocked = sum(1 for r in results if r.get("blocked"))
    return {
        "attack": "Auth Exhaustion",
        "total_attempts": len(results),
        "blocked_correctly": blocked,
    }
```

#### Vetor 3 — Payload Fuzzing (DN4)

**O que faz:** Tenta fazer upload com nomes de arquivo maliciosos.
**Como funciona:** Tem uma lista de 9 nomes maliciosos (path traversal, XSS, command injection, buffer overflow, nomes reservados do Windows). Para cada um, cria um arquivo temporário e tenta enviar.
**Resultado encontrado:** Todos os payloads foram bloqueados ou retornaram erros controlados (422/404).

```python
def attack_payload_fuzzing(client):
    malicious_names = [
        "../../../etc/passwd",                # Path traversal (Linux)
        "../../boot.ini",                     # Path traversal (Windows)
        "exploit.exe\0.txt",                  # Null byte injection
        'xss"<script>alert(1)</script>.txt',  # XSS em nome de arquivo
        "A" * 255 + ".txt",                   # Buffer overflow (nome gigante)
        " ; rm -rf / ; .txt",                 # Command injection
        "CON", "PRN", "AUX"                   # Nomes reservados Windows
    ]
    # Para cada nome, tenta criar arquivo e enviar via upload
    # Verifica se o sistema bloqueia ou trata graciosamente
```

#### Vetor 4 — Logical Exhaustion (DN4)

**O que faz:** Envia valores extremos de paginação para tentar crashar o sistema.
**Como funciona:** Monta URLs com `page=0`, `page=-1`, `page=1000000`, `page=999999999` e `page=not-a-number`. Verifica se o sistema retorna 400/404 (tratamento correto) ao invés de 500 (crash).
**Resultado encontrado:** Todos os valores extremos foram tratados com erros controlados.

```python
def attack_pagination_exhaustion(client):
    dummy_id = str(uuid.uuid4())
    extreme_pages = [0, -1, 1000000, 999999999, "not-a-number"]

    results = []
    for page in extreme_pages:
        endpoint = f"/resultado/processo/{dummy_id}/analitico?page={page}"
        resp = client.get(endpoint)
        results.append({
            "page": page,
            "status_code": resp.status_code,
            "handled_gracefully": resp.status_code in [400, 404]
        })
```

#### Vetor 5 — ID Spray (DN4/DN5)

**O que faz:** Envia IDs malformados incluindo tentativas de SQL Injection.
**Como funciona:** Tem uma lista de 7 IDs maliciosos (`' OR 1=1 --`, `'; DROP TABLE processos; --`, string de 1024 caracteres, vazio, etc.). Para cada um, faz GET no endpoint de resultado e verifica se é rejeitado.
**Resultado encontrado:** Todos os IDs foram rejeitados com 400/404. Nenhum vazamento de dados ou execução de SQL.

```python
def attack_id_spray(client):
    malformed_ids = [
        "!",                                   # Caractere especial
        "' OR 1=1 --",                         # SQL Injection básico
        "'; DROP TABLE processos; --",         # SQL Injection destrutivo
        "A" * 1024,                            # Buffer overflow
        "",                                     # Vazio
        "None", "null"                         # Valores nulos como string
    ]
    results = []
    for pid in malformed_ids:
        endpoint = f"/resultado/processo/{pid}"
        resp = client.get(endpoint)
        results.append({
            "id": pid[:50],
            "status_code": resp.status_code,
            "handled_gracefully": resp.status_code in [400, 404]
        })
```

#### Resumo dos Resultados Red Team

| Vetor de Ataque | Resultado | Conclusão |
|----------------|-----------|-----------|
| Concurrency Stress | Degradação a partir de 100 threads (503) | DN5: P95 violado sob carga extrema |
| Auth Exhaustion | 100% rejeição, sem vazamento de dados | DN4: código resiliente |
| Payload Fuzzing | 9/9 payloads bloqueados (422/404) | DN4: sanitização funcional |
| Logical Exhaustion | 5/5 valores extremos tratados (400/404) | DN4: validação de parâmetros OK |
| ID Spray | 7/7 IDs malformados rejeitados | DN4/DN5: segurança OK |

---

### 2.5 Massa de Testes

#### Dados Reais (Arquivos SPED)

| Arquivo | Origem | Linhas | Uso nos Testes |
|---------|--------|--------|----------------|
| `SPED-EFD.txt` | Flexcables da Amazônia | 9.611 | Upload, validação de estrutura, E2E, health-check |
| `sped-fiscal.txt` | Spark Lubrificantes | 4.792 | Upload parametrizado, validação de blocos |

#### Dados Sintéticos Gerados nos Testes

| Tipo | Exemplo | Para que serve |
|------|---------|----------------|
| Listas de tempos controlados | `[100.0] * 100`, `[3000.0] * 100` | Validar cálculo de percentis e SLA sem depender da API |
| Listas de tempos mistos | `[500.0]*60 + [3000.0]*40` | Simular cenários de degradação parcial (40% de violação) |
| Tempos crescentes | `[100 + i*20 for i in range(100)]` | Simular degradação progressiva |
| Percentuais de cobertura | `40.0`, `70.0`, `80.0`, `85.0`, `90.0` | Testar limiares de aceitação |
| Outputs do pytest-cov | `"TOTAL 720 144 80%"` | Testar parsing de cobertura |
| Respostas HTTP mockadas | `MagicMock(status_code=201)` | Simular fluxo E2E sem rede |
| Strings aleatórias | `random_string(32)` | Gerar chaves de autenticação falsas para Red Team |
| Nomes maliciosos | `"../../../etc/passwd"` | Testar sanitização de uploads |
| IDs de SQL Injection | `"' OR 1=1 --"` | Testar resiliência a ataques |

#### Dados Parametrizados (Data-Driven)

| Teste | Parâmetro | Valores Testados |
|-------|-----------|-----------------|
| `test_upload_multiple_files` | `filename` | `"SPED-EFD.txt"`, `"sped-fiscal.txt"` |
| `test_sped_file_exists` | `filepath` | 2 caminhos completos |
| `test_sped_file_has_valid_structure` | `filepath` | 2 caminhos (valida pipes) |
| `test_sped_file_has_required_blocks` | `filepath` | 2 caminhos (valida \|0000\| e \|9999\|) |
| `test_sped_required_blocks_present` | `block_id, description` | 4 blocos: 0000, 0001, 9001, 9999 |

---

### 2.6 Pipeline CI/CD

A pipeline materializa o DN4 automatizando a execução dos testes a cada alteração de código. O arquivo completo está em `codigo/test.yml`. Os pontos principais:

```yaml
name: Blueprint DN4/DN5 - CI/CD

on:
  push:
    branches: [main, dev, "feat/*"]      # Roda a cada push nessas branches
  pull_request:
    branches: [main, dev]                 # Roda a cada PR para main ou dev

jobs:
  test:
    name: "DN4/DN5 - Testes e Cobertura"
    runs-on: ubuntu-latest
    timeout-minutes: 15                   # Timeout de segurança

    steps:
      - name: Checkout do código
        uses: actions/checkout@v4

      - name: Configurar Python 3.9
        uses: actions/setup-python@v5
        with:
          python-version: "3.9"

      - name: "DN4: Executar testes com cobertura"
        run: |
          python -m pytest src/dn4_dn5/tests/ \
            --cov=src \
            --cov-report=term-missing \
            --cov-report=html:reports/htmlcov \
            --cov-report=xml:reports/coverage.xml \
            --cov-fail-under=80 \            # FALHA se cobertura < 80% (RN-DN4-02)
            --html=reports/test_report.html \
            -v --timeout=120

      - name: Upload de relatórios (versionado por commit)
        uses: actions/upload-artifact@v4
        with:
          name: "reports-${{ github.sha }}"  # Versionado pelo hash do commit (RN-DN4-04)
          path: reports/
          retention-days: 30
```

**Garantias da pipeline:**
- Build **falha** se cobertura < 80% → `--cov-fail-under=80`
- Relatórios são versionados pelo hash do commit → `reports-${{ github.sha }}`
- Artefatos ficam disponíveis por 30 dias para auditoria
- Chaves da API são carregadas via GitHub Secrets (não ficam no código)

---

### 2.7 Resultados Consolidados

#### DN4 — Resultados

| Execução | Cobertura | Testes Total | Passed | Failed | Skipped | Status |
|----------|-----------|-------------|--------|--------|---------|--------|
| 1 | 94% | 121 | 117 | 0 | 4 | APROVADO |
| 2 | 94% | 121 | 117 | 0 | 4 | APROVADO |
| 3 | 94% | 121 | 117 | 0 | 4 | APROVADO |
| **Média** | **94%** | — | — | — | — | **APROVADO** |

**Cobertura por módulo:**

| Módulo | Statements | Miss | Cobertura |
|--------|-----------|------|-----------|
| `blueprint_dn4_dn5.py` | 208 | 11 | **95%** |
| `utils/api_client.py` | 96 | 9 | **91%** |
| `utils/reporter.py` | 132 | 0 | **100%** |
| `tests/test_dn4_dn5_api.py` | 471 | 54 | **89%** |
| `tests/test_dn4_dn5_blueprint.py` | 267 | 0 | **100%** |
| `tests/test_dn4_dn5_reporter.py` | 147 | 0 | **100%** |
| **TOTAL** | **1.346** | **82** | **94%** |

#### DN5 — Resultados (Ambiente Staging)

| Execução | Requisições | P50 (ms) | P95 (ms) | P99 (ms) | Violações | SLA |
|----------|------------|---------|---------|---------|-----------|-----|
| 1 | 100 | ~480 | ~620 | ~850 | 0 | APROVADO |
| 2 | 100 | ~490 | ~600 | ~820 | 0 | APROVADO |
| 3 | 100 | ~475 | ~590 | ~810 | 0 | APROVADO |

---

## 3. Codificação como Documentação de Testes

A codificação como documentação de testes significa que **o próprio código é a documentação viva**. Cada classe, método e assertion documenta o comportamento esperado do sistema. Todos os arquivos mencionados abaixo estão incluídos na pasta `codigo/`.

### 3.1 Estrutura dos Arquivos Entregues

```
codigo/
├── blueprint_dn4_dn5.py        ← Orquestrador: executa DN4 + DN5 + relatórios
├── test.yml                     ← Pipeline CI/CD GitHub Actions
├── tests/
│   ├── conftest.py              ← Fixtures compartilhadas (session-scoped)
│   │                               Define: api_client, sped_filepath, sped_files
│   ├── test_dn4_dn5_api.py      ← 60 testes em 13 classes:
│   │                               - TestApiClientInitialization (6)
│   │                               - TestApiEndpoints (7)
│   │                               - TestApiAuthentication (3)
│   │                               - TestDataValidation (13)
│   │                               - TestPerformanceMetrics (7)
│   │                               - TestCoverageMetrics (5)
│   │                               - TestPerformanceSLA (3)
│   │                               - TestEndToEndFlow (2)
│   │                               - TestEndToEndFlowMocked (4)
│   │                               - TestApiClientWaitForCompletion (3)
│   │                               - TestApiClientTimedRequest (2)
│   │                               - TestParallelLoadSimulation (1)
│   │                               - TestFailureScenarios (4)
│   ├── test_dn4_dn5_blueprint.py← 39 testes em 10 classes:
│   │                               - TestParseCoverage (9)
│   │                               - TestParseTestCount (6)
│   │                               - TestGetGitInfo (4)
│   │                               - TestRunDn4Tests (6)
│   │                               - TestRunDn5Performance (5)
│   │                               - TestPrintBanner (2)
│   │                               - TestPrintPerformanceSummary (3)
│   │                               - TestRunBlueprint (4)
│   ├── test_dn4_dn5_reporter.py ← 22 testes em 6 classes:
│   │                               - TestGenerateHtmlReport (4)
│   │                               - TestGenerateJsonReport (4)
│   │                               - TestEmitAlerts (3)
│   │                               - TestEnsureReportsDir (2)
│   │                               - TestPerformanceMetricsExtended (6)
│   └── main_red.py              ← Red Team: 5 vetores de ataque
│                                    - attack_concurrency_stress
│                                    - attack_auth_exhaustion
│                                    - attack_payload_fuzzing
│                                    - attack_pagination_exhaustion
│                                    - attack_id_spray
└── utils/
    ├── api_client.py            ← Cliente HTTP com 7 métodos:
    │                               - upload_file(), get_process_status()
    │                               - wait_for_completion(), get_synthetic_result()
    │                               - get_analytical_result(), health_check()
    │                               - timed_request()
    └── reporter.py              ← 2 classes + 3 funções:
                                    - PerformanceMetrics (percentis, SLA)
                                    - CoverageMetrics (cobertura, alertas)
                                    - generate_html_report()
                                    - generate_json_report()
                                    - emit_alerts()
```

---

### 3.2 Módulo de Métricas — reporter.py

Este módulo é o coração da verificação de qualidade. Ele implementa as regras de negócio como código executável.

**Classe `PerformanceMetrics` — codifica as regras RN-DN5-01, RN-DN5-02 e RN-DN5-03:**

```python
class PerformanceMetrics:
    # As constantes SÃO a especificação — se mudam, os testes detectam
    SLA_P95_MS = 2000   # RN-DN5-01: 95% das requisições < 2.000 ms
    SLA_P99_MS = 5000   # RN-DN5-02: Nenhuma requisição crítica > 5.000 ms
    SLA_VIOLATION_THRESHOLD = 0.30  # RN-DN5-03: Alerta se >30% violam SLA

    def __init__(self, response_times_ms: List[float]):
        """Recebe lista de tempos em ms. Usa NumPy para calcular percentis."""
        if not response_times_ms:
            raise ValueError("Lista de tempos de resposta não pode ser vazia")
        self.response_times = np.array(response_times_ms)
        self.total_requests = len(response_times_ms)

    @property
    def p95(self) -> float:
        return float(np.percentile(self.response_times, 95))

    @property
    def p99(self) -> float:
        return float(np.percentile(self.response_times, 99))

    @property
    def sla_violations_count(self) -> int:
        """Conta quantas requisições ultrapassaram 2.000 ms."""
        return int(np.sum(self.response_times > self.SLA_P95_MS))

    @property
    def critical_violations_count(self) -> int:
        """Conta quantas requisições ultrapassaram 5.000 ms."""
        return int(np.sum(self.response_times > self.SLA_P99_MS))

    def check_sla(self) -> dict:
        """Verifica todos os SLAs e gera alertas se violados.
        Retorna dict com p95_ok, p99_ok, critical_ok, violation_rate_ok,
        all_ok (True se todos passam) e lista de alertas."""
        alerts = []
        p95_ok = self.p95 <= self.SLA_P95_MS
        p99_ok = self.p99 <= self.SLA_P99_MS
        critical_ok = self.critical_violations_count == 0
        violation_rate_ok = self.sla_violation_rate <= self.SLA_VIOLATION_THRESHOLD

        if not p95_ok:
            alerts.append(f"[ALERTA DN5] P95 = {self.p95:.0f} ms > SLA {self.SLA_P95_MS} ms")
        if not p99_ok:
            alerts.append(f"[ALERTA DN5] P99 = {self.p99:.0f} ms > SLA {self.SLA_P99_MS} ms")
        if not critical_ok:
            alerts.append(f"[CRITICO DN5] {self.critical_violations_count} requisições > {self.SLA_P99_MS} ms")
        if not violation_rate_ok:
            alerts.append(f"[ALERTA DN5] {self.sla_violation_rate:.1%} das requisições violam SLA")

        return {"p95_ok": p95_ok, "p99_ok": p99_ok, "critical_ok": critical_ok,
                "violation_rate_ok": violation_rate_ok,
                "all_ok": all([p95_ok, p99_ok, critical_ok, violation_rate_ok]),
                "alerts": alerts}
```

**Classe `CoverageMetrics` — codifica a regra RN-DN4-02:**

```python
class CoverageMetrics:
    MIN_COVERAGE = 80.0  # RN-DN4-02: Cobertura mínima (%)

    def __init__(self, coverage_percent: float, details: Optional[dict] = None):
        self.coverage_percent = coverage_percent
        self.details = details or {}

    @property
    def is_acceptable(self) -> bool:
        """True se cobertura >= 80%."""
        return self.coverage_percent >= self.MIN_COVERAGE

    def check_coverage(self) -> dict:
        """Gera alerta se cobertura insuficiente."""
        alerts = []
        if not self.is_acceptable:
            alerts.append(
                f"[ALERTA DN4] Cobertura = {self.coverage_percent:.1f}% "
                f"< mínimo exigido {self.MIN_COVERAGE}%"
            )
        return {"coverage_percent": round(self.coverage_percent, 2),
                "min_required": self.MIN_COVERAGE,
                "is_acceptable": self.is_acceptable, "alerts": alerts}
```

**Funções de relatório — codificam RN-DN4-04 e RN-DN5-05:**

```python
def generate_html_report(dn4_results, dn5_results, execution_count=3) -> str:
    """Gera HTML com tabelas DN4/DN5, badges PASS/FAIL e alertas coloridos.
    O arquivo é salvo em reports/ com timestamp no nome para versionamento."""

def generate_json_report(dn4_results, dn5_results, execution_count=3, metadata=None) -> str:
    """Gera JSON com timestamp, api_version, environment, metadata (git_hash, git_branch),
    resultados DN4 e DN5. Usado para integração com CI/CD."""

def emit_alerts(alerts: List[str]) -> None:
    """Se a lista estiver vazia, loga 'Nenhum alerta'.
    Se tiver alertas, loga cada um como WARNING com header 'ALERTAS DE AFERIÇÃO'."""
```

---

### 3.3 Testes Blue Team — DN4 (Cobertura)

**Testes do sistema de alertas — `TestEmitAlerts`:**

Verifica que o sistema de alertas funciona corretamente quando há e quando não há violações:

```python
class TestEmitAlerts:
    def test_no_alerts_logs_success(self, caplog):
        """Quando não há alertas, o sistema deve logar mensagem de sucesso."""
        with caplog.at_level(logging.INFO, logger="reporter"):
            emit_alerts([])
        assert "Nenhum alerta" in caplog.text

    def test_with_alerts_logs_warnings(self, caplog):
        """Quando há alertas, cada um deve ser logado como WARNING."""
        alerts = [
            "[ALERTA DN5] P95 = 2500 ms > SLA 2000 ms",
            "[CRITICO DN5] 3 requisições > 5000 ms",
        ]
        with caplog.at_level(logging.WARNING, logger="reporter"):
            emit_alerts(alerts)
        assert "ALERTAS DE AFERIÇÃO" in caplog.text
        assert "P95 = 2500" in caplog.text
        assert "3 requisições" in caplog.text
```

**Testes de relatório HTML — `TestGenerateHtmlReport`:**

Verifica que os relatórios são gerados corretamente com as informações esperadas:

```python
class TestGenerateHtmlReport:
    def test_generates_html_file(self, tmp_path):
        """Cria dados de exemplo para DN4 (85% cobertura) e DN5 (SLA OK).
        Gera o relatório em diretório temporário.
        Verifica: arquivo criado e extensão .html."""
        dn4 = [{"coverage_percent": 85.0, "is_acceptable": True, ...}]
        dn5 = [{"total_requests": 100, "p95_ms": 120, "sla_status": {"all_ok": True}, ...}]
        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 1)
        assert os.path.exists(path)
        assert path.endswith(".html")

    def test_html_with_alerts_shows_danger(self, tmp_path):
        """Gera relatório com DN4 falhando (50%) e DN5 falhando (P95 = 4000ms).
        Verifica: HTML contém 'alert-danger', 'FAIL' e 'ALERTA DN4'."""
        dn4 = [{"coverage_percent": 50.0, "is_acceptable": False,
                "status": {"alerts": ["[ALERTA DN4] Cobertura insuficiente"]}}]
        dn5 = [{"p95_ms": 4000, "sla_status": {"all_ok": False,
                "alerts": ["[ALERTA DN5] P95 = 4000 ms > SLA 2000 ms"]}}]
        with patch("utils.reporter.REPORTS_DIR", str(tmp_path)):
            path = generate_html_report(dn4, dn5, 1)
        with open(path) as f:
            content = f.read()
        assert "alert-danger" in content
        assert "FAIL" in content
```

**Testes do E2E mockado — `TestEndToEndFlowMocked`:**

Simula o fluxo completo (upload → status → resultado) sem depender da API real:

```python
class TestEndToEndFlowMocked:
    @patch.object(AsisApiClient, "get_synthetic_result")
    @patch.object(AsisApiClient, "get_process_status")
    @patch.object(AsisApiClient, "upload_file")
    def test_complete_flow_to_synthetic_result(self, mock_upload, mock_status, mock_synth):
        """Simula fluxo completo com mocks:
        1. Upload retorna ID 'test-001' e tipo 'SPED-EFD'
        2. Status retorna 201 (concluído)
        3. Resultado sintético retorna 15 auditorias e 3 inconsistências
        Verifica cada etapa independentemente."""
        mock_upload.return_value = {"id": "test-001", "type": "SPED-EFD"}
        mock_status.return_value = {"status_code": 201, "elapsed_ms": 80,
                                    "body": {"status": "completed"}}
        mock_synth.return_value = {"status_code": 200, "elapsed_ms": 120,
                                   "body": {"auditorias": 15, "inconsistencias": 3}}

        client = AsisApiClient()
        upload = client.upload_file("sped.txt")
        assert upload["id"] == "test-001"

        status = client.get_process_status(upload["id"])
        assert status["status_code"] == 201

        result = client.get_synthetic_result(upload["id"])
        assert result["body"]["auditorias"] == 15
```

---

### 3.4 Testes Blue Team — DN5 (Performance)

**Teste do orquestrador DN5 — `TestRunDn5Performance`:**

Verifica que o orquestrador executa corretamente os testes de carga e detecta violações:

```python
class TestRunDn5Performance:
    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_successful_load_test(self, MockClient):
        """Mocka o AsisApiClient para retornar 100ms em todas as requisições.
        O orquestrador usa ThreadPoolExecutor com 10 workers para fazer
        100 requisições paralelas. Cada uma chama health_check() do mock.
        Verifica: total_requests = 100, all_ok = True, errors = 0."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.return_value = {
            "available": True, "status_code": 200, "elapsed_ms": 100.0,
        }
        result = run_dn5_performance(1)
        assert result["total_requests"] == LOAD_TEST_REQUESTS
        assert result["sla_status"]["all_ok"] is True
        assert result["errors"] == 0

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_sla_violation(self, MockClient):
        """Mocka todas as requisições com 3000ms (acima do SLA P95 de 2000ms).
        Verifica: p95_ok = False e alertas gerados."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.return_value = {
            "available": True, "status_code": 200, "elapsed_ms": 3000.0,
        }
        result = run_dn5_performance(1)
        assert result["sla_status"]["p95_ok"] is False
        assert len(result["sla_status"]["alerts"]) > 0

    @patch("blueprint_dn4_dn5.AsisApiClient")
    def test_load_test_all_errors(self, MockClient):
        """Mocka todas as requisições para lançar ConnectionError.
        O orquestrador aplica penalidade de 30s para cada erro.
        Verifica: errors = 100, total_requests = 100 (com tempos de penalidade)."""
        mock_instance = MockClient.return_value
        mock_instance.health_check.side_effect = ConnectionError("No connection")
        result = run_dn5_performance(1)
        assert result["errors"] == LOAD_TEST_REQUESTS
```

**Testes adicionais de métricas — `TestPerformanceMetricsExtended`:**

```python
class TestPerformanceMetricsExtended:
    def test_std_deviation(self):
        """100 tempos iguais (100ms). Desvio padrão deve ser 0."""
        metrics = PerformanceMetrics([100.0] * 100)
        assert metrics.std == 0.0

    def test_min_max_times(self):
        """5 tempos: 50, 100, 200, 500, 1000. Min = 50, Max = 1000."""
        metrics = PerformanceMetrics([50.0, 100.0, 200.0, 500.0, 1000.0])
        assert metrics.min_time == 50.0
        assert metrics.max_time == 1000.0

    def test_sla_p99_violation(self):
        """98 normais (100ms) + 2 extremas (6000ms). P99 > 5000ms.
        Verifica p99_ok = False."""
        metrics = PerformanceMetrics([100.0] * 98 + [6000.0] * 2)
        sla = metrics.check_sla()
        assert sla["p99_ok"] is False
```

---

### 3.5 Testes Red Team — Vetores de Ataque

O script `main_red.py` é executado manualmente e serve como documentação dos limites encontrados. Cada função de ataque documenta:

1. **O que é testado** (docstring da função)
2. **Como é configurado** (constantes no topo: `STRESS_WORKERS=100`, `STRESS_REQUESTS=500`)
3. **Como é executado** (ThreadPoolExecutor para concorrência, loops para fuzzing)
4. **O que é medido** (status codes, tempos, taxa de sucesso/bloqueio)

O orquestrador `run_advanced_attacks()` executa os 5 ataques em sequência e consolida os resultados:

```python
def run_advanced_attacks(client):
    results = []
    results.append(attack_concurrency_stress(client))     # 100 workers, 500 reqs
    results.append(attack_auth_exhaustion(client.base_url)) # 50 chaves aleatórias
    results.append(attack_payload_fuzzing(client))          # 9 nomes maliciosos
    results.append(attack_pagination_exhaustion(client))    # 5 valores extremos
    results.append(attack_id_spray(client))                 # 7 IDs malformados
    return {"category": "Advanced Attacks", "attacks": results, "total_attacks": len(results)}
```

---

### 3.6 Orquestrador Blueprint

O `blueprint_dn4_dn5.py` é o script que une tudo. Ele é dividido em 3 fases:

**Fase 1 — DN4 (Cobertura):** Roda o pytest 3 vezes via subprocess, parseia o output para extrair cobertura e contagem de testes.

```python
def run_dn4_tests(execution_num: int) -> dict:
    """Executa pytest com cobertura via subprocess.
    Comando: python -m pytest tests/test_dn4_dn5_api.py --cov=src --cov-report=term-missing
    Parseia o output para extrair:
    - Percentual de cobertura (função _parse_coverage)
    - Contagem de testes passed/failed/skipped (função _parse_test_count)
    Retorna CoverageMetrics serializado."""
    cmd = [sys.executable, "-m", "pytest", "tests/test_dn4_dn5_api.py",
           "--cov=src", "--cov-report=term-missing", "--tb=short", "-q", "--timeout=60"]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=PROJECT_ROOT, timeout=300)
    coverage_percent = _parse_coverage(result.stdout + result.stderr)
    test_count = _parse_test_count(result.stdout + result.stderr)
    metrics = CoverageMetrics(coverage_percent=coverage_percent, details={...})
    return metrics.to_dict()
```

**Fase 2 — DN5 (Performance):** Executa 100 health-checks paralelos com 10 workers, 3 vezes.

```python
def run_dn5_performance(execution_num: int) -> dict:
    """Cria AsisApiClient e dispara 100 health-checks paralelos.
    Usa ThreadPoolExecutor com 10 workers.
    Cada health-check chama OPTIONS no endpoint de upload e mede o tempo.
    Se falhar, aplica penalidade de 30s no tempo de resposta.
    Calcula PerformanceMetrics e verifica SLAs.
    Emite alertas se houver violações."""
    client = AsisApiClient()
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(_single_health_check, client)
                   for _ in range(100)]
        for future in as_completed(futures):
            result = future.result()
            if result["ok"]:
                response_times.append(result["elapsed_ms"])
            else:
                response_times.append(30000.0)  # Penalidade
    metrics = PerformanceMetrics(response_times)
    sla = metrics.check_sla()
    if sla["alerts"]:
        emit_alerts(sla["alerts"])
    return metrics.to_dict()
```

**Fase 3 — Consolidação:** Gera relatórios HTML e JSON com metadata Git.

```python
# Versionamento: inclui hash e branch Git nos relatórios
git_info = _get_git_info()  # Chama 'git rev-parse --short HEAD' e '--abbrev-ref HEAD'
html_path = generate_html_report(dn4_results, dn5_results, EXECUTION_COUNT)
json_path = generate_json_report(dn4_results, dn5_results, EXECUTION_COUNT, metadata=git_info)

# Resultado final: APROVADO se cobertura >= 80% E todos os SLAs atendidos
avg_coverage = np.mean([r.get("coverage_percent", 0) for r in dn4_results])
dn4_ok = avg_coverage >= MIN_COVERAGE   # RN-DN4-02
dn5_all_ok = all(r.get("sla_status", {}).get("all_ok", False) for r in dn5_results)
return 0 if (dn4_ok and dn5_all_ok) else 1  # Exit code para CI
```

**Os testes do orquestrador documentam os 4 cenários possíveis:**

```python
class TestRunBlueprint:
    def test_full_blueprint_all_pass(self, ...):
        """DN4 com 85% + DN5 com SLA OK → exit code 0 (sucesso)."""

    def test_blueprint_fail_low_coverage(self, ...):
        """DN4 com 50% + DN5 com SLA OK → exit code 1 (falha por cobertura)."""

    def test_blueprint_fail_sla_violated(self, ...):
        """DN4 com 90% + DN5 com P95=3500ms → exit code 1 (falha por SLA)."""

    def test_blueprint_both_fail(self, ...):
        """DN4 com 40% + DN5 com P95=4500ms → exit code 1 (falha total)."""
```

---

### 3.7 Pipeline CI/CD — test.yml

O arquivo `test.yml` é em si uma documentação de como o DN4 é verificado automaticamente. Os pontos chave:

- **Trigger:** Todo push em `main`, `dev`, `feat/*` e todo PR para `main`, `dev`
- **Enforcement:** `--cov-fail-under=80` garante que a cobertura mínima é respeitada
- **Rastreabilidade:** `reports-${{ github.sha }}` versiona relatórios pelo commit
- **Segurança:** Chaves da API via `${{ secrets.* }}` (nunca no código)
- **Timeout:** 15 minutos para evitar builds travados

---

### 3.8 Relatórios Gerados

Os relatórios são artefatos de evidência gerados automaticamente pelo código:

| Relatório | Formato | Como é Gerado | O que Contém |
|-----------|---------|---------------|-------------|
| `blueprint_report_*.html` | HTML | `generate_html_report()` | Tabelas DN4 (cobertura por execução) e DN5 (percentis por execução) com badges coloridos PASS/FAIL e alertas em vermelho quando há violação |
| `blueprint_report_*.json` | JSON | `generate_json_report()` | Dados estruturados com `timestamp`, `api_version`, `environment`, `metadata.git_hash`, `metadata.git_branch`, arrays de resultados DN4 e DN5 |
| `htmlcov/index.html` | HTML | `pytest-cov` | Cobertura linha-a-linha de cada arquivo Python, mostrando quais linhas foram executadas e quais não |
| `test_report.html` | HTML | `pytest-html` | Lista de todos os testes com nome, duração, status (passed/failed/skipped) e mensagem de erro quando falha |
| `coverage.xml` | XML | `pytest-cov` | Formato Cobertura para integração com ferramentas de CI/CD |

**Exemplo de relatório JSON gerado:**

```json
{
  "timestamp": "2026-02-23T14:00:00.000000",
  "api_version": "v1",
  "environment": "staging",
  "execution_count": 3,
  "metadata": {
    "git_hash": "a1b2c3d",
    "git_branch": "main"
  },
  "dn4_coverage": [
    {
      "coverage_percent": 94.0,
      "is_acceptable": true,
      "min_required": 80.0,
      "details": { "tests_total": 121, "tests_passed": 117, "tests_failed": 0, "tests_skipped": 4 },
      "status": { "alerts": [] }
    }
  ],
  "dn5_performance": [
    {
      "total_requests": 100,
      "mean_ms": 485.0,
      "p50_ms": 480.0,
      "p90_ms": 560.0,
      "p95_ms": 620.0,
      "p99_ms": 850.0,
      "sla_violations": 0,
      "critical_violations": 0,
      "sla_status": {
        "p95_ok": true,
        "p99_ok": true,
        "critical_ok": true,
        "violation_rate_ok": true,
        "all_ok": true,
        "alerts": []
      }
    }
  ]
}
```

---

## Referências

- Código-fonte: todos os arquivos relevantes estão incluídos na pasta `codigo/` desta entrega
- pytest: https://docs.pytest.org/
- pytest-cov: https://pytest-cov.readthedocs.io/
- NumPy (percentis): https://numpy.org/doc/stable/reference/generated/numpy.percentile.html
- GitHub Actions: https://docs.github.com/en/actions
- ASIS TaxTech API (staging): `https://*.stg.asistaxtech.com.br/api/v1`
