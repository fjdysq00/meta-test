"""
Meta-Test v2.0 APEX - Engine: Type Safety Analyzer
NOBODY ELSE HAS THIS.

Detects type safety issues across Python, TypeScript, and JavaScript.
Finds unsafe casts, missing type annotations, and type mismatches.
"""

import re
from typing import Dict, List

class TypeSafetyEngine:
    """
    Analyze code for type safety issues.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_python(self, code: str) -> Dict:
        """Check Python code for type safety issues."""
        findings = []

        # Missing type hints on public functions
        public_funcs = re.findall(r'^def\s+([a-z]\w*)\s*\(([^)]*)\)(?:\s*->.*)?', code, re.MULTILINE)
        for name, params in public_funcs:
            if name.startswith('_'):
                continue
            # Check if params have type hints
            if params and ':' not in params and 'self' not in params:
                findings.append({
                    "type": "missing_annotation",
                    "severity": "medium",
                    "location": f"def {name}(...)",
                    "description": f"Public function '{name}' missing type hints",
                    "suggestion": "Add type hints: def name(param: Type) -> ReturnType"
                })
            # Check return type
            if not re.search(rf'def\s+{re.escape(name)}\s*\([^)]*\)\s*->', code):
                findings.append({
                    "type": "missing_return_type",
                    "severity": "medium",
                    "location": f"def {name}(...)",
                    "description": f"Function '{name}' missing return type annotation",
                    "suggestion": "Add return type: def name(...) -> ReturnType"
                })

        # Any type usage
        any_usage = re.findall(r':\s*Any\b|->\s*Any\b', code)
        if any_usage:
            findings.append({
                "type": "any_type",
                "severity": "medium",
                "count": len(any_usage),
                "description": f"'Any' type used {len(any_usage)} times - defeats type checking",
                "suggestion": "Replace Any with specific types or Union types"
            })

        # type: ignore comments
        type_ignores = re.findall(r'#\s*type:\s*ignore', code)
        if type_ignores:
            findings.append({
                "type": "type_ignore",
                "severity": "medium",
                "count": len(type_ignores),
                "description": f"{len(type_ignores)} type: ignore comments - hiding type errors",
                "suggestion": "Fix the underlying type issues instead of ignoring them"
            })

        # Unsafe cast patterns
        if re.search(r'cast\(|typing\.cast', code):
            findings.append({
                "type": "unsafe_cast",
                "severity": "low",
                "description": "Type cast detected - may hide type errors at runtime",
                "suggestion": "Verify cast is safe, or use isinstance check + type narrowing"
            })

        # isinstance chains (could use Union/match)
        isinstance_chain = re.findall(r'(?:elif|if)\s+isinstance\(\w+,', code)
        if len(isinstance_chain) > 3:
            findings.append({
                "type": "isinstance_chain",
                "severity": "low",
                "description": f"{len(isinstance_chain)} isinstance checks - consider Union types or match/case",
                "suggestion": "Use typing.Union or match/case (Python 3.10+) for type dispatch"
            })

        # Dict without typed values
        bare_dicts = re.findall(r':\s*dict\b(?!\[)', code)
        if bare_dicts:
            findings.append({
                "type": "untyped_dict",
                "severity": "low",
                "count": len(bare_dicts),
                "description": f"Untyped 'dict' annotation {len(bare_dicts)} times",
                "suggestion": "Use Dict[str, Any] or TypedDict for better type safety"
            })

        return {
            "total_findings": len(findings),
            "by_severity": {
                "medium": sum(1 for f in findings if f.get("severity") == "medium"),
                "low": sum(1 for f in findings if f.get("severity") == "low"),
            },
            "type_safety_score": max(0, 100 - sum(
                8 if f.get("severity") == "medium" else 3
                for f in findings
            )),
            "findings": findings
        }

    def analyze_typescript(self, code: str) -> Dict:
        """Check TypeScript code for type safety issues."""
        findings = []

        # any type usage
        any_count = len(re.findall(r':\s*any\b|as\s+any\b', code))
        if any_count:
            findings.append({
                "type": "any_type",
                "severity": "high",
                "count": any_count,
                "description": f"'any' type used {any_count} times - disables type checking",
                "suggestion": "Replace 'any' with specific types, unknown, or generics"
            })

        # @ts-ignore / @ts-nocheck
        ts_ignores = len(re.findall(r'@ts-ignore|@ts-nocheck|@ts-expect-error', code))
        if ts_ignores:
            findings.append({
                "type": "ts_ignore",
                "severity": "high",
                "count": ts_ignores,
                "description": f"{ts_ignores} @ts-ignore/@ts-nocheck directives",
                "suggestion": "Fix the underlying type errors instead of suppressing them"
            })

        # Non-null assertion
        non_null = len(re.findall(r'\w+!\.', code))
        if non_null > 5:
            findings.append({
                "type": "non_null_assertion",
                "severity": "medium",
                "count": non_null,
                "description": f"{non_null} non-null assertions (!) - may cause runtime errors",
                "suggestion": "Use optional chaining (?.) or proper null checks"
            })

        # Type assertion (as)
        type_assertions = len(re.findall(r'\bas\s+\w+', code))
        if type_assertions > 10:
            findings.append({
                "type": "type_assertion",
                "severity": "medium",
                "count": type_assertions,
                "description": f"{type_assertions} type assertions - may hide type errors",
                "suggestion": "Use type guards or validation instead of assertions"
            })

        # Loose equality with type coercion
        loose_eq = len(re.findall(r'[^=!]==[^=]|[^!]!=[^=]', code))
        strict_eq = len(re.findall(r'===|!==', code))
        if loose_eq > strict_eq and loose_eq > 5:
            findings.append({
                "type": "loose_equality",
                "severity": "medium",
                "description": f"Loose equality (==) used more than strict (===): {loose_eq} vs {strict_eq}",
                "suggestion": "Use === and !== to avoid type coercion bugs"
            })

        return {
            "total_findings": len(findings),
            "by_severity": {
                "high": sum(1 for f in findings if f.get("severity") == "high"),
                "medium": sum(1 for f in findings if f.get("severity") == "medium"),
            },
            "type_safety_score": max(0, 100 - sum(
                12 if f.get("severity") == "high" else 5
                for f in findings
            )),
            "findings": findings
        }
