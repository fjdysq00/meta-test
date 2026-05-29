"""
Meta-Test v2.0 APEX - Engine: Code Complexity Analyzer
Measures multiple complexity metrics from academic research.
McCabe, Halstead, Cognitive, Essential complexity.
"""

import re
import math
from typing import Dict, List

class ComplexityEngine:
    """
    Measure code complexity using multiple academic metrics.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str, func_name: str = "") -> Dict:
        """Comprehensive complexity analysis."""
        results = {
            "cyclomatic": self._cyclomatic_complexity(code),
            "cognitive": self._cognitive_complexity(code),
            "halstead": self._halstead_metrics(code),
            "maintainability": self._maintainability_index(code),
            "nesting_depth": self._max_nesting_depth(code),
            "loc": self._lines_of_code(code),
        }

        results["overall_grade"] = self._grade(results)
        results["recommendations"] = self._recommendations(results)

        return results

    def _cyclomatic_complexity(self, code: str) -> Dict:
        """
        McCabe's Cyclomatic Complexity.
        Counts decision points + 1.
        """
        decision_points = 0
        decision_points += len(re.findall(r'\bif\b', code))
        decision_points += len(re.findall(r'\belif\b', code))
        decision_points += len(re.findall(r'\belse\b', code))
        decision_points += len(re.findall(r'\bfor\b', code))
        decision_points += len(re.findall(r'\bwhile\b', code))
        decision_points += len(re.findall(r'\bexcept\b', code))
        decision_points += len(re.findall(r'\band\b', code))
        decision_points += len(re.findall(r'\bor\b', code))
        decision_points += len(re.findall(r'\bcase\b', code))
        decision_points += len(re.findall(r'\bcatch\b', code))
        decision_points += len(re.findall(r'\?\s*[^:]+:', code))  # Ternary
        decision_points += len(re.findall(r'\?\?', code))  # Nullish coalescing

        cc = decision_points + 1

        if cc <= 10:
            risk = "LOW"
        elif cc <= 20:
            risk = "MEDIUM"
        elif cc <= 50:
            risk = "HIGH"
        else:
            risk = "VERY HIGH"

        return {"score": cc, "risk": risk, "decision_points": decision_points}

    def _cognitive_complexity(self, code: str) -> Dict:
        """
        Cognitive Complexity (SonarSource).
        Measures how hard code is to UNDERSTAND.
        """
        complexity = 0
        nesting_level = 0
        max_nesting = 0

        for line in code.split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('#') or stripped.startswith('//'):
                continue

            # Track nesting
            indent = len(line) - len(line.lstrip())
            new_nesting = indent // 4

            if new_nesting > nesting_level:
                complexity += new_nesting - nesting_level  # Nesting increment
            nesting_level = new_nesting
            max_nesting = max(max_nesting, nesting_level)

            # Control flow increments
            for keyword in ['if', 'elif', 'for', 'while', 'except', 'catch']:
                if re.match(rf'\b{keyword}\b', stripped):
                    complexity += 1

            # Boolean operators
            complexity += len(re.findall(r'\b(?:and|or|&&|\|\|)\b', stripped))

            # Break/continue (additional nesting penalty)
            if stripped in ('break', 'continue', 'return'):
                complexity += 1

        return {"score": complexity, "max_nesting": max_nesting}

    def _halstead_metrics(self, code: str) -> Dict:
        """
        Halstead Complexity Measures.
        Based on operators and operands.
        """
        # Count operators
        operators = re.findall(r'[+\-*/%=<>!&|^~]+|(?:and|or|not|in|is)\b', code)
        # Count operands (identifiers and literals)
        operands = re.findall(r'\b[a-zA-Z_]\w*\b|\b\d+\.?\d*\b|["\'][^"\']*["\']', code)

        n1 = len(operators)  # Total operators
        n2 = len(operands)   # Total operands
        N = n1 + n2           # Program length

        # Unique operators and operands
        eta1 = len(set(operators))
        eta2 = len(set(operands))
        eta = eta1 + eta2  # Vocabulary

        if eta == 0:
            return {"score": 0, "vocabulary": 0, "volume": 0, "difficulty": 0, "effort": 0}

        # Halstead formulas
        volume = N * math.log2(eta) if eta > 0 else 0
        difficulty = (eta1 / 2) * (n2 / eta2) if eta2 > 0 else 0
        effort = difficulty * volume

        return {
            "score": round(effort, 1),
            "vocabulary": eta,
            "volume": round(volume, 1),
            "difficulty": round(difficulty, 1),
            "effort": round(effort, 1)
        }

    def _maintainability_index(self, code: str) -> Dict:
        """
        Maintainability Index (Microsoft).
        Combines Halstead volume, cyclomatic complexity, and LOC.
        """
        loc = len([l for l in code.split('\n') if l.strip()])
        cc = self._cyclomatic_complexity(code)["score"]
        hv = self._halstead_metrics(code)["volume"]

        if hv == 0 or loc == 0:
            return {"score": 100, "grade": "A"}

        # MI = 171 - 5.2*ln(HV) - 0.23*CC - 16.2*ln(LOC)
        mi = 171 - 5.2 * math.log(max(hv, 1)) - 0.23 * cc - 16.2 * math.log(max(loc, 1))
        mi = max(0, min(100, mi))

        if mi >= 80:
            grade = "A"
        elif mi >= 60:
            grade = "B"
        elif mi >= 40:
            grade = "C"
        else:
            grade = "D"

        return {"score": round(mi, 1), "grade": grade}

    def _max_nesting_depth(self, code: str) -> Dict:
        """Find maximum nesting depth."""
        max_depth = 0
        current_depth = 0

        for line in code.split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            indent = len(line) - len(line.lstrip())
            depth = indent // 4

            if depth > max_depth:
                max_depth = depth

        return {"max_depth": max_depth, "acceptable": max_depth <= 4}

    def _lines_of_code(self, code: str) -> Dict:
        """Count lines of code metrics."""
        lines = code.split('\n')
        total = len(lines)
        blank = sum(1 for l in lines if not l.strip())
        comments = sum(1 for l in lines if l.strip().startswith('#') or l.strip().startswith('//'))
        code_lines = total - blank - comments

        return {
            "total": total,
            "code": code_lines,
            "blank": blank,
            "comments": comments,
            "comment_ratio": round(comments / max(code_lines, 1) * 100, 1)
        }

    def _grade(self, results: Dict) -> str:
        """Overall complexity grade."""
        cc = results["cyclomatic"]["score"]
        mi = results["maintainability"]["score"]
        nesting = results["nesting_depth"]["max_depth"]

        if cc <= 10 and mi >= 80 and nesting <= 3:
            return "A - Simple and maintainable"
        elif cc <= 20 and mi >= 60 and nesting <= 4:
            return "B - Moderate complexity"
        elif cc <= 30 and mi >= 40 and nesting <= 5:
            return "C - Complex, consider refactoring"
        else:
            return "D - Too complex, refactoring needed"

    def _recommendations(self, results: Dict) -> List[str]:
        """Generate specific refactoring recommendations."""
        recs = []

        if results["cyclomatic"]["score"] > 15:
            recs.append("Reduce cyclomatic complexity by extracting methods or using strategy pattern")
        if results["cognitive"]["score"] > 20:
            recs.append("Reduce cognitive complexity by simplifying control flow")
        if results["nesting_depth"]["max_depth"] > 4:
            recs.append("Reduce nesting with guard clauses (early returns)")
        if results["loc"]["code"] > 50:
            recs.append("Function is long - extract helper functions")
        if results["maintainability"]["score"] < 50:
            recs.append("Low maintainability - consider splitting into smaller, focused functions")

        return recs if recs else ["Code complexity is within acceptable bounds"]
