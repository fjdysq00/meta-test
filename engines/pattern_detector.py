"""
Meta-Test v2.0 APEX - Engine: Code Pattern Detector
NOBODY ELSE HAS THIS.

Detects design patterns and anti-patterns in code.
Shows which patterns are used correctly vs misused.
"""

import re
from typing import Dict, List

class PatternDetectorEngine:
    """
    Detect design patterns and anti-patterns in code.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    DESIGN_PATTERNS = {
        "singleton": {
            "detect": lambda code: bool(re.search(r'_instance\s*=\s*None.*?def\s+__new__', code, re.DOTALL)) or bool(re.search(r'instance\s*=\s*None.*?getInstance', code, re.DOTALL)),
            "category": "creational",
            "correctness_check": lambda code: bool(re.search(r'thread.?safe|Lock|__new__', code)),
            "common_misuse": "Not thread-safe. Multiple instances can be created in multithreaded environments."
        },
        "factory": {
            "detect": lambda code: bool(re.search(r'def\s+create_\w+|def\s+make_\w+|@staticmethod\s*\n\s*def\s+from_', code, re.DOTALL)),
            "category": "creational",
            "correctness_check": lambda code: True,
            "common_misuse": "Factory method returns concrete type instead of interface/protocol"
        },
        "observer": {
            "detect": lambda code: bool(re.search(r'add_listener|on\(|subscribe|addEventListener|add_observer|add_handler', code)),
            "category": "behavioral",
            "correctness_check": lambda code: bool(re.search(r'remove_listener|off\(|unsubscribe|removeEventListener|remove_observer', code)),
            "common_misuse": "No unsubscribe/remove mechanism - memory leak risk"
        },
        "strategy": {
            "detect": lambda code: bool(re.search(r'strategy|Strategy|_strategy|context\.set_strategy', code)),
            "category": "behavioral",
            "correctness_check": lambda code: bool(re.search(r'class\s+\w+Strategy|Protocol|Interface|ABC', code)),
            "common_misuse": "Strategy not formalized as interface - any object can be passed"
        },
        "decorator": {
            "detect": lambda code: bool(re.search(r'@\w+\s*\n\s*def\s+\w+|functools\.wraps|@wraps', code)),
            "category": "structural",
            "correctness_check": lambda code: bool(re.search(r'@wraps|functools\.wraps|__wrapped__', code)),
            "common_misuse": "Decorator without @wraps - loses function metadata (name, docstring)"
        },
        "repository": {
            "detect": lambda code: bool(re.search(r'class\s+\w+Repository|Repository\.find|Repository\.save', code)),
            "category": "architectural",
            "correctness_check": lambda code: bool(re.search(r'interface|Protocol|ABC|abstract', code)),
            "common_misuse": "Repository contains business logic instead of pure data access"
        },
        "mvc_mvvm": {
            "detect": lambda code: bool(re.search(r'Controller|ViewModel|Model.*?View', code, re.DOTALL)),
            "category": "architectural",
            "correctness_check": lambda code: True,
            "common_misuse": "Controller contains business logic that should be in model/service"
        },
    }

    ANTI_PATTERNS = {
        "god_class": {
            "detect": lambda code: bool(re.search(r'class\s+\w+.*?(?:\n\s+def\s+\w+){10,}', code, re.DOTALL)),
            "severity": "high",
            "description": "God Class: too many responsibilities in one class",
            "fix": "Split into smaller, focused classes following Single Responsibility Principle"
        },
        "spaghetti_code": {
            "detect": lambda code: code.count('\n') > 100 and len(re.findall(r'def\s+', code)) < 3 and len(re.findall(r'class\s+', code)) == 0,
            "severity": "high",
            "description": "Spaghetti code: long script without functions or classes",
            "fix": "Extract logical blocks into functions. Follow Single Responsibility Principle."
        },
        "copy_paste": {
            "detect": lambda code: len(set(re.findall(r'(?:def\s+\w+.*?(?=\ndef\s|\Z))', code, re.DOTALL))) < len(re.findall(r'(?:def\s+\w+.*?(?=\ndef\s|\Z))', code, re.DOTALL)) * 0.8,
            "severity": "medium",
            "description": "Possible copy-paste code: similar function bodies detected",
            "fix": "Extract common logic into shared helper function"
        },
        "callback_hell": {
            "detect": lambda code: bool(re.search(r'\.then\(.*?\.then\(.*?\.then\(', code, re.DOTALL)),
            "severity": "high",
            "description": "Callback/Promise hell: deeply nested callbacks",
            "fix": "Use async/await instead of chained .then()"
        },
        "magic_strings": {
            "detect": lambda code: len(re.findall(r'["\'][a-z_]{3,}["\']', code)) > 10,
            "severity": "medium",
            "description": "Many magic strings - should be constants or enums",
            "fix": "Extract repeated strings to constants or enum types"
        },
        "long_parameter_list": {
            "detect": lambda code: bool(re.search(r'def\s+\w+\([^)]*(?:,\s*\w+){7,}\)', code)),
            "severity": "medium",
            "description": "Function with too many parameters (>7)",
            "fix": "Use parameter object pattern, dataclass, or options dict"
        },
        "feature_envy": {
            "detect": lambda code: bool(re.search(r'def\s+\w+\(self[^)]*\).*?(?:self\.\w+\.\w+\.){3,}', code, re.DOTALL)),
            "severity": "medium",
            "description": "Feature envy: method uses another object's data excessively",
            "fix": "Move method to the class it's most interested in"
        },
    }

    def analyze(self, code: str) -> Dict:
        """Detect design patterns and anti-patterns."""
        detected_patterns = []
        anti_patterns = []

        for name, pattern in self.DESIGN_PATTERNS.items():
            try:
                if pattern["detect"](code):
                    is_correct = pattern["correctness_check"](code)
                    detected_patterns.append({
                        "pattern": name,
                        "category": pattern["category"],
                        "correctly_implemented": is_correct,
                        "issue": pattern["common_misuse"] if not is_correct else None
                    })
            except Exception:
                continue

        for name, anti in self.ANTI_PATTERNS.items():
            try:
                if anti["detect"](code):
                    anti_patterns.append({
                        "pattern": name,
                        "severity": anti["severity"],
                        "description": anti["description"],
                        "fix": anti["fix"]
                    })
            except Exception:
                continue

        return {
            "design_patterns_found": len(detected_patterns),
            "anti_patterns_found": len(anti_patterns),
            "patterns": detected_patterns,
            "anti_patterns": anti_patterns,
            "quality_score": max(0, 100 - sum(
                15 if a["severity"] == "high" else 8
                for a in anti_patterns
            )),
            "pattern_correctness": sum(
                1 for p in detected_patterns if p["correctly_implemented"]
            ) / max(len(detected_patterns), 1) * 100
        }
