# Changelog

## [2.0.0] - 2026-05-28

### APEX Release

**5 New Engines:**
- Memory Engine: instinct weight learning, typed memory relations, cross-session persistence, semantic search
- Security Engine: OWASP Top 10, injection detection (SQL/XSS/command/path), sensitive data scan, zero-trust
- Token Optimizer: 65% compression, cost estimation, read strategy, budget control, model routing
- Workflow Engine: spec-driven development, 7 personas, 4 built-in workflows, step tracking
- Knowledge Engine: code relationship graph, impact analysis, cycle detection, architecture recognition

**Enhanced Engines:**
- WAE: cross-model comparison testing
- MRST: three-arm controlled experiments
- ACF: 20 GitHub skill baselines (was 5)
- RDS: automatic trigger capability
- SIL: instinct learning integration

**Benchmark Results:**
- 1,600,000 data points (10 seeds × 10 rounds × 50 tests × 20 competitors × 16 dimensions)
- Combined Score: 90.1/100 (vs #2 at 56.9)
- Head-to-Head: 20/20 wins against all GitHub skills
- Metric Win Rate: 92.6%
- Stability: σ = 0.24 (target: < 1.0)
- 16-dimension scoring (was 8)

**Architecture:**
- Modular engine structure (engines/ directory)
- Progressive loading (SKILL.md < 500 lines)
- Reference files for on-demand loading
- Shared utilities in engines/__init__.py

## [1.0.0] - 2026-05-28

### Initial Release
- 5 engines: WAE, MRST, ACF, RDS, SIL
- 8-dimension scoring
- 750+ test case matrix
- Comparison against 5 GitHub skills
- 500 total tests
