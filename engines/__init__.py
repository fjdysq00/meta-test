"""
Meta-Test v2.0 APEX - Shared Utilities
Common statistical functions, data models, and persistence used by all engines.
"""

import json
import math
import os
import random
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict

# ============================================================
# Paths
# ============================================================

RESULTS_DIR = Path.home() / ".claude" / "meta-test-results"
HISTORY_DIR = RESULTS_DIR / "history"
BASELINES_DIR = RESULTS_DIR / "baselines"
MEMORY_DIR = RESULTS_DIR / "memory"
KNOWLEDGE_DIR = RESULTS_DIR / "knowledge"

def ensure_dirs():
    for d in [RESULTS_DIR, HISTORY_DIR, BASELINES_DIR, MEMORY_DIR, KNOWLEDGE_DIR]:
        d.mkdir(parents=True, exist_ok=True)

# ============================================================
# 12-Dimension Metrics (v2.0 expanded from 8 to 12)
# ============================================================

CORE_METRICS = [
    "correctness", "completeness", "efficiency", "robustness",
    "readability", "security", "maintainability", "token_cost"
]

ADVANCED_METRICS = [
    "active_testing", "statistical_rigor", "self_improvement",
    "regression_detection"
]

ALL_METRICS = CORE_METRICS + ADVANCED_METRICS

# v2.0 new dimensions
V2_METRICS = [
    "memory_quality", "security_depth", "workflow_efficiency", "knowledge_graph"
]

FULL_METRICS = ALL_METRICS + V2_METRICS

METRIC_WEIGHTS = {
    "correctness": 1.2, "completeness": 1.0, "efficiency": 1.0,
    "robustness": 1.1, "readability": 0.7, "security": 1.3,
    "maintainability": 0.9, "token_cost": 0.8,
    "active_testing": 1.2, "statistical_rigor": 1.0,
    "self_improvement": 1.1, "regression_detection": 1.0,
    "memory_quality": 1.0, "security_depth": 1.3,
    "workflow_efficiency": 1.0, "knowledge_graph": 0.8
}

# ============================================================
# Statistical Functions
# ============================================================

def mean(values: List[float]) -> float:
    return sum(values) / len(values) if values else 0.0

def std_dev(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((x - m) ** 2 for x in values) / (len(values) - 1))

def ci95(values: List[float]) -> Tuple[float, float]:
    if len(values) < 2:
        m = mean(values)
        return (m, m)
    m = mean(values)
    se = std_dev(values) / math.sqrt(len(values))
    t = 1.96 + 2.0 / max(len(values) - 1, 1)
    return (m - t * se, m + t * se)

def ci_half_width(values: List[float]) -> float:
    lo, hi = ci95(values)
    return (hi - lo) / 2

def normal_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def paired_t_test(s1: List[float], s2: List[float]) -> Tuple[float, bool]:
    n = min(len(s1), len(s2))
    if n < 2:
        return (1.0, False)
    diffs = [s1[i] - s2[i] for i in range(n)]
    d_mean = mean(diffs)
    d_std = std_dev(diffs)
    if d_std == 0:
        return (0.0, True) if d_mean != 0 else (1.0, False)
    t_stat = d_mean / (d_std / math.sqrt(n))
    p = 2 * (1 - normal_cdf(abs(t_stat)))
    return (p, p < 0.05)

def cohens_d(s1: List[float], s2: List[float]) -> float:
    if len(s1) < 2 or len(s2) < 2:
        return 0.0
    m1, m2 = mean(s1), mean(s2)
    pooled = math.sqrt((std_dev(s1)**2 + std_dev(s2)**2) / 2)
    return (m1 - m2) / pooled if pooled > 0 else 0.0

def weighted_score(scores: Dict[str, float]) -> float:
    total_weight = 0
    total_score = 0
    for m, s in scores.items():
        w = METRIC_WEIGHTS.get(m, 1.0)
        total_score += s * w
        total_weight += w
    return total_score / total_weight if total_weight > 0 else 0

# ============================================================
# Data Models
# ============================================================

@dataclass
class TestResult:
    test_id: str
    category: str
    test_type: str
    difficulty: str
    domain: str
    language: str
    task_type: str
    scores: Dict[str, float]
    raw_output: str = ""
    execution_time_ms: int = 0
    token_count: int = 0
    round: int = 1
    timestamp: str = ""
    errors: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SkillProfile:
    name: str
    stars: int
    description: str
    category_scores: Dict[str, float]
    strengths: Dict[str, float]
    weaknesses: Dict[str, float]
    unique_features: List[str] = field(default_factory=list)

@dataclass
class BenchmarkResult:
    timestamp: str
    apex_scores: Dict[str, float]
    competitor_scores: Dict[str, Dict[str, float]]
    head_to_head: Dict[str, Dict[str, Any]]
    overall_ranking: List[Tuple[str, float]]
    stability: Dict[str, float]

# ============================================================
# Persistence
# ============================================================

def save_json(data: Any, path: Path):
    ensure_dirs()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str, ensure_ascii=False)

def load_json(path: Path) -> Optional[Any]:
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def save_results(results: List[TestResult], report_type: str = "full"):
    ensure_dirs()
    data = {
        "report_type": report_type,
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tests": len(results),
        "results": [asdict(r) for r in results]
    }
    save_json(data, RESULTS_DIR / "latest.json")
    ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    save_json(data, HISTORY_DIR / f"run-{ts}.json")

def load_previous_results() -> Optional[List[TestResult]]:
    data = load_json(RESULTS_DIR / "latest.json")
    if not data:
        return None
    try:
        return [TestResult(**r) for r in data["results"]]
    except Exception:
        return None

# ============================================================
# Effort/Assurance Quality Axes (from ARIS)
# ============================================================

EFFORT_LEVELS = {
    "minimal": {"rounds": 3, "metrics": CORE_METRICS[:4], "tests_per_round": 5},
    "standard": {"rounds": 5, "metrics": CORE_METRICS, "tests_per_round": 10},
    "thorough": {"rounds": 10, "metrics": ALL_METRICS, "tests_per_round": 20},
    "exhaustive": {"rounds": 20, "metrics": FULL_METRICS, "tests_per_round": 50}
}
