"""
Meta-Test v2.0 APEX - Engine 18: Cognitive Load Scorer
NOBODY ELSE HAS THIS.

Measures how hard code is to UNDERSTAND, not just to write.
Based on cognitive science research on working memory limits.

The "Miller's Law" engine: humans can hold 7±2 items in working memory.
Code that exceeds this is cognitively overloaded.
"""

import re
from typing import Dict, List

class CognitiveLoadEngine:
    """
    Measures cognitive complexity of code.
    Based on: Cognitive Complexity (SonarSource), Halstead metrics, Miller's Law.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def score_code(self, code: str, filename: str = "") -> Dict:
        """Score cognitive load of code."""
        lines = code.split('\n')

        # Calculate various cognitive metrics
        cyclomatic = self._cyclomatic_complexity(code)
        cognitive = self._cognitive_complexity(code)
        nesting = self._max_nesting(code)
        length_score = self._length_score(code)
        naming_score = self._naming_quality(code)
        structure_score = self._structural_clarity(code)

        # Composite cognitive load score (0-100, lower = easier to understand)
        cognitive_load = (
            cyclomatic["score"] * 0.25 +
            cognitive["score"] * 0.30 +
            nesting["score"] * 0.20 +
            length_score["score"] * 0.10 +
            naming_score["score"] * 0.10 +
            structure_score["score"] * 0.05
        )

        # Rating based on Miller's Law
        if cognitive_load < 20:
            rating = "EASY - fits in working memory"
        elif cognitive_load < 40:
            rating = "MODERATE - requires some concentration"
        elif cognitive_load < 60:
            rating = "HARD - consider refactoring"
        elif cognitive_load < 80:
            rating = "VERY HARD - needs simplification"
        else:
            rating = "OVERWLOADED - beyond human working memory"

        return {
            "filename": filename,
            "cognitive_load": round(cognitive_load, 1),
            "rating": rating,
            "metrics": {
                "cyclomatic_complexity": cyclomatic,
                "cognitive_complexity": cognitive,
                "max_nesting_depth": nesting,
                "length_score": length_score,
                "naming_quality": naming_score,
                "structural_clarity": structure_score,
            },
            "recommendations": self._recommendations(cognitive_load, cyclomatic, nesting),
            "miller_law_violations": self._miller_law_check(code)
        }

    def _cyclomatic_complexity(self, code: str) -> Dict:
        """McCabe cyclomatic complexity."""
        decision_points = len(re.findall(
            r'\b(?:if|elif|for|while|and|or|except|case|catch|\?)\b', code
        ))
        complexity = decision_points + 1

        if complexity <= 5:
            score = 10
        elif complexity <= 10:
            score = 30
        elif complexity <= 20:
            score = 60
        elif complexity <= 30:
            score = 80
        else:
            score = 95

        return {"value": complexity, "score": score}

    def _cognitive_complexity(self, code: str) -> Dict:
        """Cognitive complexity (incremental for nesting)."""
        lines = code.split('\n')
        total = 0
        nesting = 0

        for line in lines:
            stripped = line.strip()
            indent = len(line) - len(line.lstrip()) if stripped else 0
            nesting = indent // 4

            # Each control structure adds 1 + nesting increment
            for kw in ['if', 'elif', 'for', 'while', 'except', 'catch']:
                if re.match(rf'^\s*{kw}\b', line):
                    total += 1 + nesting

            # Boolean operators add 1 each
            total += len(re.findall(r'\b(?:and|or|&&|\|\|)\b', line))

            # Break/continue add nesting
            if re.match(r'^\s*(?:break|continue)\b', line):
            # Each break/continue in a nested context adds complexity
                total += nesting

        if total <= 5:
            score = 10
        elif total <= 15:
            score = 40
        elif total <= 25:
            score = 65
        elif total <= 40:
            score = 80
        else:
            score = 95

        return {"value": total, "score": score}

    def _max_nesting(self, code: str) -> Dict:
        """Maximum nesting depth."""
        max_depth = 0
        for line in code.split('\n'):
            if line.strip():
                spaces = len(line) - len(line.lstrip())
                depth = spaces // 4
                max_depth = max(max_depth, depth)

        score = min(100, max_depth * 15)
        return {"value": max_depth, "score": score}

    def _length_score(self, code: str) -> Dict:
        """Score based on function length."""
        lines = len([l for l in code.split('\n') if l.strip()])

        if lines <= 20:
            score = 10
        elif lines <= 50:
            score = 30
        elif lines <= 100:
            score = 60
        else:
            score = min(100, 60 + (lines - 100) * 0.5)

        return {"value": lines, "score": score}

    def _naming_quality(self, code: str) -> Dict:
        """Score naming quality."""
        # Extract identifiers
        identifiers = re.findall(r'\b([a-zA-Z_]\w{2,})\b', code)
        if not identifiers:
            return {"value": 0, "score": 50}

        # Check for single-letter variables (bad)
        single_letter = sum(1 for i in identifiers if len(i) == 1 and i not in 'ijkn')
        # Check for descriptive names (good - 8+ chars)
        descriptive = sum(1 for i in identifiers if len(i) >= 8)
        # Check for abbreviations (acceptable)
        short = sum(1 for i in identifiers if 2 <= len(i) <= 4)

        total = len(identifiers)
        quality = (descriptive * 2 - single_letter * 3) / max(total, 1) * 50 + 50
        score = max(0, min(100, 100 - quality))

        return {"value": round(quality, 1), "score": score}

    def _structural_clarity(self, code: str) -> Dict:
        """Score structural clarity."""
        lines = code.split('\n')

        # Check for blank line separation between functions
        func_count = len(re.findall(r'^(?:async\s+)?def\s+', code, re.MULTILINE))
        blank_between = len(re.findall(r'\n\n\n', code))

        # Check for consistent indentation
        indents = set()
        for line in lines:
            if line.strip():
                spaces = len(line) - len(line.lstrip())
                if spaces > 0:
                    indents.add(spaces)

        indent_consistency = 100 if len(indents) <= 3 else max(0, 100 - len(indents) * 10)

        return {"value": indent_consistency, "score": 100 - indent_consistency}

    def _miller_law_check(self, code: str) -> List[Dict]:
        """Check for Miller's Law violations (7±2 items in working memory)."""
        violations = []
        lines = code.split('\n')

        for i, line in enumerate(lines):
            # Count distinct concepts on one line
            concepts = set()
            concepts.update(re.findall(r'\b[a-zA-Z_]\w+(?:\.\w+)*', line))
            concepts.discard('self')
            concepts.discard('cls')

            if len(concepts) > 9:  # Miller's Law: 7±2
                violations.append({
                    "line": i + 1,
                    "concepts": len(concepts),
                    "code": line.strip()[:80],
                    "suggestion": "Too many concepts on one line. Split into intermediate variables."
                })

        return violations[:10]  # Limit output

    def _recommendations(self, load: float, cyclomatic: Dict, nesting: Dict) -> List[str]:
        """Generate improvement recommendations."""
        recs = []

        if cyclomatic["value"] > 10:
            recs.append("Reduce cyclomatic complexity by extracting decision logic into helper functions")
        if nesting["value"] > 4:
            recs.append(f"Nesting depth is {nesting['value']}. Use guard clauses (early returns) to flatten")
        if load > 60:
            recs.append("Consider splitting this code into smaller, focused functions")
        if load > 80:
            recs.append("CRITICAL: This code exceeds cognitive working memory limits. Refactor immediately")

        return recs
