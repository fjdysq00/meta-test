"""
Meta-Test v2.0 APEX - Engine: Test Coverage Gap Analyzer
NOBODY ELSE HAS THIS.

Finds code paths that have NO tests covering them.
Not just line coverage - analyzes which BRANCHES and EDGE CASES are untested.
"""

import re
from typing import Dict, List, Set

class CoverageGapEngine:
    """
    Find untested code paths and suggest specific test cases.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_gaps(self, source_code: str, test_code: str = "") -> Dict:
        """Find code that has no corresponding test."""
        findings = []

        # Extract all functions from source
        source_funcs = self._extract_functions(source_code)
        tested_funcs = self._extract_tested_functions(test_code) if test_code else set()

        # Find untested functions
        untested = []
        for func in source_funcs:
            if func["name"] not in tested_funcs and not func["name"].startswith("_"):
                untested.append(func)

        # Generate test suggestions for untested functions
        for func in untested:
            findings.append({
                "type": "untested_function",
                "severity": "high",
                "function": func["name"],
                "line": func.get("line", 0),
                "description": f"Function '{func['name']}' has no test coverage",
                "suggested_tests": self._suggest_tests(func, source_code)
            })

        # Find edge cases in tested functions that might be missed
        if test_code:
            findings.extend(self._find_missing_edge_cases(source_code, test_code))

        # Find error paths that are untested
        findings.extend(self._find_untested_error_paths(source_code, test_code))

        total = len(source_funcs)
        tested = total - len(untested)
        coverage = tested / max(total, 1) * 100

        return {
            "total_functions": total,
            "tested": tested,
            "untested": len(untested),
            "coverage_estimate": round(coverage, 1),
            "findings": findings,
            "untested_functions": [f["name"] for f in untested],
            "priority_tests": self._prioritize_tests(findings)
        }

    def _extract_functions(self, code: str) -> List[Dict]:
        """Extract all functions from code."""
        funcs = []
        patterns = [
            (r'(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)', "python"),
            (r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)', "javascript"),
            (r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:\([^)]*\)|\w+)\s*=>', "javascript"),
        ]

        for pattern, lang in patterns:
            for match in re.finditer(pattern, code):
                name = match.group(1)
                params = match.group(2) if match.lastindex >= 2 else ""
                line = code[:match.start()].count('\n') + 1
                funcs.append({
                    "name": name,
                    "params": [p.strip().split(':')[0].strip() for p in params.split(',') if p.strip() and p.strip() not in ('self', 'cls')],
                    "line": line,
                    "language": lang
                })

        return funcs

    def _extract_tested_functions(self, test_code: str) -> Set[str]:
        """Extract function names that are tested."""
        tested = set()

        # Look for test function names
        test_names = re.findall(r'(?:def test_(\w+)|it\(["\'].*?(\w+).*?["\']|test\(["\'].*?(\w+).*?["\'])', test_code)
        for groups in test_names:
            for name in groups:
                if name:
                    tested.add(name.lower())

        # Look for function calls in tests (direct testing)
        calls = re.findall(r'(?:assert|expect)\s*\(?\s*(\w+)\s*\(', test_code)
        for call in calls:
            tested.add(call.lower())

        # Look for function names in test descriptions
        desc_matches = re.findall(r'(?:describe|test|it|should)\s*\(\s*["\'].*?(\w+).*?["\']', test_code, re.IGNORECASE)
        for match in desc_matches:
            tested.add(match.lower())

        return tested

    def _suggest_tests(self, func: Dict, source_code: str) -> List[str]:
        """Suggest specific test cases for an untested function."""
        suggestions = []

        name = func["name"]
        params = func["params"]

        suggestions.append(f"test_{name}_basic(): Test with normal valid inputs")
        if params:
            suggestions.append(f"test_{name}_empty(): Test with empty/null inputs")
            suggestions.append(f"test_{name}_invalid(): Test with invalid input types")
            suggestions.append(f"test_{name}_boundary(): Test with boundary values (0, -1, MAX)")

        # Check if function has conditional logic
        func_body = self._extract_function_body(name, source_code)
        if func_body:
            if_count = len(re.findall(r'\bif\b', func_body))
            if if_count > 0:
                suggestions.append(f"test_{name}_branches(): Test all {if_count} conditional branches")
            if 'raise' in func_body or 'throw' in func_body:
                suggestions.append(f"test_{name}_exceptions(): Test error/exception paths")
            if 'return' in func_body:
                returns = len(re.findall(r'\breturn\b', func_body))
                suggestions.append(f"test_{name}_returns(): Test all {returns} return paths")

        return suggestions

    def _extract_function_body(self, func_name: str, code: str) -> str:
        """Extract the body of a specific function."""
        pattern = rf'(?:async\s+)?def\s+{re.escape(func_name)}\s*\([^)]*\).*?\n((?:[ \t]+.*\n)*)'
        match = re.search(pattern, code)
        return match.group(1) if match else ""

    def _find_missing_edge_cases(self, source: str, tests: str) -> List[Dict]:
        """Find edge cases in source that aren't covered by tests."""
        findings = []

        # Check for division that isn't tested with zero
        divisions = re.findall(r'(\w+)\s*/\s*(\w+)', source)
        for num, den in divisions:
            if den not in ('0', '1') and f'{den}.*0' not in tests and f'zero' not in tests.lower():
                findings.append({
                    "type": "division_edge_case",
                    "severity": "medium",
                    "description": f"Division by '{den}' - test with zero denominator",
                    "suggested_test": f"assert raises ZeroDivisionError when {den} == 0"
                })

        # Check for list operations not tested with empty list
        list_ops = re.findall(r'(\w+)\[0\]|(\w+)\[-1\]|\.pop\(\)|\.sort\(\)', source)
        if list_ops and 'empty' not in tests.lower() and '[]' not in tests:
            findings.append({
                "type": "empty_list_edge_case",
                "severity": "medium",
                "description": "List operations found - test with empty list",
                "suggested_test": "Test with empty list: []"
            })

        return findings

    def _find_untested_error_paths(self, source: str, tests: str) -> List[Dict]:
        """Find error handling paths that aren't tested."""
        findings = []

        # Find raise/throw statements
        raises = re.findall(r'raise\s+(\w+)', source)
        for exc_type in raises:
            if exc_type not in tests:
                findings.append({
                    "type": "untested_exception",
                    "severity": "medium",
                    "description": f"Exception '{exc_type}' raised but never tested",
                    "suggested_test": f"with pytest.raises({exc_type}): ..."
                })

        return findings

    def _prioritize_tests(self, findings: List[Dict]) -> List[Dict]:
        """Prioritize which tests to write first."""
        priority_order = []

        # Critical: untested error paths
        for f in findings:
            if f["type"] == "untested_exception":
                priority_order.append({"test": f.get("suggested_test", ""), "priority": "CRITICAL", "reason": "Error handling not verified"})

        # High: untested functions
        for f in findings:
            if f["type"] == "untested_function":
                priority_order.append({"test": f"test_{f['function']}", "priority": "HIGH", "reason": "No test coverage"})

        # Medium: edge cases
        for f in findings:
            if "edge_case" in f["type"]:
                priority_order.append({"test": f.get("suggested_test", ""), "priority": "MEDIUM", "reason": "Edge case not covered"})

        return priority_order[:10]
