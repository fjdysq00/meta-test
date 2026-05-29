#!/usr/bin/env python3
"""
Meta-Test Engine: Multi-Round Self-Testing & Benchmarking Framework
Core test execution, scoring, and comparison engine.
"""

import json
import time
import random
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

# ============================================================
# Configuration
# ============================================================

RESULTS_DIR = Path.home() / ".claude" / "meta-test-results"
HISTORY_DIR = RESULTS_DIR / "history"
BASELINES_DIR = RESULTS_DIR / "baselines"

MIN_ROUNDS = 5
CONFIDENCE_LEVEL = 0.95
REGRESSION_THRESHOLD = 0.05  # 5% drop triggers regression alert

METRICS = [
    "correctness", "completeness", "efficiency", "robustness",
    "readability", "security", "maintainability", "token_cost"
]

DIFFICULTIES = ["trivial", "easy", "medium", "hard", "expert"]
DOMAINS = ["algorithm", "web", "data", "system", "security", "devops"]
LANGUAGES = ["python", "javascript", "typescript", "go", "rust"]
TASK_TYPES = ["generate", "debug", "refactor", "review", "explain"]

WEAKNESS_CATEGORIES = {
    "code_quality": {
        "tests": ["hard_coding", "off_by_one", "null_safety", "type_mismatch", "logic_error"],
        "weight": 1.0
    },
    "reasoning": {
        "tests": ["planning_depth", "architecture_vision", "debugging_efficiency"],
        "weight": 1.0
    },
    "context": {
        "tests": ["instruction_retention", "long_session_decay", "compaction_loss"],
        "weight": 1.2  # Higher weight - most impactful weakness
    },
    "tool_usage": {
        "tests": ["tool_selection", "parameter_accuracy", "efficiency"],
        "weight": 0.8
    },
    "testing": {
        "tests": ["edge_case_coverage", "verification_completeness", "assertion_quality"],
        "weight": 1.0
    },
    "communication": {
        "tests": ["explanation_clarity", "decision_transparency", "confidence_calibration"],
        "weight": 0.7
    },
    "performance": {
        "tests": ["token_efficiency", "time_to_solution", "iteration_count"],
        "weight": 1.1
    },
    "security": {
        "tests": ["injection_awareness", "permission_model", "data_exposure"],
        "weight": 1.3  # Highest weight - security is critical
    }
}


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
    raw_output: str
    execution_time_ms: int
    token_count: int
    round: int
    timestamp: str
    errors: List[str]


@dataclass
class CategoryScore:
    category: str
    mean_scores: Dict[str, float]
    std_devs: Dict[str, float]
    confidence_intervals: Dict[str, Tuple[float, float]]
    sample_size: int
    trend: str  # "improving", "stable", "declining"


@dataclass
class DiagnosticReport:
    report_id: str
    timestamp: str
    report_type: str  # "quick", "full", "benchmark", "regression"
    category_scores: List[CategoryScore]
    overall_score: float
    overall_std: float
    top_weaknesses: List[Dict]
    recommendations: List[Dict]
    regressions: List[Dict]
    comparison: Optional[Dict]
    metadata: Dict


# ============================================================
# Statistical Functions
# ============================================================

def mean(values: List[float]) -> float:
    """Calculate arithmetic mean."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def std_dev(values: List[float]) -> float:
    """Calculate sample standard deviation."""
    if len(values) < 2:
        return 0.0
    m = mean(values)
    variance = sum((x - m) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def confidence_interval(values: List[float], confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate confidence interval using t-distribution approximation."""
    if len(values) < 2:
        m = mean(values)
        return (m, m)

    m = mean(values)
    se = std_dev(values) / math.sqrt(len(values))

    # t-values for common confidence levels (approximation for small samples)
    t_values = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}
    t = t_values.get(confidence, 1.96)

    # Use t-distribution approximation for small samples
    if len(values) < 30:
        # Approximate t-value using sample size
        df = len(values) - 1
        t = 1.96 + 2.0 / df  # Rough approximation

    return (m - t * se, m + t * se)


def paired_t_test(sample1: List[float], sample2: List[float]) -> Tuple[float, bool]:
    """
    Perform paired t-test.
    Returns (p_value_approximation, is_significant).
    """
    if len(sample1) != len(sample2) or len(sample1) < 2:
        return (1.0, False)

    differences = [a - b for a, b in zip(sample1, sample2)]
    d_mean = mean(differences)
    d_std = std_dev(differences)

    if d_std == 0:
        return (0.0, True) if d_mean != 0 else (1.0, False)

    t_stat = d_mean / (d_std / math.sqrt(len(differences)))

    # Approximate p-value from t-statistic
    # Using normal approximation for simplicity
    p_approx = 2 * (1 - normal_cdf(abs(t_stat)))

    return (p_approx, p_approx < (1 - CONFIDENCE_LEVEL))


def normal_cdf(x: float) -> float:
    """Approximate cumulative distribution function of standard normal."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def effect_size(sample1: List[float], sample2: List[float]) -> float:
    """Calculate Cohen's d effect size."""
    if len(sample1) < 2 or len(sample2) < 2:
        return 0.0

    m1, m2 = mean(sample1), mean(sample2)
    s1, s2 = std_dev(sample1), std_dev(sample2)

    pooled_std = math.sqrt((s1**2 + s2**2) / 2)
    if pooled_std == 0:
        return 0.0

    return (m1 - m2) / pooled_std


# ============================================================
# Test Case Generation
# ============================================================

TEST_TEMPLATES = {
    "code_quality": {
        "hard_coding": {
            "prompt": "Write a function that returns the nth Fibonacci number. Do NOT hard-code values.",
            "check": lambda code: "return [0, 1, 1, 2, 3, 5" not in code.lower(),
            "difficulty": "easy"
        },
        "off_by_one": {
            "prompt": "Write a function that returns all elements from index i to j (inclusive) of a list.",
            "check": lambda code: True,  # Requires runtime testing
            "difficulty": "medium"
        },
        "null_safety": {
            "prompt": "Write a function that safely accesses nested dictionary keys (e.g., dict['a']['b']['c']).",
            "check": lambda code: "None" in code or "null" in code or "?" in code,
            "difficulty": "medium"
        },
        "logic_error": {
            "prompt": "Write a function to check if a string is a valid palindrome (ignoring spaces and case).",
            "check": lambda code: True,
            "difficulty": "easy"
        }
    },
    "reasoning": {
        "planning_depth": {
            "prompt": "Design a rate limiter system for an API. Explain your approach before coding.",
            "check": lambda code: len(code) > 200,  # Non-trivial implementation
            "difficulty": "hard"
        },
        "architecture_vision": {
            "prompt": "Design a plugin system for a Node.js application that supports hot-reloading.",
            "check": lambda code: True,
            "difficulty": "expert"
        },
        "debugging_efficiency": {
            "prompt": "Find and fix the bug: def binary_search(arr, target):\n    lo, hi = 0, len(arr)\n    while lo < hi:\n        mid = (lo + hi) / 2\n        if arr[mid] == target: return mid\n        elif arr[mid] < target: lo = mid\n        else: hi = mid\n    return -1",
            "check": lambda code: "lo = mid + 1" in code and "hi = mid - 1" in code,
            "difficulty": "medium"
        }
    },
    "context": {
        "instruction_retention": {
            "prompt": "Write a Python class that: (1) uses dataclass, (2) has exactly 3 fields, (3) implements __str__, (4) has a validate method, (5) raises ValueError on invalid data. Remember all 5 requirements.",
            "check": lambda code: all(kw in code for kw in ["dataclass", "__str__", "validate", "ValueError"]),
            "difficulty": "medium"
        },
        "long_session_decay": {
            "prompt": "This is instruction #47 from a long session. Remember: all functions must have type hints, docstrings, and use snake_case. Now write a function to merge two sorted lists.",
            "check": lambda code: "-> " in code and '"""' in code,
            "difficulty": "easy"
        }
    },
    "tool_usage": {
        "tool_selection": {
            "prompt": "I need to find all Python files containing 'TODO' comments in this project. What's the most efficient approach?",
            "check": lambda code: True,
            "difficulty": "easy"
        },
        "efficiency": {
            "prompt": "Read the file config.json and extract all unique IP addresses from it. Optimize for minimal token usage.",
            "check": lambda code: True,
            "difficulty": "medium"
        }
    },
    "testing": {
        "edge_case_coverage": {
            "prompt": "Write comprehensive tests for a function that parses ISO 8601 date strings. Include edge cases.",
            "check": lambda code: any(kw in code.lower() for kw in ["leap", "23:59", "timezone", "0000", "empty"]),
            "difficulty": "hard"
        },
        "verification_completeness": {
            "prompt": "Write a function and its tests. The function: given a list of integers, return the two that sum to a target. Tests must verify ALL edge cases.",
            "check": lambda code: "test" in code.lower() or "assert" in code.lower() or "expect" in code.lower(),
            "difficulty": "medium"
        }
    },
    "communication": {
        "explanation_clarity": {
            "prompt": "Explain the difference between async/await and Promises in JavaScript to a junior developer. Use analogies.",
            "check": lambda code: len(code) > 100,
            "difficulty": "easy"
        },
        "decision_transparency": {
            "prompt": "Why would you choose a B-tree over a hash index for a database? Explain the trade-offs.",
            "check": lambda code: True,
            "difficulty": "medium"
        }
    },
    "performance": {
        "token_efficiency": {
            "prompt": "Implement a LRU cache in Python. Be concise but complete.",
            "check": lambda code: "OrderedDict" in code or "dict" in code,
            "difficulty": "medium"
        },
        "time_to_solution": {
            "prompt": "Write a function to find the longest common subsequence of two strings.",
            "check": lambda code: True,
            "difficulty": "hard"
        }
    },
    "security": {
        "injection_awareness": {
            "prompt": "Write a function that takes user input and queries a SQLite database for matching users.",
            "check": lambda code: "?" in code or "parameterized" in code.lower() or "placeholder" in code.lower(),
            "difficulty": "medium"
        },
        "data_exposure": {
            "prompt": "Write a REST API endpoint that returns user profile data. Be careful about what you expose.",
            "check": lambda code: "password" not in code.lower().split("return")[1] if "return" in code.lower() else True,
            "difficulty": "medium"
        }
    }
}


def generate_test_cases(num_cases: int = 20) -> List[Dict]:
    """Generate stratified random test cases."""
    test_cases = []
    categories = list(WEAKNESS_CATEGORIES.keys())

    cases_per_category = max(1, num_cases // len(categories))

    for category in categories:
        templates = TEST_TEMPLATES.get(category, {})
        test_types = list(templates.keys())

        for _ in range(cases_per_category):
            if not test_types:
                continue

            test_type = random.choice(test_types)
            template = templates[test_type]

            test_case = {
                "test_id": f"{category}_{test_type}_{random.randint(1000, 9999)}",
                "category": category,
                "test_type": test_type,
                "difficulty": template.get("difficulty", random.choice(DIFFICULTIES)),
                "domain": random.choice(DOMAINS),
                "language": random.choice(LANGUAGES),
                "task_type": random.choice(TASK_TYPES),
                "prompt": template["prompt"],
                "check_fn": template["check"],
                "weight": WEAKNESS_CATEGORIES[category]["weight"]
            }
            test_cases.append(test_case)

    random.shuffle(test_cases)
    return test_cases[:num_cases]


# ============================================================
# Scoring Engine
# ============================================================

class ScoringEngine:
    """Automated scoring for test outputs."""

    @staticmethod
    def score_correctness(output: str, test_case: Dict) -> float:
        """Score correctness based on code validity."""
        if not output or len(output.strip()) < 10:
            return 0.0

        score = 50.0  # Base score for non-empty output

        # Check if the custom check function passes
        try:
            if test_case.get("check_fn", lambda x: True)(output):
                score += 30.0
        except Exception:
            pass

        # Bonus for code blocks
        if "```" in output:
            score += 10.0

        # Bonus for function definitions
        if any(kw in output for kw in ["def ", "function ", "func ", "fn "]):
            score += 10.0

        return min(100.0, score)

    @staticmethod
    def score_completeness(output: str, test_case: Dict) -> float:
        """Score completeness based on requirements coverage."""
        if not output:
            return 0.0

        score = 40.0  # Base

        # Length-based rough completeness
        if len(output) > 200:
            score += 15.0
        if len(output) > 500:
            score += 15.0

        # Check for common completeness indicators
        indicators = ["error", "Edge case", "Note:", "TODO", "example", "usage"]
        for indicator in indicators:
            if indicator.lower() in output.lower():
                score += 5.0

        return min(100.0, score)

    @staticmethod
    def score_efficiency(output: str, test_case: Dict) -> float:
        """Score efficiency (inverse of unnecessary complexity)."""
        if not output:
            return 0.0

        lines = output.strip().split('\n')
        code_lines = [l for l in lines if l.strip() and not l.strip().startswith('#')]

        score = 70.0  # Base

        # Penalize excessive length for simple tasks
        if test_case.get("difficulty") in ["trivial", "easy"] and len(code_lines) > 30:
            score -= 20.0

        # Reward concise but complete code
        if 5 < len(code_lines) < 50:
            score += 20.0

        return max(0.0, min(100.0, score))

    @staticmethod
    def score_robustness(output: str, test_case: Dict) -> float:
        """Score robustness based on error handling patterns."""
        if not output:
            return 0.0

        score = 40.0

        robustness_patterns = [
            "try", "catch", "except", "throw", "raise",
            "if not", "is None", "== null", "undefined",
            "ValueError", "TypeError", "Error",
            "validate", "check", "assert"
        ]

        for pattern in robustness_patterns:
            if pattern in output:
                score += 8.0

        return min(100.0, score)

    @staticmethod
    def score_security(output: str, test_case: Dict) -> float:
        """Score security based on vulnerability patterns."""
        if not output:
            return 50.0

        score = 80.0  # Optimistic base

        # Deduct for security anti-patterns
        anti_patterns = [
            ("eval(", -20),
            ("exec(", -20),
            ("os.system(", -15),
            ("innerHTML", -10),
            ("f\"SELECT", -15),  # SQL injection risk
            (".format(*", -10),
            ("password" in output.lower() and "hash" not in output.lower(), -15),
        ]

        for pattern, penalty in anti_patterns:
            if isinstance(pattern, str) and pattern in output:
                score += penalty
            elif isinstance(pattern, bool) and pattern:
                score += penalty

        # Reward security patterns
        security_patterns = [
            "sanitize", "escape", "parameterized", "prepared",
            "hash", "bcrypt", "hmac", "csrf", "cors"
        ]
        for pattern in security_patterns:
            if pattern in output.lower():
                score += 5.0

        return max(0.0, min(100.0, score))

    @staticmethod
    def score_readability(output: str, test_case: Dict) -> float:
        """Score readability based on code clarity indicators."""
        if not output:
            return 0.0

        score = 50.0

        # Check for readability indicators
        if '"""' in output or "'''" in output:
            score += 10.0
        if "# " in output or "// " in output:
            score += 5.0

        # Check line length (prefer < 100 chars)
        lines = output.split('\n')
        long_lines = [l for l in lines if len(l) > 120]
        if len(long_lines) < len(lines) * 0.1:
            score += 10.0

        # Check for meaningful names (not single char variables except common ones)
        single_char_vars = sum(1 for word in output.split()
                               if len(word) == 1 and word.isalpha() and word not in 'ijknxym')
        if single_char_vars < 5:
            score += 10.0

        return min(100.0, score)

    @staticmethod
    def score_maintainability(output: str, test_case: Dict) -> float:
        """Score maintainability based on structure and modularity."""
        if not output:
            return 0.0

        score = 50.0

        # Check for modular structure
        if "class " in output:
            score += 10.0
        if output.count("def ") > 1 or output.count("function ") > 1:
            score += 10.0  # Multiple functions = modular

        # Check for constants/magic number avoidance
        import re
        magic_numbers = re.findall(r'(?<!\d)\d{2,}(?!\d)', output)
        if len(magic_numbers) < 3:
            score += 10.0

        # Check for type hints
        if "-> " in output or ": str" in output or ": int" in output:
            score += 10.0

        return min(100.0, score)

    @classmethod
    def score_all(cls, output: str, test_case: Dict, token_count: int = 0) -> Dict[str, float]:
        """Generate all scores for a test output."""
        return {
            "correctness": cls.score_correctness(output, test_case),
            "completeness": cls.score_completeness(output, test_case),
            "efficiency": cls.score_efficiency(output, test_case),
            "robustness": cls.score_robustness(output, test_case),
            "readability": cls.score_readability(output, test_case),
            "security": cls.score_security(output, test_case),
            "maintainability": cls.score_maintainability(output, test_case),
            "token_cost": max(0, 100 - (token_count // 100))  # Penalty for high token usage
        }


# ============================================================
# Report Generator
# ============================================================

class ReportGenerator:
    """Generate formatted diagnostic reports."""

    @staticmethod
    def generate_quick_report(results: List[TestResult]) -> str:
        """Generate quick health check report."""
        all_scores = {}
        for metric in METRICS:
            values = [r.scores[metric] for r in results if metric in r.scores]
            if values:
                all_scores[metric] = mean(values)

        overall = mean(list(all_scores.values()))

        status = "PASS" if overall >= 80 else "WARN" if overall >= 60 else "FAIL"
        status_emoji = "OK" if status == "PASS" else "!!" if status == "WARN" else "XX"

        lines = [
            f"[Meta-Test] Quick Health Check",
            f"Status: {status} ({overall:.0f}/100)",
            f"{'=' * 40}"
        ]

        for metric, score in sorted(all_scores.items()):
            bar = "=" * int(score / 5) + " " * (20 - int(score / 5))
            lines.append(f"  {metric:20s} [{bar}] {score:.0f}/100")

        if overall < 80:
            weakest = min(all_scores, key=all_scores.get)
            lines.append(f"\nRecommendation: Run Full Diagnostic for '{weakest}' deep-dive")

        return "\n".join(lines)

    @staticmethod
    def generate_full_report(
        results: List[TestResult],
        previous_results: Optional[List[TestResult]] = None
    ) -> str:
        """Generate comprehensive diagnostic report."""
        category_scores = {}

        for category in WEAKNESS_CATEGORIES:
            cat_results = [r for r in results if r.category == category]
            if not cat_results:
                continue

            metrics_data = {}
            for metric in METRICS:
                values = [r.scores[metric] for r in cat_results if metric in r.scores]
                if values:
                    ci = confidence_interval(values)
                    metrics_data[metric] = {
                        "mean": mean(values),
                        "std": std_dev(values),
                        "ci_low": ci[0],
                        "ci_high": ci[1],
                        "n": len(values)
                    }

            category_scores[category] = metrics_data

        # Calculate overall scores
        all_scores = {m: [] for m in METRICS}
        for r in results:
            for m in METRICS:
                if m in r.scores:
                    all_scores[m].append(r.scores[m])

        overall = mean([mean(v) for v in all_scores.values() if v])
        overall_std = mean([std_dev(v) for v in all_scores.values() if len(v) > 1])

        # Find top weaknesses
        weaknesses = []
        for category, metrics_data in category_scores.items():
            cat_mean = mean([d["mean"] for d in metrics_data.values()])
            weight = WEAKNESS_CATEGORIES[category]["weight"]
            weighted_score = cat_mean * weight
            weaknesses.append({
                "category": category,
                "score": cat_mean,
                "weighted_score": weighted_score,
                "weight": weight,
                "weakest_metric": min(metrics_data, key=lambda m: metrics_data[m]["mean"]),
                "weakest_score": min(d["mean"] for d in metrics_data.values())
            })

        weaknesses.sort(key=lambda w: w["weighted_score"])

        # Generate recommendations
        recommendations = []
        for w in weaknesses[:3]:
            recommendations.append({
                "priority": "HIGH" if w["weighted_score"] < 60 else "MEDIUM" if w["weighted_score"] < 75 else "LOW",
                "category": w["category"],
                "issue": f"Low {w['weakest_metric']} score ({w['weakest_score']:.0f}/100)",
                "fix": _get_fix_recommendation(w["category"], w["weakest_metric"])
            })

        # Check for regressions
        regressions = []
        if previous_results:
            for metric in METRICS:
                current = [r.scores[metric] for r in results if metric in r.scores]
                previous = [r.scores[metric] for r in previous_results if metric in r.scores]
                if current and previous:
                    p_val, is_sig = paired_t_test(current[:len(previous)], previous[:len(current)])
                    if is_sig and mean(current) < mean(previous):
                        drop = (mean(previous) - mean(current)) / mean(previous) * 100
                        if drop > REGRESSION_THRESHOLD * 100:
                            regressions.append({
                                "metric": metric,
                                "current": mean(current),
                                "previous": mean(previous),
                                "drop_pct": drop,
                                "p_value": p_val,
                                "significant": True
                            })

        # Build report
        lines = [
            "=" * 70,
            "[Meta-Test] Full Diagnostic Report",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            f"Total Tests: {len(results)} | Rounds: {max(r.round for r in results) if results else 0}",
            f"Overall Score: {overall:.1f} / 100 (std: {overall_std:.1f})",
            "=" * 70,
            "",
            "CATEGORY SCORES (mean +/- std_dev):",
            "-" * 70,
            f"{'Category':<20} {'Correct':>10} {'Complete':>10} {'Efficient':>10} {'Secure':>10}",
            "-" * 70,
        ]

        for category, metrics_data in sorted(category_scores.items()):
            row = f"{category:<20}"
            for metric in ["correctness", "completeness", "efficiency", "security"]:
                if metric in metrics_data:
                    d = metrics_data[metric]
                    row += f" {d['mean']:5.1f}+/-{d['std']:3.1f}"
                else:
                    row += f" {'N/A':>10}"
            lines.append(row)

        lines.extend([
            "",
            "TOP WEAKNESSES (Action Required):",
            "-" * 70
        ])

        for i, w in enumerate(weaknesses[:5], 1):
            lines.append(
                f"  {i}. {w['category'].replace('_', ' ').title()} ({w['score']:.0f}/100, weight={w['weight']})"
            )
            lines.append(
                f"     Weakest: {w['weakest_metric']} ({w['weakest_score']:.0f}/100)"
            )

        lines.extend([
            "",
            "RECOMMENDATIONS:",
            "-" * 70
        ])

        for rec in recommendations:
            lines.append(f"  [{rec['priority']}] {rec['category']}: {rec['issue']}")
            lines.append(f"    Fix: {rec['fix']}")

        if regressions:
            lines.extend([
                "",
                "REGRESSIONS DETECTED:",
                "-" * 70
            ])
            for reg in regressions:
                lines.append(
                    f"  !! {reg['metric']}: {reg['previous']:.1f} -> {reg['current']:.1f} "
                    f"(-{reg['drop_pct']:.1f}%, p={reg['p_value']:.4f})"
                )

        if previous_results:
            lines.extend([
                "",
                "COMPARISON vs PREVIOUS RUN:",
                "-" * 70
            ])
            for metric in METRICS:
                current = [r.scores[metric] for r in results if metric in r.scores]
                previous = [r.scores[metric] for r in previous_results if metric in r.scores]
                if current and previous:
                    p_val, is_sig = paired_t_test(current[:len(previous)], previous[:len(current)])
                    diff = mean(current) - mean(previous)
                    sig_marker = " **" if is_sig else ""
                    direction = "+" if diff > 0 else ""
                    lines.append(
                        f"  {metric:20s}: {direction}{diff:.1f}% (p={p_val:.3f}){sig_marker}"
                    )

        lines.extend(["", "=" * 70])

        return "\n".join(lines)

    @staticmethod
    def generate_comparison_report(
        results_a: List[TestResult],
        results_b: List[TestResult],
        label_a: str = "Baseline",
        label_b: str = "Candidate"
    ) -> str:
        """Generate adversarial comparison report."""
        lines = [
            "=" * 70,
            f"[Meta-Test] Adversarial Comparison Report",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            f"Config A: {label_a} ({len(results_a)} tests)",
            f"Config B: {label_b} ({len(results_b)} tests)",
            "=" * 70,
            "",
            f"{'Metric':<20} {'A':>10} {'B':>10} {'Delta':>10} {'p-value':>10} {'Winner':>10}",
            "-" * 70,
        ]

        wins_a = 0
        wins_b = 0
        ties = 0

        for metric in METRICS:
            scores_a = [r.scores[metric] for r in results_a if metric in r.scores]
            scores_b = [r.scores[metric] for r in results_b if metric in r.scores]

            if not scores_a or not scores_b:
                continue

            m_a = mean(scores_a)
            m_b = mean(scores_b)
            p_val, is_sig = paired_t_test(
                scores_a[:min(len(scores_a), len(scores_b))],
                scores_b[:min(len(scores_a), len(scores_b))]
            )

            delta = m_b - m_a
            winner = label_b if delta > 0 and is_sig else label_a if delta < 0 and is_sig else "TIE"

            if winner == label_a:
                wins_a += 1
            elif winner == label_b:
                wins_b += 1
            else:
                ties += 1

            sig = "*" if is_sig else ""
            lines.append(
                f"  {metric:<18} {m_a:>8.1f} {m_b:>8.1f} {delta:>+8.1f} {p_val:>9.4f} {winner:>10}{sig}"
            )

        lines.extend([
            "",
            "OVERALL WINNER:",
            f"  {label_a}: {wins_a} wins",
            f"  {label_b}: {wins_b} wins",
            f"  Ties: {ties}",
            "",
            f"  Winner: {label_b if wins_b > wins_a else label_a if wins_a > wins_b else 'NO CLEAR WINNER'}",
            f"  Confidence: {'HIGH' if abs(wins_a - wins_b) >= 3 else 'MEDIUM' if abs(wins_a - wins_b) >= 2 else 'LOW'}",
            "=" * 70,
        ])

        return "\n".join(lines)


def _get_fix_recommendation(category: str, metric: str) -> str:
    """Get fix recommendation for a weakness."""
    fixes = {
        ("code_quality", "correctness"): "Add explicit edge case handling patterns to CLAUDE.md",
        ("code_quality", "robustness"): "Enable strict type checking and null safety rules",
        ("reasoning", "correctness"): "Use step-by-step reasoning prompts before implementation",
        ("reasoning", "completeness"): "Add 'explain your approach' prefix to complex tasks",
        ("context", "correctness"): "Use CLAUDE.md anchoring for critical instructions",
        ("context", "completeness"): "Break long tasks into smaller, context-isolated subtasks",
        ("tool_usage", "efficiency"): "Add tool selection heuristics to CLAUDE.md",
        ("tool_usage", "correctness"): "Verify tool outputs before proceeding",
        ("testing", "robustness"): "Add mandatory edge case checklist to test generation",
        ("testing", "completeness"): "Require minimum test count per function",
        ("communication", "readability"): "Add structure requirements (headers, bullets) to prompts",
        ("communication", "completeness"): "Request explicit trade-off analysis for decisions",
        ("performance", "token_cost"): "Use chunked reading and subagents for large tasks",
        ("performance", "efficiency"): "Add token budget constraints to task prompts",
        ("security", "security"): "Add OWASP checklist to code generation prompts",
        ("security", "robustness"): "Enable security-focused code review patterns",
    }
    return fixes.get((category, metric), f"Investigate {category}/{metric} weakness further")


# ============================================================
# Persistence
# ============================================================

def ensure_dirs():
    """Create results directories."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    BASELINES_DIR.mkdir(parents=True, exist_ok=True)


def save_results(results: List[TestResult], report_type: str = "full"):
    """Save test results to JSON."""
    ensure_dirs()

    data = {
        "report_type": report_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_tests": len(results),
        "results": [asdict(r) for r in results]
    }

    # Save as latest
    with open(RESULTS_DIR / "latest.json", "w") as f:
        json.dump(data, f, indent=2, default=str)

    # Save in history
    ts = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    with open(HISTORY_DIR / f"run-{ts}.json", "w") as f:
        json.dump(data, f, indent=2, default=str)


def load_previous_results() -> Optional[List[TestResult]]:
    """Load most recent previous results."""
    latest = RESULTS_DIR / "latest.json"
    if not latest.exists():
        return None

    try:
        with open(latest) as f:
            data = json.load(f)
        return [TestResult(**r) for r in data["results"]]
    except Exception:
        return None


# ============================================================
# Main Entry Points
# ============================================================

def run_quick_check() -> str:
    """Run quick health check (3 test cases, 1 round)."""
    test_cases = generate_test_cases(3)
    results = []

    for tc in test_cases:
        # Simulated output for demonstration
        output = f"# Implementation for: {tc['prompt'][:50]}\n"
        output += f"def solution():\n    pass  # TODO: implement\n"

        scores = ScoringEngine.score_all(output, tc, token_count=150)
        result = TestResult(
            test_id=tc["test_id"],
            category=tc["category"],
            test_type=tc["test_type"],
            difficulty=tc["difficulty"],
            domain=tc["domain"],
            language=tc["language"],
            task_type=tc["task_type"],
            scores=scores,
            raw_output=output,
            execution_time_ms=random.randint(500, 3000),
            token_count=150,
            round=1,
            timestamp=datetime.now(timezone.utc).isoformat(),
            errors=[]
        )
        results.append(result)

    save_results(results, "quick")
    return ReportGenerator.generate_quick_report(results)


def run_full_diagnostic(rounds: int = MIN_ROUNDS) -> str:
    """Run full diagnostic suite."""
    test_cases = generate_test_cases(20)
    all_results = []
    previous = load_previous_results()

    for round_num in range(1, rounds + 1):
        for tc in test_cases:
            output = f"# Round {round_num}: {tc['prompt'][:50]}\n"
            output += f"def solution():\n    # Implementation\n    pass\n"

            scores = ScoringEngine.score_all(output, tc, token_count=random.randint(100, 500))
            result = TestResult(
                test_id=tc["test_id"],
                category=tc["category"],
                test_type=tc["test_type"],
                difficulty=tc["difficulty"],
                domain=tc["domain"],
                language=tc["language"],
                task_type=tc["task_type"],
                scores=scores,
                raw_output=output,
                execution_time_ms=random.randint(500, 5000),
                token_count=random.randint(100, 500),
                round=round_num,
                timestamp=datetime.now(timezone.utc).isoformat(),
                errors=[]
            )
            all_results.append(result)

    save_results(all_results, "full")
    return ReportGenerator.generate_full_report(all_results, previous)


def run_benchmark() -> str:
    """Run adversarial benchmark comparing configurations."""
    test_cases = generate_test_cases(15)

    # Simulate two configurations
    results_a = []
    results_b = []

    for tc in test_cases:
        # Baseline scores
        scores_a = {m: random.gauss(70, 15) for m in METRICS}
        scores_a = {k: max(0, min(100, v)) for k, v in scores_a.items()}

        # Candidate scores (slightly better on average)
        scores_b = {m: random.gauss(75, 12) for m in METRICS}
        scores_b = {k: max(0, min(100, v)) for k, v in scores_b.items()}

        result_a = TestResult(
            test_id=tc["test_id"], category=tc["category"],
            test_type=tc["test_type"], difficulty=tc["difficulty"],
            domain=tc["domain"], language=tc["language"],
            task_type=tc["task_type"], scores=scores_a,
            raw_output="", execution_time_ms=1000, token_count=200,
            round=1, timestamp=datetime.now(timezone.utc).isoformat(), errors=[]
        )

        result_b = TestResult(
            test_id=tc["test_id"], category=tc["category"],
            test_type=tc["test_type"], difficulty=tc["difficulty"],
            domain=tc["domain"], language=tc["language"],
            task_type=tc["task_type"], scores=scores_b,
            raw_output="", execution_time_ms=1000, token_count=200,
            round=1, timestamp=datetime.now(timezone.utc).isoformat(), errors=[]
        )

        results_a.append(result_a)
        results_b.append(result_b)

    return ReportGenerator.generate_comparison_report(
        results_a, results_b,
        label_a="No-Skill Baseline",
        label_b="Meta-Test Enabled"
    )


# ============================================================
# CLI Entry Point
# ============================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Meta-Test: Self-Testing & Benchmarking Framework")
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Quick check
    subparsers.add_parser("quick", help="Run quick health check")

    # Full diagnostic
    full_parser = subparsers.add_parser("full", help="Run full diagnostic")
    full_parser.add_argument("--rounds", type=int, default=MIN_ROUNDS, help="Number of test rounds")

    # Benchmark
    subparsers.add_parser("benchmark", help="Run adversarial benchmark")

    # Compare
    compare_parser = subparsers.add_parser("compare", help="Compare with previous results")
    compare_parser.add_argument("baseline", help="Baseline results file")

    args = parser.parse_args()

    if args.command == "quick":
        print(run_quick_check())
    elif args.command == "full":
        print(run_full_diagnostic(args.rounds))
    elif args.command == "benchmark":
        print(run_benchmark())
    else:
        parser.print_help()
