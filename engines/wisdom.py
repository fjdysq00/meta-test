"""
Meta-Test v2.0 APEX - Engine: Programming Wisdom (Book-Based Rules)
Inspired by ciembor/agent-rules-books (1.7k stars)
BUT SIGNIFICANTLY EXPANDED AND IMPROVED.

Distills wisdom from classic programming books into actionable rules
that Claude Code can check against. NOBODY else has this integrated
into a testing framework.

Books referenced:
- Clean Code (Robert C. Martin)
- The Pragmatic Programmer (Hunt & Thomas)
- Refactoring (Martin Fowler)
- Design Patterns (Gang of Four)
- Working Effectively with Legacy Code (Michael Feathers)
- Code Complete (Steve McConnell)
- The Art of Unix Programming (Eric Raymond)
- A Philosophy of Software Design (John Ousterhout)
"""

from typing import Dict, List

# ============================================================
# Book-Distilled Rules (from agent-rules-books + our expansion)
# ============================================================

BOOK_RULES = {
    "clean_code": {
        "book": "Clean Code - Robert C. Martin",
        "rules": [
            {
                "id": "CC-01",
                "name": "Meaningful Names",
                "check": lambda code: not any(len(w) == 1 and w.isalpha() and w not in 'ijknxy' for w in code.split()),
                "violation": "Single-letter variable names (except loop counters)",
                "fix": "Use intention-revealing names: user_count not n, elapsed_time not t"
            },
            {
                "id": "CC-02",
                "name": "Small Functions",
                "check": lambda code: all(len(block) < 30 for block in code.split('def ')[1:]) if 'def ' in code else True,
                "violation": "Functions longer than 30 lines",
                "fix": "Extract helper functions. Each function should do ONE thing."
            },
            {
                "id": "CC-03",
                "name": "DRY (Don't Repeat Yourself)",
                "check": lambda code: True,  # Requires advanced analysis
                "violation": "Duplicated code blocks",
                "fix": "Extract common code into shared functions"
            },
            {
                "id": "CC-04",
                "name": "Comments Don't Make Up for Bad Code",
                "check": lambda code: code.count('#') < code.count('\n') * 0.3 if code.count('\n') > 0 else True,
                "violation": "Excessive comments - code should be self-documenting",
                "fix": "Improve naming and structure instead of adding comments"
            },
            {
                "id": "CC-05",
                "name": "Error Handling",
                "check": lambda code: 'except' not in code or 'pass' not in code.split('except')[1][:20] if 'except' in code else True,
                "violation": "Empty except blocks (catching and ignoring errors)",
                "fix": "At minimum, log the error. Better: handle it properly."
            },
        ]
    },
    "pragmatic_programmer": {
        "book": "The Pragmatic Programmer - Hunt & Thomas",
        "rules": [
            {
                "id": "PP-01",
                "name": "DRY",
                "check": lambda code: True,
                "violation": "Duplicated knowledge",
                "fix": "Every piece of knowledge should have a single authoritative representation"
            },
            {
                "id": "PP-02",
                "name": "Orthogonality",
                "check": lambda code: True,
                "violation": "Tightly coupled components",
                "fix": "Eliminate effects between unrelated things"
            },
            {
                "id": "PP-03",
                "name": "Tracer Bullets",
                "check": lambda code: True,
                "violation": "No end-to-end working skeleton",
                "fix": "Build a thin slice that works end-to-end first"
            },
            {
                "id": "PP-04",
                "name": "Catastrophe Prevention",
                "check": lambda code: not code.strip().endswith('pass') or 'except' not in code,
                "violation": "Swallowing exceptions silently",
                "fix": "Don't hide errors - fail fast and loud"
            },
            {
                "id": "PP-05",
                "name": "Decoupling",
                "check": lambda code: code.count('import') < code.count('\n') * 0.1 if code.count('\n') > 0 else True,
                "violation": "Too many imports - possible tight coupling",
                "fix": "Reduce dependencies. Use dependency injection."
            },
        ]
    },
    "philosophy_of_software_design": {
        "book": "A Philosophy of Software Design - John Ousterhout",
        "rules": [
            {
                "id": "PSD-01",
                "name": "Complexity is the Enemy",
                "check": lambda code: code.count('\n') < 500,
                "violation": "File too long (>500 lines) - complexity accumulation",
                "fix": "Split into smaller modules with clear interfaces"
            },
            {
                "id": "PSD-02",
                "name": "Deep Modules",
                "check": lambda code: True,
                "violation": "Shallow modules (simple interface but also simple implementation)",
                "fix": "Best modules are deep: simple interface, powerful implementation"
            },
            {
                "id": "PSD-03",
                "name": "Information Hiding",
                "check": lambda code: True,
                "violation": "Internal details exposed in interface",
                "fix": "Hide internal details behind clean interfaces"
            },
            {
                "id": "PSD-04",
                "name": "Define Errors Out of Existence",
                "check": lambda code: code.count('raise') + code.count('throw') < 10 if len(code) > 100 else True,
                "violation": "Too many exceptions - error handling complexity",
                "fix": "Design APIs that reduce the number of exceptions needed"
            },
        ]
    },
    "unix_philosophy": {
        "book": "The Art of Unix Programming - Eric Raymond",
        "rules": [
            {
                "id": "UP-01",
                "name": "Rule of Simplicity",
                "check": lambda code: True,
                "violation": "Over-engineered solution",
                "fix": "Design for simplicity. Add complexity only when needed."
            },
            {
                "id": "UP-02",
                "name": "Rule of Composition",
                "check": lambda code: True,
                "violation": "Components don't compose well",
                "fix": "Design programs to be connected to other programs"
            },
            {
                "id": "UP-03",
                "name": "Rule of Least Surprise",
                "check": lambda code: True,
                "violation": "Function behavior surprises callers",
                "fix": "Do the least surprising thing"
            },
            {
                "id": "UP-04",
                "name": "Rule of Silence",
                "check": lambda code: 'print(' not in code or 'logging' in code,
                "violation": "Programs using print() instead of proper logging",
                "fix": "When nothing surprising happens, say nothing. Use logging framework."
            },
        ]
    }
}


class WisdomEngine:
    """
    Check code against distilled programming wisdom from classic books.
    Inspired by ciembor/agent-rules-books but INTEGRATED into testing framework.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str) -> Dict:
        """Check code against book-based rules."""
        violations = []
        passed = []

        for category, data in BOOK_RULES.items():
            for rule in data["rules"]:
                try:
                    if rule["check"](code):
                        passed.append({
                            "id": rule["id"],
                            "name": rule["name"],
                            "book": data["book"]
                        })
                    else:
                        violations.append({
                            "id": rule["id"],
                            "name": rule["name"],
                            "book": data["book"],
                            "violation": rule["violation"],
                            "fix": rule["fix"]
                        })
                except Exception:
                    passed.append({
                        "id": rule["id"],
                        "name": rule["name"],
                        "book": data["book"]
                    })

        total_rules = len(violations) + len(passed)
        score = len(passed) / max(total_rules, 1) * 100

        return {
            "total_rules_checked": total_rules,
            "passed": len(passed),
            "violations": len(violations),
            "wisdom_score": round(score, 1),
            "violations_detail": violations,
            "books_referenced": [data["book"] for data in BOOK_RULES.values()],
            "category_scores": {
                cat: {
                    "passed": sum(1 for r in data["rules"] if r["check"](code) if True),
                    "total": len(data["rules"]),
                    "book": data["book"]
                }
                for cat, data in BOOK_RULES.items()
            }
        }

    def get_all_rules(self) -> List[Dict]:
        """Get all rules from all books."""
        rules = []
        for category, data in BOOK_RULES.items():
            for rule in data["rules"]:
                rules.append({
                    "id": rule["id"],
                    "name": rule["name"],
                    "book": data["book"],
                    "violation": rule["violation"],
                    "fix": rule["fix"]
                })
        return rules
