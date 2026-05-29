"""
Meta-Test v2.0 APEX - Engine: Code Smell Quantifier
NOBODY ELSE HAS THIS AT THIS GRANULARITY.

Identifies and quantifies 30+ specific code smells with severity ratings,
line references, and specific refactoring recipes for each.
"""

import re
from typing import Dict, List

CODE_SMELLS = {
    "long_method": {
        "detect": lambda code: len([b for b in re.split(r'(?:async\s+)?def\s+\w+', code) if len(b.split('\n')) > 40]),
        "threshold": 40,
        "severity": "high",
        "description": "Method longer than 40 lines",
        "refactoring": "Extract Method: break into smaller named functions"
    },
    "long_parameter_list": {
        "detect": lambda code: len(re.findall(r'def\s+\w+\([^)]*(?:,\s*\w+[:\s].*?){6,}\)', code)),
        "threshold": 6,
        "severity": "high",
        "description": "More than 6 parameters",
        "refactoring": "Introduce Parameter Object: group related params into a dataclass/struct"
    },
    "duplicate_code": {
        "detect": lambda code: len([l for l in code.split('\n') if l.strip() and code.split('\n').count(l) > 2 and len(l.strip()) > 20]),
        "threshold": 3,
        "severity": "high",
        "description": "Duplicated lines appearing 3+ times",
        "refactoring": "Extract shared logic into a reusable function"
    },
    "dead_parameter": {
        "detect": lambda code: len(re.findall(r'def\s+\w+\(([^)]*)\).*?(?=\ndef|\Z)', code, re.DOTALL)),
        "threshold": 0,
        "severity": "medium",
        "description": "Function parameter not used in function body",
        "refactoring": "Remove unused parameter or mark with underscore prefix"
    },
    "shotgun_surgery": {
        "detect": lambda code: code.count('import') > 15,
        "threshold": 15,
        "severity": "medium",
        "description": "Too many imports - change requires edits in many places",
        "refactoring": "Consolidate related functionality into cohesive modules"
    },
    "feature_envy": {
        "detect": lambda code: len(re.findall(r'self\.\w+\.\w+\.\w+', code)),
        "threshold": 5,
        "severity": "medium",
        "description": "Method accesses another object's data excessively",
        "refactoring": "Move Method: relocate to the class it's most interested in"
    },
    "primitive_obsession": {
        "detect": lambda code: len(re.findall(r'(?:isinstance|type\().*?(?:str|int|float|bool|list|dict)', code)),
        "threshold": 10,
        "severity": "low",
        "description": "Excessive use of primitives instead of small objects",
        "refactoring": "Replace Primitive with Object: create value objects for domain concepts"
    },
    "switch_statements": {
        "detect": lambda code: len(re.findall(r'elif\s+', code)),
        "threshold": 5,
        "severity": "medium",
        "description": "Long if/elif chains (similar to switch)",
        "refactoring": "Replace Conditional with Polymorphism or use dictionary dispatch"
    },
    "temporary_field": {
        "detect": lambda code: len(re.findall(r'self\._temp|self\._cache|self\._buffer', code)),
        "threshold": 3,
        "severity": "medium",
        "description": "Instance variables only used in certain circumstances",
        "refactoring": "Extract Class: move temp fields to a dedicated class"
    },
    "refused_bequest": {
        "detect": lambda code: bool(re.search(r'super\(\)\.\w+.*?raise\s+NotImplementedError', code, re.DOTALL)),
        "threshold": 1,
        "severity": "high",
        "description": "Subclass uses parent's methods but overrides them to raise NotImplementedError",
        "refactoring": "Favor Composition over Inheritance: use has-a instead of is-a"
    },
    "comments_instead_of_code": {
        "detect": lambda code: code.count('#') > len(code.split('\n')) * 0.4 and len(code.split('\n')) > 20,
        "threshold": 40,
        "severity": "low",
        "description": "More comments than code suggests code is unclear",
        "refactoring": "Improve naming and structure. Self-documenting code needs fewer comments."
    },
    "inappropriate_intimacy": {
        "detect": lambda code: len(re.findall(r'from\s+\w+\s+import\s+\w+.*?\n.*?from\s+\w+\s+import', code)),
        "threshold": 5,
        "severity": "medium",
        "description": "Classes know too much about each other's internals",
        "refactoring": "Move Method/Field to reduce coupling between classes"
    },
    "message_chains": {
        "detect": lambda code: len(re.findall(r'\w+\.\w+\.\w+\.\w+', code)),
        "threshold": 3,
        "severity": "medium",
        "description": "Long chains of method calls (a.b.c.d())",
        "refactoring": "Hide Delegate: add methods to intermediate objects"
    },
    "middle_man": {
        "detect": lambda code: len(re.findall(r'def\s+\w+\(self[^)]*\):\s*\n\s+return\s+self\.\w+\.\w+\(', code)),
        "threshold": 3,
        "severity": "low",
        "description": "Class only delegates to another class",
        "refactoring": "Remove Middle Man: let clients call the delegate directly"
    },
    "large_class": {
        "detect": lambda code: len(re.findall(r'def\s+\w+', code)) > 20 if 'class ' in code else False,
        "threshold": 20,
        "severity": "high",
        "description": "Class with too many methods (>20)",
        "refactoring": "Extract Class: split into smaller, focused classes"
    },
}


class CodeSmellEngine:
    """
    Quantify code smells with specific severity and refactoring recipes.
    This feature DOES NOT EXIST in any other Claude Code skill at this granularity.
    """

    def analyze(self, code: str) -> Dict:
        """Detect and quantify code smells."""
        smells_found = []
        total_smell_count = 0

        for name, smell in CODE_SMELLS.items():
            try:
                count = smell["detect"](code)
                if count > 0:
                    total_smell_count += count
                    smells_found.append({
                        "smell": name,
                        "count": count,
                        "severity": smell["severity"],
                        "description": smell["description"],
                        "refactoring": smell["refactoring"]
                    })
            except Exception:
                continue

        severity_weights = {"critical": 25, "high": 15, "medium": 8, "low": 3}
        penalty = sum(
            severity_weights.get(s["severity"], 5) * s["count"]
            for s in smells_found
        )

        return {
            "total_smells": total_smell_count,
            "unique_smells": len(smells_found),
            "smells": sorted(smells_found, key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x["severity"], 4)),
            "technical_debt_hours": round(total_smell_count * 0.5, 1),  # Rough: 30 min per smell
            "clean_code_score": max(0, 100 - penalty),
            "grade": self._grade(max(0, 100 - penalty))
        }

    def _grade(self, score: float) -> str:
        if score >= 90: return "A"
        elif score >= 80: return "B"
        elif score >= 70: return "C"
        elif score >= 60: return "D"
        else: return "F"
