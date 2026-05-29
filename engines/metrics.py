"""
Meta-Test v2.0 APEX - Engine: Codebase Metrics Dashboard
Quantitative metrics: LOC, complexity, duplication, test ratio, documentation ratio.
"""

import re
import os
from pathlib import Path
from typing import Dict, List
from collections import defaultdict

class MetricsEngine:
    """
    Comprehensive codebase metrics collection.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_project(self, project_root: str) -> Dict:
        """Generate comprehensive metrics for entire project."""
        root = Path(project_root)
        metrics = {
            "files": defaultdict(int),
            "lines": defaultdict(int),
            "languages": defaultdict(lambda: {"files": 0, "code": 0, "comments": 0, "blank": 0}),
            "complexity": {"total_functions": 0, "avg_params": 0, "max_complexity": 0},
            "duplication": {"duplicate_lines": 0, "total_lines": 0, "duplication_ratio": 0},
            "tests": {"test_files": 0, "test_functions": 0, "source_files": 0},
            "documentation": {"documented_functions": 0, "total_functions": 0, "doc_ratio": 0},
        }

        all_lines = []
        total_params = 0
        total_functions = 0

        for ext, lang in [('.py', 'python'), ('.js', 'javascript'), ('.ts', 'typescript'),
                          ('.jsx', 'react'), ('.tsx', 'react-ts'), ('.go', 'go'),
                          ('.rs', 'rust'), ('.java', 'java')]:
            for filepath in root.rglob(f'*{ext}'):
                if '.git' in str(filepath) or 'node_modules' in str(filepath) or '__pycache__' in str(filepath):
                    continue

                try:
                    content = filepath.read_text(encoding='utf-8', errors='ignore')
                    lines = content.split('\n')

                    metrics["files"][ext] += 1
                    metrics["languages"][lang]["files"] += 1

                    code_lines = 0
                    comment_lines = 0
                    blank_lines = 0

                    for line in lines:
                        stripped = line.strip()
                        if not stripped:
                            blank_lines += 1
                        elif stripped.startswith('#') or stripped.startswith('//') or stripped.startswith('/*'):
                            comment_lines += 1
                        else:
                            code_lines += 1
                            all_lines.append(stripped)

                    metrics["lines"]["total"] += len(lines)
                    metrics["lines"]["code"] += code_lines
                    metrics["lines"]["comments"] += comment_lines
                    metrics["lines"]["blank"] += blank_lines

                    metrics["languages"][lang]["code"] += code_lines
                    metrics["languages"][lang]["comments"] += comment_lines
                    metrics["languages"][lang]["blank"] += blank_lines

                    # Count functions
                    funcs = re.findall(r'(?:def|function|func)\s+\w+\s*\(([^)]*)\)', content)
                    total_functions += len(funcs)
                    for f in funcs:
                        params = [p.strip() for p in f.split(',') if p.strip() and p.strip() not in ('self', 'cls')]
                        total_params += len(params)

                    # Test detection
                    is_test = 'test' in filepath.name.lower() or 'spec' in filepath.name.lower() or '__tests__' in str(filepath)
                    if is_test:
                        metrics["tests"]["test_files"] += 1
                        metrics["tests"]["test_functions"] += len(re.findall(r'def test_|it\(|test\(|describe\(', content))
                    else:
                        metrics["tests"]["source_files"] += 1

                    # Documentation detection
                    docstrings = len(re.findall(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'', content))
                    jsdocs = len(re.findall(r'/\*\*[\s\S]*?\*/', content))
                    metrics["documentation"]["documented_functions"] += docstrings + jsdocs

                except Exception:
                    continue

        metrics["documentation"]["total_functions"] = total_functions
        metrics["documentation"]["doc_ratio"] = (
            metrics["documentation"]["documented_functions"] / max(total_functions, 1) * 100
        )

        metrics["complexity"]["total_functions"] = total_functions
        metrics["complexity"]["avg_params"] = total_params / max(total_functions, 1)

        # Duplication detection (simple: duplicate lines)
        line_counts = defaultdict(int)
        for line in all_lines:
            if len(line) > 20:  # Only meaningful lines
                line_counts[line] += 1
        duplicates = sum(count - 1 for count in line_counts.values() if count > 1)
        metrics["duplication"]["duplicate_lines"] = duplicates
        metrics["duplication"]["total_lines"] = len(all_lines)
        metrics["duplication"]["duplication_ratio"] = round(duplicates / max(len(all_lines), 1) * 100, 1)

        # Test ratio
        total_files = metrics["tests"]["source_files"] + metrics["tests"]["test_files"]
        metrics["tests"]["test_ratio"] = round(
            metrics["tests"]["test_files"] / max(total_files, 1) * 100, 1
        )

        return {
            "summary": {
                "total_files": sum(metrics["files"].values()),
                "total_lines": metrics["lines"]["total"],
                "code_lines": metrics["lines"]["code"],
                "comment_lines": metrics["lines"]["comments"],
                "languages": dict(metrics["languages"]),
                "functions": total_functions,
            },
            "metrics": {
                "code_ratio": round(metrics["lines"]["code"] / max(metrics["lines"]["total"], 1) * 100, 1),
                "comment_ratio": round(metrics["lines"]["comments"] / max(metrics["lines"]["total"], 1) * 100, 1),
                "duplication_ratio": metrics["duplication"]["duplication_ratio"],
                "test_ratio": metrics["tests"]["test_ratio"],
                "doc_ratio": round(metrics["documentation"]["doc_ratio"], 1),
                "avg_params_per_function": round(metrics["complexity"]["avg_params"], 1),
            },
            "health": self._assess_health(metrics)
        }

    def _assess_health(self, metrics: Dict) -> Dict:
        """Assess overall codebase health from metrics."""
        scores = {}

        # Comment ratio (good: 10-30%)
        comment_ratio = metrics["lines"]["comments"] / max(metrics["lines"]["total"], 1) * 100
        if 10 <= comment_ratio <= 30:
            scores["documentation"] = 90
        elif 5 <= comment_ratio < 10:
            scores["documentation"] = 70
        else:
            scores["documentation"] = 50

        # Duplication (good: < 5%)
        dup_ratio = metrics["duplication"]["duplication_ratio"]
        if dup_ratio < 3:
            scores["duplication"] = 95
        elif dup_ratio < 10:
            scores["duplication"] = 75
        else:
            scores["duplication"] = 40

        # Test ratio (good: > 20%)
        test_ratio = metrics["tests"]["test_ratio"]
        if test_ratio > 30:
            scores["testing"] = 90
        elif test_ratio > 15:
            scores["testing"] = 70
        else:
            scores["testing"] = 40

        overall = sum(scores.values()) / max(len(scores), 1)

        return {
            "scores": scores,
            "overall": round(overall, 1),
            "grade": "A" if overall >= 85 else "B" if overall >= 70 else "C" if overall >= 55 else "D"
        }
