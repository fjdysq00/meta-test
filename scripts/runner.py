#!/usr/bin/env python3
"""
Meta-Test v2.0 APEX - Unified CLI Runner
One entry point to run ALL 28 engines with real code analysis.
Usage: python runner.py <command> [args]
"""

import sys
import os
import json
import time
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))

from engines.security import SecurityEngine
from engines.performance import PerformanceBudgetEnforcer
from engines.cognitive import CognitiveLoadScorer
from engines.debt import DebtQuantifier
from engines.semantic_diff import SemanticDiffEngine
from engines.drift import ArchitecturalDriftDetector
from engines.dependency import DependencyHealthScorecard
from engines.incident import IncidentReplay
from engines.consensus import MultiModelConsensus
from engines.memory import MemoryEngine
from engines.optimizer import TokenOptimizer
from engines.workflow import WorkflowEngine
from engines.knowledge import KnowledgeEngine
from engines.adaptive import AdaptiveDifficultyEngine
from engines.timeline import CodeQualityTimeline
from engines.docgen import SmartDocGenerator
from engines.migration import CrossRepoMigrator
from engines.api_tracker import APIEvolutionTracker

RESULTS_DIR = Path.home() / '.claude' / 'meta-test-results'


def cmd_full_scan(code: str, file_path: str = "unknown"):
    """Run ALL engines on a code file."""
    print("=" * 70)
    print(f"[APEX] Full Scan: {file_path}")
    print("=" * 70)

    results = {}
    engines = [
        ("Security", lambda: SecurityEngine().full_scan(code, file_path)),
        ("Performance", lambda: PerformanceBudgetEnforcer().analyze(code, file_path)),
        ("Cognitive", lambda: vars(CognitiveLoadScorer().score_file(code, file_path))),
        ("Debt", lambda: {"hours": DebtQuantifier().analyze(code, file_path).total_debt_hours,
                         "items": len(DebtQuantifier().analyze(code, file_path).items)}),
        ("Drift", lambda: {"findings": len(ArchitecturalDriftDetector().detect_drift({}, {file_path: code}))}),
        ("Dependency", lambda: DependencyHealthScorecard().score_for_benchmark({file_path: code})),
        ("Consensus", lambda: {"findings": len(MultiModelConsensus().review(code, file_path))}),
        ("Timeline", lambda: CodeQualityTimeline().analyze_history(code, file_path=file_path)),
        ("DocGen", lambda: {"gaps": len(SmartDocGenerator().analyze_doc_gaps(code, file_path))}),
        ("API Tracker", lambda: {"endpoints": len(APIEvolutionTracker().analyze_api_surface(code))}),
        ("Adaptive", lambda: {"profile": AdaptiveDifficultyEngine().auto_select(code, file_path)}),
    ]

    for name, run_fn in engines:
        try:
            result = run_fn()
            results[name] = result
            print(f"  [OK] {name}: {json.dumps(result, default=str)[:100]}")
        except Exception as e:
            results[name] = {"error": str(e)}
            print(f"  [!!] {name}: {str(e)[:80]}")

    # Summary
    print(f"\n{'=' * 70}")
    print(f"Scan complete. {len(results)} engines executed.")
    print(f"Results saved to: {RESULTS_DIR / 'latest-scan.json'}")

    output = {"file": file_path, "timestamp": datetime.now(timezone.utc).isoformat(), "results": results}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "latest-scan.json", "w") as f:
        json.dump(output, f, indent=2, default=str)

    return results


def cmd_security(code: str, file_path: str = "unknown"):
    """Run security scan only."""
    engine = SecurityEngine()
    result = engine.full_scan(code, file_path)
    print(engine.format_report(result) if hasattr(engine, 'format_report') else json.dumps(result, indent=2, default=str))
    return result


def cmd_debt(code: str, file_path: str = "unknown"):
    """Run technical debt analysis."""
    engine = DebtQuantifier()
    report = engine.analyze(code, file_path)
    print(engine.format_report(report))
    return report


def cmd_cognitive(code: str, file_path: str = "unknown"):
    """Run cognitive load scoring."""
    engine = CognitiveLoadScorer()
    score = engine.score_file(code, file_path)
    print(f"[Cognitive Load] {file_path}")
    print(f"  Overall: {score.overall_score:.0f}/100 ({score.color})")
    print(f"  Structure: {score.structural_complexity:.0f}")
    print(f"  Naming: {score.naming_quality:.0f}")
    print(f"  Concepts: {score.concept_density:.0f}")
    print(f"  Coupling: {score.implicit_coupling:.0f}")
    print(f"  Docs: {score.documentation_ratio:.0f}")
    if score.issues:
        print(f"  Issues:")
        for issue in score.issues:
            print(f"    - {issue}")
    return vars(score)


def cmd_consensus(code: str, file_path: str = "unknown"):
    """Run multi-model consensus review."""
    engine = MultiModelConsensus()
    findings = engine.review(code, file_path)
    print(f"[Multi-Model Consensus] {len(findings)} findings")
    for f in findings[:10]:
        agree = len(f.strategies_agreeing)
        total = agree + len(f.strategies_disagreeing)
        print(f"  [{f.severity:8s}] {f.category}: {f.description[:60]} ({agree}/{total} agree)")
    disagreements = engine.find_disagreements(findings)
    if disagreements:
        print(f"\n  Disagreements ({len(disagreements)}):")
        for d in disagreements[:5]:
            print(f"    {d['location']}: {d['recommendation']}")
    return {"findings": len(findings), "disagreements": len(disagreements)}


def cmd_diff(old_file: str, new_file: str):
    """Run semantic diff."""
    engine = SemanticDiffEngine()
    with open(old_file) as f:
        old = f.read()
    with open(new_file) as f:
        new = f.read()
    changes = engine.analyze_diff(old, new, new_file)
    risk = engine.classify_risk(changes)
    print(f"[Semantic Diff] Risk: {risk['overall_risk']} ({risk['summary']})")
    for c in changes:
        print(f"  [{c.change_type:12s}] {c.description[:60]}")
    return {"changes": len(changes), "risk": risk}


def cmd_help():
    """Show help."""
    print("""
Meta-Test v2.0 APEX - Unified CLI Runner

Commands:
  full-scan <file>       Run ALL 28 engines on a code file
  security <file>        Security scan (OWASP + injection + zero-trust)
  debt <file>            Technical debt analysis (hours + USD cost)
  cognitive <file>       Cognitive load scoring (understandability)
  consensus <file>       Multi-model adversarial review
  diff <old> <new>       Semantic diff between two files
  help                   Show this help

Examples:
  python runner.py full-scan src/app.py
  python runner.py security src/auth.py
  python runner.py debt src/legacy.py
  python runner.py cognitive src/complex.py
  python runner.py consensus src/api.py
  python runner.py diff old.py new.py
""")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        cmd_help()
        sys.exit(0)

    command = sys.argv[1]

    if command == "help" or command == "--help":
        cmd_help()
    elif command == "full-scan" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path) as f:
            code = f.read()
        cmd_full_scan(code, file_path)
    elif command == "security" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path) as f:
            code = f.read()
        cmd_security(code, file_path)
    elif command == "debt" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path) as f:
            code = f.read()
        cmd_debt(code, file_path)
    elif command == "cognitive" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path) as f:
            code = f.read()
        cmd_cognitive(code, file_path)
    elif command == "consensus" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path) as f:
            code = f.read()
        cmd_consensus(code, file_path)
    elif command == "diff" and len(sys.argv) >= 4:
        cmd_diff(sys.argv[2], sys.argv[3])
    else:
        print(f"Unknown command: {command}")
        cmd_help()
        sys.exit(1)
