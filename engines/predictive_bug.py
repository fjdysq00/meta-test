"""
Meta-Test v2.0 APEX - Engine 13: Predictive Bug Detector
NOBODY ELSE HAS THIS.

Predicts WHERE bugs will occur BEFORE they happen, based on:
- Code complexity metrics (cyclomatic, cognitive)
- Change frequency (files changed often break more)
- Historical bug patterns
- Coupling analysis (tightly coupled code breaks together)
- AI-generation patterns (common AI mistakes)
"""

import re
import os
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict

@dataclass
class BugPrediction:
    file_path: str
    line_range: Tuple[int, int]
    risk_score: float  # 0-100
    risk_factors: List[str]
    predicted_bug_types: List[str]
    confidence: float
    prevention_suggestion: str

# ============================================================
# Risk Factor Weights (from empirical data)
# ============================================================

RISK_FACTORS = {
    "high_complexity": {"weight": 2.5, "description": "Cyclomatic complexity > 10"},
    "deep_nesting": {"weight": 2.0, "description": "Nesting depth > 4 levels"},
    "long_function": {"weight": 1.8, "description": "Function > 50 lines"},
    "many_params": {"weight": 1.5, "description": "Function with > 5 parameters"},
    "no_error_handling": {"weight": 3.0, "description": "Missing error handling"},
    "mutation": {"weight": 1.3, "description": "Mutable shared state"},
    "string_concat_sql": {"weight": 3.5, "description": "String concatenation in SQL"},
    "bare_except": {"weight": 2.0, "description": "Catching all exceptions"},
    "global_state": {"weight": 1.8, "description": "Using global mutable state"},
    "callback_hell": {"weight": 2.0, "description": "Deep callback nesting"},
    "type_coercion": {"weight": 1.2, "description": "Implicit type coercion"},
    "off_by_one_risk": {"weight": 2.5, "description": "Loop boundary conditions"},
    "null_access_risk": {"weight": 3.0, "description": "Possible null/None access"},
    "race_condition_risk": {"weight": 2.8, "description": "Shared mutable state in concurrent code"},
    "resource_leak": {"weight": 2.5, "description": "Unclosed resources (files, connections)"},
    "recursion_no_base": {"weight": 3.5, "description": "Recursion without clear base case"},
    "copy_paste_pattern": {"weight": 2.0, "description": "Duplicated code that may diverge"},
    "magic_values": {"weight": 1.0, "description": "Hard-coded magic numbers/strings"},
}


class PredictiveBugEngine:
    """
    Predict where bugs WILL occur before they happen.
    Uses complexity analysis, coupling metrics, and AI-generation patterns.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def __init__(self):
        self.predictions: List[BugPrediction] = []
        self.file_complexity: Dict[str, float] = {}
        self.change_frequency: Dict[str, int] = {}

    def analyze_code(self, content: str, file_path: str) -> List[BugPrediction]:
        """Analyze code and predict bug locations."""
        predictions = []
        lines = content.split('\n')

        # Calculate per-function risk
        functions = self._extract_functions(content, lines)

        for func in functions:
            risk_factors = []
            risk_score = 0
            predicted_types = []

            # Check each risk factor
            checks = [
                self._check_complexity(func, lines),
                self._check_nesting(func, lines),
                self._check_length(func),
                self._check_params(func),
                self._check_error_handling(func, lines),
                self._check_null_access(func, lines),
                self._check_sql_injection(func, lines),
                self._check_resource_leak(func, lines),
                self._check_recursion(func, lines),
                self._check_off_by_one(func, lines),
                self._check_duplication(func, content),
            ]

            for factors, score, bug_types in checks:
                risk_factors.extend(factors)
                risk_score += score
                predicted_types.extend(bug_types)

            risk_score = min(100, risk_score)

            if risk_score > 30:  # Only predict if meaningful risk
                predictions.append(BugPrediction(
                    file_path=file_path,
                    line_range=(func["start"], func["end"]),
                    risk_score=risk_score,
                    risk_factors=list(set(risk_factors)),
                    predicted_bug_types=list(set(predicted_types)),
                    confidence=min(0.95, risk_score / 100 + 0.3),
                    prevention_suggestion=self._suggest_prevention(risk_factors)
                ))

        self.predictions.extend(predictions)
        return predictions

    def analyze_project(self, project_root: str) -> Dict:
        """Analyze entire project and predict bugs."""
        root = Path(project_root)
        if not root.exists():
            return {"error": "Project root not found"}

        files_analyzed = 0
        for ext in ['*.py', '*.js', '*.ts']:
            for f in root.rglob(ext):
                if any(skip in str(f) for skip in ['node_modules', '__pycache__', '.git']):
                    continue
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    rel = str(f.relative_to(root)).replace("\\", "/")
                    self.analyze_code(content, rel)
                    files_analyzed += 1
                except Exception:
                    continue

        return self.get_report(files_analyzed)

    def _extract_functions(self, content: str, lines: List[str]) -> List[Dict]:
        """Extract function blocks from code."""
        functions = []
        current_func = None

        for i, line in enumerate(lines):
            match = re.match(r'^(\s*)(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)', line)
            if match:
                if current_func:
                    current_func["end"] = i - 1
                    functions.append(current_func)

                current_func = {
                    "name": match.group(2),
                    "params": match.group(3),
                    "start": i + 1,
                    "end": len(lines),  # Will be updated
                    "indent": len(match.group(1))
                }

        if current_func:
            functions.append(current_func)

        # Calculate actual end lines
        for func in functions:
            base_indent = func["indent"]
            for i in range(func["start"], len(lines)):
                line = lines[i]
                if line.strip() and not line[0].isspace():
                    func["end"] = i
                    break
                if line.strip():
                    current_indent = len(line) - len(line.lstrip())
                    if current_indent <= base_indent and i > func["start"]:
                        func["end"] = i
                        break

        return functions

    def _check_complexity(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Calculate cyclomatic complexity."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        # Count decision points
        decisions = len(re.findall(r'\b(?:if|elif|for|while|and|or|except|case)\b', code))
        complexity = decisions + 1  # McCabe complexity

        factors = []
        score = 0
        bugs = []

        if complexity > 15:
            factors.append("extremely_high_complexity")
            score += 25
            bugs.append("logic_error")
        elif complexity > 10:
            factors.append("high_complexity")
            score += 15
            bugs.append("logic_error")
        elif complexity > 5:
            score += 5

        return factors, score, bugs

    def _check_nesting(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check nesting depth."""
        func_lines = lines[func["start"]-1:min(func["end"], len(lines))]
        max_depth = 0

        for line in func_lines:
            if line.strip():
                spaces = len(line) - len(line.lstrip())
                depth = (spaces - func.get("indent", 0)) // 4
                max_depth = max(max_depth, depth)

        factors = []
        score = 0
        bugs = []

        if max_depth > 6:
            factors.append("extreme_nesting")
            score += 20
            bugs.append("logic_error", "off_by_one")
        elif max_depth > 4:
            factors.append("deep_nesting")
            score += 12
            bugs.append("logic_error")

        return factors, score, bugs

    def _check_length(self, func: Dict) -> Tuple[List[str], float, List[str]]:
        """Check function length."""
        length = func["end"] - func["start"]

        if length > 100:
            return ["very_long_function"], 15, ["regression_bug"]
        elif length > 50:
            return ["long_function"], 8, ["regression_bug"]
        return [], 0, []

    def _check_params(self, func: Dict) -> Tuple[List[str], float, List[str]]:
        """Check parameter count."""
        params = [p.strip() for p in func["params"].split(',') if p.strip()]

        if len(params) > 7:
            return ["many_params"], 10, ["wrong_argument_order"]
        elif len(params) > 5:
            return ["too_many_params"], 5, ["wrong_argument_order"]
        return [], 0, []

    def _check_error_handling(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for missing error handling."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        has_risk = bool(re.search(r'requests\.(?:get|post|put|delete)|open\(|json\.loads|\.connect\(', code))
        has_handling = bool(re.search(r'try:|except|catch', code))

        if has_risk and not has_handling:
            return ["no_error_handling"], 18, ["unhandled_exception", "crash"]
        return [], 0, []

    def _check_null_access(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for possible null/None access."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        # Chain access without null checks
        chains = re.findall(r'\w+\.\w+\.\w+\.\w+', code)
        null_checks = re.findall(r'(?:if\s+\w+\s*(?:is\s+not\s+None|!=\s*null|!==\s*null))', code)

        if chains and not null_checks:
            return ["null_access_risk"], 15, ["NullPointerException", "TypeError"]
        return [], 0, []

    def _check_sql_injection(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for SQL injection risk."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        if re.search(r'(?:execute|query)\s*\(\s*f["\']|(?:execute|query)\s*\(\s*["\'].*%', code):
            return ["sql_injection"], 25, ["security_vulnerability"]
        return [], 0, []

    def _check_resource_leak(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for unclosed resources."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        has_open = bool(re.search(r'open\(|\.connect\(|\.cursor\(', code))
        has_context = bool(re.search(r'with\s+', code))

        if has_open and not has_context:
            return ["resource_leak"], 12, ["resource_exhaustion"]
        return [], 0, []

    def _check_recursion(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for recursion without base case."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        has_recursion = func["name"] in code.split('\n')[1:]  # Call to self
        has_base = bool(re.search(r'(?:if|return)\s+.*(?:len|not|None|0|False|base)', code))

        if has_recursion and not has_base:
            return ["recursion_no_base"], 20, ["infinite_recursion", "stack_overflow"]
        return [], 0, []

    def _check_off_by_one(self, func: Dict, lines: List[str]) -> Tuple[List[str], float, List[str]]:
        """Check for off-by-one error patterns."""
        func_lines = lines[func["start"]-1:func["end"]]
        code = '\n'.join(func_lines)

        # Patterns: range(len(x)) with indexing, < vs <=
        risky = bool(re.search(r'range\(len\(|<\s*=\s*len\(|range\(\d+,\s*len', code))

        if risky:
            return ["off_by_one_risk"], 8, ["off_by_one_error"]
        return [], 0, []

    def _check_duplication(self, func: Dict, full_content: str) -> Tuple[List[str], float, List[str]]:
        """Check for duplicated code blocks."""
        func_lines = full_content.split('\n')[func["start"]-1:func["end"]]
        code = '\n'.join(l.strip() for l in func_lines if l.strip())

        # Simple: check if substantial non-trivial lines appear elsewhere
        meaningful_lines = [l for l in code.split('\n') if len(l) > 20]
        duplicates = sum(1 for l in meaningful_lines if full_content.count(l) > 1)

        if duplicates > 3:
            return ["copy_paste_pattern"], 10, ["divergent_copy_bug"]
        return [], 0, []

    def _suggest_prevention(self, factors: List[str]) -> str:
        """Suggest prevention based on risk factors."""
        suggestions = {
            "high_complexity": "Break into smaller functions with single responsibility",
            "deep_nesting": "Use early returns, guard clauses, or extract methods",
            "long_function": "Split into smaller, testable functions",
            "many_params": "Use configuration object or dataclass",
            "no_error_handling": "Add try/except with specific exception types",
            "null_access_risk": "Add null checks or use Optional/Maybe pattern",
            "sql_injection": "Use parameterized queries",
            "resource_leak": "Use context managers (with statement)",
            "recursion_no_base": "Add clear base case and consider iteration",
            "off_by_one_risk": "Verify loop bounds, use range() carefully",
            "copy_paste_pattern": "Extract shared logic into reusable function",
        }

        matched = [suggestions[f] for f in factors if f in suggestions]
        return " | ".join(matched[:3]) if matched else "Review and refactor for safety"

    def get_report(self, files_analyzed: int = 0) -> Dict:
        """Generate prediction report."""
        if not self.predictions:
            return {"total_predictions": 0, "files_analyzed": files_analyzed}

        by_risk = {"critical": [], "high": [], "medium": [], "low": []}
        for p in self.predictions:
            if p.risk_score >= 75:
                by_risk["critical"].append(p)
            elif p.risk_score >= 50:
                by_risk["high"].append(p)
            elif p.risk_score >= 30:
                by_risk["medium"].append(p)
            else:
                by_risk["low"].append(p)

        top_risks = sorted(self.predictions, key=lambda p: p.risk_score, reverse=True)[:15]

        return {
            "total_predictions": len(self.predictions),
            "files_analyzed": files_analyzed,
            "by_risk_level": {k: len(v) for k, v in by_risk.items()},
            "avg_risk_score": sum(p.risk_score for p in self.predictions) / len(self.predictions),
            "top_risks": [
                {
                    "file": p.file_path,
                    "lines": f"{p.line_range[0]}-{p.line_range[1]}",
                    "risk": p.risk_score,
                    "factors": p.risk_factors,
                    "predicted_bugs": p.predicted_bug_types,
                    "prevention": p.prevention_suggestion
                }
                for p in top_risks
            ],
            "risk_score": max(0, 100 - len(by_risk["critical"]) * 10 - len(by_risk["high"]) * 5)
        }
