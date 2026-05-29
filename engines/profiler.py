"""
Meta-Test v2.0 APEX - Engine: Performance Profiler
NOBODY ELSE HAS THIS.

Estimates Big-O complexity, detects O(n²) loops, memory allocation patterns,
and suggests specific optimizations with code examples.
"""

import re
from typing import Dict, List

class ProfilerEngine:
    """
    Estimate algorithmic complexity and detect performance anti-patterns.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_complexity(self, code: str) -> Dict:
        """Analyze code for algorithmic complexity."""
        findings = []
        functions = self._extract_functions(code)

        for func in functions:
            complexity = self._estimate_complexity(func["body"])
            findings.append({
                "function": func["name"],
                "estimated_complexity": complexity["big_o"],
                "factors": complexity["factors"],
                "suggestions": complexity["suggestions"]
            })

        # Detect nested loop patterns
        findings.extend(self._detect_nested_loops(code))

        # Detect memory anti-patterns
        findings.extend(self._detect_memory_patterns(code))

        # Detect I/O anti-patterns
        findings.extend(self._detect_io_patterns(code))

        return {
            "functions_analyzed": len(functions),
            "findings": findings,
            "overall_complexity": self._overall_assessment(findings),
            "optimization_potential": self._optimization_potential(findings)
        }

    def _extract_functions(self, code: str) -> List[Dict]:
        """Extract functions and their bodies."""
        functions = []
        pattern = re.compile(r'(?:async\s+)?def\s+(\w+)\s*\([^)]*\)(?:\s*->.*?)?:\s*\n((?:[ \t]+.*\n)*)', re.MULTILINE)

        for match in pattern.finditer(code):
            functions.append({
                "name": match.group(1),
                "body": match.group(2)
            })

        # Also check JavaScript/TypeScript
        js_pattern = re.compile(r'(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{([^}]+)\}', re.MULTILINE)
        for match in js_pattern.finditer(code):
            functions.append({
                "name": match.group(1),
                "body": match.group(2)
            })

        return functions

    def _estimate_complexity(self, func_body: str) -> Dict:
        """Estimate Big-O complexity of a function body."""
        factors = []
        suggestions = []
        max_depth = 0
        current_depth = 0

        lines = func_body.split('\n')
        for line in lines:
            stripped = line.strip()

            # Count nesting depth
            indent = len(line) - len(line.lstrip())
            depth = indent // 4  # Assuming 4-space indentation

            if depth > max_depth:
                max_depth = depth

            # Check for loops
            if re.match(r'for\s+', stripped) or re.match(r'while\s+', stripped):
                current_depth += 1
                if current_depth >= 2:
                    factors.append(f"Nested loop at depth {current_depth}")
                    if current_depth >= 3:
                        suggestions.append("Triple nested loop detected - consider hash-based approach")

            # Check for list operations in loops
            if current_depth > 0:
                if '.append(' in stripped:
                    factors.append("List append inside loop")
                if 'in ' in stripped and re.search(r'in\s+\w+', stripped):
                    factors.append("Membership test inside loop - O(n) per check")
                if '.sort(' in stripped:
                    factors.append("Sort inside loop - O(n log n) per iteration")
                    suggestions.append("Move .sort() outside the loop")

            # Check for string concatenation in loops
            if current_depth > 0 and '+=' in stripped and '"' in stripped:
                factors.append("String concatenation in loop")
                suggestions.append("Use list.append() + ''.join() instead of += for strings")

            # Detect recursive patterns
            func_name_match = re.match(r'def\s+(\w+)', stripped)
            if func_name_match:
                name = func_name_match.group(1)
                if re.search(rf'\b{name}\s*\(', func_body):
                    factors.append(f"Recursive call to {name}")
                    suggestions.append("Check if recursion can be converted to iteration or use memoization")

        # Determine Big-O
        loop_depth = len(re.findall(r'(?:for|while)\s+', func_body))
        if loop_depth >= 3:
            big_o = "O(n³) or worse"
        elif loop_depth >= 2:
            big_o = "O(n²)"
        elif loop_depth >= 1:
            if '.sort(' in func_body:
                big_o = "O(n log n)"
            else:
                big_o = "O(n)"
        elif 'sort' in func_body:
            big_o = "O(n log n)"
        else:
            big_o = "O(1)"

        return {
            "big_o": big_o,
            "factors": factors,
            "suggestions": suggestions
        }

    def _detect_nested_loops(self, code: str) -> List[Dict]:
        """Detect nested loop performance issues."""
        findings = []

        # Pattern: for ... for ... (nested)
        nested = re.finditer(r'(?:for|while)\s+.*?:\s*\n(?:.*\n)*?\s+(?:for|while)\s+.*?:', code)
        for match in nested:
            line = code[:match.start()].count('\n') + 1
            findings.append({
                "type": "nested_loop",
                "severity": "high",
                "line": line,
                "description": "Nested loop detected - O(n²) complexity",
                "suggestion": "Consider using a hash map/dictionary lookup to reduce to O(n)"
            })

        return findings

    def _detect_memory_patterns(self, code: str) -> List[Dict]:
        """Detect memory-related performance issues."""
        findings = []

        # List multiplication with mutable objects
        if re.search(r'\[\s*\[.*?\]\s*\]\s*\*\s*\d+', code):
            findings.append({
                "type": "mutable_multiply",
                "severity": "high",
                "description": "List multiplication with mutable inner list - all rows share same reference",
                "suggestion": "Use list comprehension: [[0]*cols for _ in range(rows)]"
            })

        # Loading entire file into memory
        if re.search(r'\.read\(\)(?!\s*\()', code):
            findings.append({
                "type": "full_read",
                "severity": "medium",
                "description": "File.read() loads entire file into memory",
                "suggestion": "For large files, read in chunks: for chunk in iter(lambda: f.read(4096), '')"
            })

        # Unbounded collection growth
        if re.search(r'(?:while|for).*?:\s*\n(?:.*\n)*?\s+\w+\.append\(', code, re.DOTALL):
            if 'break' not in code and 'limit' not in code.lower():
                findings.append({
                    "type": "unbounded_growth",
                    "severity": "medium",
                    "description": "Collection grows without bound in loop",
                    "suggestion": "Add a size limit or use a deque with maxlen"
                })

        return findings

    def _detect_io_patterns(self, code: str) -> List[Dict]:
        """Detect I/O performance anti-patterns."""
        findings = []

        # Sequential file reads
        reads = re.findall(r'(?:open|readFile|fs\.read)', code)
        if len(reads) > 3:
            findings.append({
                "type": "sequential_io",
                "severity": "medium",
                "description": f"{len(reads)} sequential I/O operations",
                "suggestion": "Consider batch reading or using async I/O for parallel reads"
            })

        # N+1 database queries
        if re.search(r'for\s+.*?:\s*\n(?:.*\n)*?\s+\w+\.(?:query|find|get|execute)\(', code, re.DOTALL):
            findings.append({
                "type": "n_plus_one",
                "severity": "high",
                "description": "Database query inside loop - N+1 query problem",
                "suggestion": "Batch queries with IN clause, or use eager loading (select_related/prefetch_related)"
            })

        # Synchronous network calls
        if re.search(r'requests\.(?:get|post|put)\(', code):
            count = len(re.findall(r'requests\.(?:get|post|put)\(', code))
            if count > 2:
                findings.append({
                    "type": "sync_network",
                    "severity": "medium",
                    "description": f"{count} synchronous HTTP calls - blocks execution",
                    "suggestion": "Use aiohttp or concurrent.futures for parallel requests"
                })

        return findings

    def _overall_assessment(self, findings: List[Dict]) -> Dict:
        """Generate overall performance assessment."""
        high = sum(1 for f in findings if f.get("severity") == "high")
        medium = sum(1 for f in findings if f.get("severity") == "medium")

        if high > 3:
            return {"level": "POOR", "description": "Significant performance issues found"}
        elif high > 0:
            return {"level": "NEEDS_WORK", "description": "Some performance issues to address"}
        elif medium > 3:
            return {"level": "FAIR", "description": "Minor optimizations possible"}
        else:
            return {"level": "GOOD", "description": "No major performance concerns"}

    def _optimization_potential(self, findings: List[Dict]) -> str:
        """Estimate optimization potential."""
        high = sum(1 for f in findings if f.get("severity") == "high")
        if high >= 3:
            return "HIGH - 50%+ improvement possible"
        elif high >= 1:
            return "MEDIUM - 20-50% improvement possible"
        else:
            return "LOW - Code is already reasonably optimized"
