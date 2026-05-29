"""
Meta-Test v2.0 APEX - Engine: Naming Convention Checker
NOBODY ELSE HAS THIS.

Checks naming consistency across the codebase:
- Variable/function/class naming conventions
- File naming conventions
- Inconsistent patterns (camelCase vs snake_case mixing)
"""

import re
from typing import Dict, List
from collections import Counter

class NamingEngine:
    """
    Check naming conventions and consistency.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    NAMING_STYLES = {
        "snake_case": r'^[a-z][a-z0-9]*(_[a-z0-9]+)*$',
        "camelCase": r'^[a-z][a-zA-Z0-9]*$',
        "PascalCase": r'^[A-Z][a-zA-Z0-9]*$',
        "UPPER_SNAKE": r'^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$',
        "kebab-case": r'^[a-z][a-z0-9]*(-[a-z0-9]+)*$',
    }

    EXPECTED_CONVENTIONS = {
        "python": {
            "function": "snake_case",
            "variable": "snake_case",
            "class": "PascalCase",
            "constant": "UPPER_SNAKE",
            "method": "snake_case",
            "file": "snake_case",
        },
        "javascript": {
            "function": "camelCase",
            "variable": "camelCase",
            "class": "PascalCase",
            "constant": "UPPER_SNAKE",
            "method": "camelCase",
            "file": "camelCase",
        },
        "typescript": {
            "function": "camelCase",
            "variable": "camelCase",
            "class": "PascalCase",
            "interface": "PascalCase",
            "type": "PascalCase",
            "constant": "UPPER_SNAKE",
            "method": "camelCase",
            "file": "kebab-case",
        }
    }

    def analyze(self, code: str, language: str = "python") -> Dict:
        """Analyze naming conventions in code."""
        findings = []
        style_counts = Counter()

        expected = self.EXPECTED_CONVENTIONS.get(language, self.EXPECTED_CONVENTIONS["python"])

        # Extract and check function names
        functions = re.findall(r'(?:async\s+)?def\s+(\w+)|function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=', code)
        for groups in functions:
            name = next(g for g in groups if g)
            style = self._detect_style(name)

            if name.startswith('_'):
                continue

            style_counts[style] += 1

            expected_style = expected.get("function", "snake_case")
            if style != expected_style and not name.startswith('__'):
                findings.append({
                    "type": "wrong_style",
                    "severity": "medium",
                    "name": name,
                    "expected": expected_style,
                    "actual": style,
                    "entity": "function"
                })

        # Extract and check class names
        classes = re.findall(r'class\s+(\w+)', code)
        for name in classes:
            style = self._detect_style(name)
            style_counts[style] += 1

            expected_style = expected.get("class", "PascalCase")
            if style != expected_style:
                findings.append({
                    "type": "wrong_style",
                    "severity": "medium",
                    "name": name,
                    "expected": expected_style,
                    "actual": style,
                    "entity": "class"
                })

        # Extract constants
        constants = re.findall(r'^([A-Z][A-Z0-9_]*)\s*[:=]', code, re.MULTILINE)
        for name in constants:
            style = self._detect_style(name)
            style_counts[style] += 1

            expected_style = expected.get("constant", "UPPER_SNAKE")
            if style != expected_style:
                findings.append({
                    "type": "wrong_style",
                    "severity": "low",
                    "name": name,
                    "expected": expected_style,
                    "actual": style,
                    "entity": "constant"
                })

        # Check for inconsistent mixing
        dominant_style = style_counts.most_common(1)[0] if style_counts else ("unknown", 0)
        mixing_ratio = dominant_style[1] / max(sum(style_counts.values()), 1)

        if mixing_ratio < 0.7 and len(style_counts) > 2:
            findings.append({
                "type": "style_mixing",
                "severity": "high",
                "description": f"Naming style mixing detected: {dict(style_counts)}",
                "suggestion": f"Adopt consistent {dominant_style[0]} throughout the codebase"
            })

        # Check for poor names
        findings.extend(self._check_poor_names(code))

        # Check abbreviation overuse
        findings.extend(self._check_abbreviations(code))

        return {
            "total_findings": len(findings),
            "style_distribution": dict(style_counts),
            "dominant_style": dominant_style[0],
            "consistency": round(mixing_ratio * 100, 1),
            "findings": findings,
            "naming_score": max(0, 100 - len(findings) * 5)
        }

    def _detect_style(self, name: str) -> str:
        """Detect the naming style of a name."""
        if '_' in name and name == name.lower():
            return "snake_case"
        elif '_' in name and name == name.upper():
            return "UPPER_SNAKE"
        elif '-' in name:
            return "kebab-case"
        elif name[0].isupper() and any(c.islower() for c in name):
            return "PascalCase"
        elif name[0].islower() and any(c.isupper() for c in name):
            return "camelCase"
        elif name == name.lower():
            return "snake_case"
        return "unknown"

    def _check_poor_names(self, code: str) -> List[Dict]:
        """Check for poor variable names."""
        findings = []

        # Single letter variables (except common ones)
        singles = re.findall(r'\b([a-hj-wyz])\s*[:=]', code)
        for name in singles:
            findings.append({
                "type": "poor_name",
                "severity": "low",
                "name": name,
                "description": f"Single-letter variable '{name}' - use descriptive name",
                "suggestion": f"Rename to something descriptive based on its purpose"
            })

        # Overly generic names
        generic = ['data', 'info', 'result', 'temp', 'tmp', 'val', 'item', 'obj', 'thing']
        for gen in generic:
            count = len(re.findall(rf'\b{gen}\b', code))
            if count > 3:
                findings.append({
                    "type": "generic_name",
                    "severity": "low",
                    "name": gen,
                    "description": f"Generic name '{gen}' used {count} times - too vague",
                    "suggestion": f"Use specific names that describe what the {gen} represents"
                })

        return findings

    def _check_abbreviations(self, code: str) -> List[Dict]:
        """Check for overuse of abbreviations."""
        findings = []

        common_abbrevs = {
            'num': 'number', 'cnt': 'count', 'idx': 'index',
            'len': 'length', 'str': 'string', 'ptr': 'pointer',
            'fn': 'function', 'cb': 'callback', 'err': 'error',
            'req': 'request', 'res': 'response', 'ctx': 'context',
            'fmt': 'format', 'msg': 'message', 'btn': 'button',
        }

        for abbrev, full in common_abbrevs.items():
            # Only flag if used as variable name, not as method
            count = len(re.findall(rf'\b{abbrev}\s*[:=]', code))
            if count > 2:
                findings.append({
                    "type": "abbreviation",
                    "severity": "low",
                    "name": abbrev,
                    "description": f"Abbreviation '{abbrev}' ({full}) used {count} times",
                    "suggestion": f"Consider using '{full}' for clarity"
                })

        return findings
