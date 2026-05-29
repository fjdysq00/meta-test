# Meta-Test v2.0 APEX

**A comprehensive testing, security & self-improvement framework for Claude Code.**

64 engines. 28 innovations. Covers security, performance, code quality, testing, docs, and more.

[![Claude Code](https://img.shields.io/badge/Claude-Code-7C3AED?style=flat-square&logo=anthropic&logoColor=white)](https://claude.ai/code)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0.0-blue.svg?style=flat-square)](CHANGELOG.md)

> Looking for the skill ecosystem benchmark? See [apex-benchmark](https://github.com/fjdysq00/apex-benchmark).

---

## Quick Start

```bash
git clone https://github.com/fjdysq00/meta-test.git
cp -r meta-test/ ~/.claude/skills/meta-test/
```

Then in Claude Code:

```
"self-test"           # Quick health check
"full diagnostic"     # Complete 64-engine analysis
"security audit"      # OWASP + injection + container scan
"analyze debt"        # Technical debt in dollars
"predict bugs"        # Where will bugs occur?
"cognitive score"     # How hard is this to understand?
"semantic diff"       # What behavior changed?
"find dead code"      # Unused code detection
```

---

## 64 Engines

| Category | Engines | Count |
|----------|---------|-------|
| **Testing** | WAE, MRST, ACF, RDS, SIL, test_prioritizer, test_data_gen, coverage_gaps | 8 |
| **Security** | security, anti_hallucination, sql_injection_deep, container_security, license_compliance | 5 |
| **Code Quality** | code_smells, complexity, naming, type_safety, pattern_detector, refactoring | 6 |
| **Performance** | performance, profiler, db_optimizer, rate_limiter, concurrency | 5 |
| **Memory** | memory, wisdom | 2 |
| **Knowledge** | knowledge, code_dna, dna, smart_search | 4 |
| **Workflow** | workflow, api_contract, api_tracker, cicd_analyzer, git_quality | 5 |
| **Documentation** | docgen, doc_completeness, changelog, onboarding | 4 |
| **Infrastructure** | migration, health_report, health_dashboard, env_validator, config_consistency | 5 |
| **Analysis** | debt, debt_calculator, predictive_bug, predictor, semantic_diff, cognitive, cognitive_load, drift, dependency, metrics | 10 |
| **Specialized** | accessibility, adaptive, consensus, error_recovery, i18n, logging_checker, incident, timeline, regex_builder, translator, architecture_analyzer, dead_code, dep_conflicts | 13 |

---

## 28 Innovations

| # | Innovation | Engine | What It Does |
|---|-----------|--------|-------------|
| 1 | **Anti-Hallucination** | anti_hallucination.py | Verifies code references real files/functions |
| 2 | **Technical Debt ($USD)** | debt_calculator.py | Calculates dollar cost of code smells |
| 3 | **Predictive Bug Detection** | predictive_bug.py | Predicts WHERE bugs will occur |
| 4 | **Code DNA Fingerprinting** | code_dna.py | Architectural/style fingerprint |
| 5 | **Smart Test Prioritization** | test_prioritizer.py | Most valuable tests first |
| 6 | **Dead Code Detection** | dead_code.py | Finds unused code |
| 7 | **Semantic Diff Engine** | semantic_diff.py | WHAT changed, not just WHERE |
| 8 | **Cognitive Load Scoring** | cognitive.py | How hard is code to understand |
| 9 | **Architectural Drift** | drift.py | Docs vs code alignment |
| 10 | **Dependency Health** | dependency.py | A-F grades per dependency |
| 11 | **Performance Budget** | performance.py | Big-O + N+1 detection |
| 12 | **Incident Replay** | incident.py | Auto-generates SRE postmortems |
| 13 | **Multi-Model Consensus** | consensus.py | 5 adversarial review strategies |
| 14 | **Adaptive Difficulty** | adaptive.py | Right-sized analysis for situation |
| 15 | **Quality Timeline** | timeline.py | Track quality over git history |
| 16 | **Smart Doc Generator** | docgen.py | Doc gap analysis + quality scoring |
| 17 | **Cross-Repo Migration** | migration.py | Pattern transfer between repos |
| 18 | **API Contract Tracking** | api_tracker.py | API surface evolution |
| 19 | **SQL Injection Deep** | sql_injection_deep.py | Deep SQL injection analysis |
| 20 | **Concurrency Analysis** | concurrency.py | Race condition detection |
| 21 | **Container Security** | container_security.py | Docker/K8s security scanning |
| 22 | **License Compliance** | license_compliance.py | License risk analysis |
| 23 | **i18n Checker** | i18n.py | Internationalization gaps |
| 24 | **Config Consistency** | config_consistency.py | Config file validation |
| 25 | **Logging Quality** | logging_checker.py | Logging best practices |
| 26 | **Rate Limiter Analysis** | rate_limiter.py | Rate limiting patterns |
| 27 | **Error Recovery** | error_recovery.py | Error handling quality |
| 28 | **Health Dashboard** | health_dashboard.py | Unified health report |

---

## File Structure

```
meta-test/
├── SKILL.md              # Main entry point
├── engines/              # 64 engine files
│   ├── __init__.py       # Shared utilities
│   ├── security.py       # OWASP + injection + zero-trust
│   ├── performance.py    # Big-O + N+1 detection
│   ├── consensus.py      # 5 adversarial review strategies
│   └── ... (61 more)
├── README.md
├── CHANGELOG.md
└── LICENSE
```

---

## License

MIT License - see [LICENSE](LICENSE)
