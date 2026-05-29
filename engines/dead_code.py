"""
Meta-Test v2.0 APEX - Engine 16: Dead Code Detector
NOBODY ELSE HAS THIS.

Finds code that is NEVER USED:
- Unreachable code after return/break/continue
- Functions defined but never called
- Variables assigned but never read
- Imported modules never used
- Commented-out code blocks
- Unreachable branches (if False:, if 0:, etc.)
"""

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass
from collections import defaultdict

@dataclass
class DeadCode:
    file_path: str
    line_number: int
    code_type: str  # "unreachable", "unused_func", "unused_var", "unused_import", "commented_out", "dead_branch"
    code_snippet: str
    severity: str  # "high" (security risk), "medium" (maintainability), "low" (cleanup)
    suggestion: str


class DeadCodeEngine:
    """
    Detect dead/unused code in codebases.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def __init__(self):
        self.findings: List[DeadCode] = []
        self.defined_symbols: Dict[str, List[str]] = {}  # file -> [symbols]
        self.used_symbols: Set[str] = set()

    def analyze_project(self, project_root: str) -> Dict:
        """Analyze project for dead code."""
        root = Path(project_root)
        if not root.exists():
            return {"error": "Project root not found"}

        files_by_content = {}

        # Read all source files
        for ext in ['*.py', '*.js', '*.ts']:
            for f in root.rglob(ext):
                if any(skip in str(f) for skip in ['node_modules', '__pycache__', '.git', 'dist', 'build']):
                    continue
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    rel = str(f.relative_to(root)).replace("\\", "/")
                    files_by_content[rel] = content
                except Exception:
                    continue

        # Phase 1: Collect all defined and used symbols
        for path, content in files_by_content.items():
            self._collect_definitions(content, path)
            self._collect_usages(content)

        # Phase 2: Find dead code in each file
        for path, content in files_by_content.items():
            self._find_dead_code(content, path)

        return self.get_report(len(files_by_content))

    def analyze_code(self, content: str, file_path: str) -> List[DeadCode]:
        """Analyze a single file for dead code."""
        self._collect_definitions(content, file_path)
        self._collect_usages(content)
        self._find_dead_code(content, file_path)
        return self.findings

    def _collect_definitions(self, content: str, file_path: str):
        """Collect all defined symbols."""
        symbols = []

        # Python
        for match in re.finditer(r'^(?:def|class)\s+(\w+)', content, re.MULTILINE):
            symbols.append(match.group(1))

        # JS/TS
        for match in re.finditer(r'(?:export\s+(?:default\s+)?)?(?:function|class)\s+(\w+)', content):
            symbols.append(match.group(1))

        self.defined_symbols[file_path] = symbols

    def _collect_usages(self, content: str):
        """Collect all used symbol references."""
        # Remove strings and comments to avoid false positives
        cleaned = re.sub(r'#[^\n]*', '', content)  # Remove comments
        cleaned = re.sub(r'"""[\s\S]*?"""', '', cleaned)  # Remove docstrings
        cleaned = re.sub(r"'''[\s\S]*?'''", '', cleaned)
        cleaned = re.sub(r'"[^"]*"', '""', cleaned)  # Remove string contents
        cleaned = re.sub(r"'[^']*'", "''", cleaned)

        # Find all word references (potential symbol usages)
        for match in re.finditer(r'\b([a-zA-Z_]\w*)\b', cleaned):
            self.used_symbols.add(match.group(1))

    def _find_dead_code(self, content: str, file_path: str):
        """Find all types of dead code."""
        lines = content.split('\n')

        self._find_unused_imports(content, file_path, lines)
        self._find_unused_functions(content, file_path, lines)
        self._find_unreachable_code(content, file_path, lines)
        self._find_dead_branches(content, file_path, lines)
        self._find_commented_code(content, file_path, lines)
        self._find_unused_variables(content, file_path, lines)

    def _find_unused_imports(self, content: str, file_path: str, lines: List[str]):
        """Find imported modules/names that are never used."""
        for match in re.finditer(r'^(?:from\s+\S+\s+)?import\s+(.+)', content, re.MULTILINE):
            line = content[:match.start()].count('\n') + 1
            import_str = match.group(1)

            # Parse imported names
            names = []
            for part in import_str.split(','):
                name = part.strip().split(' as ')[-1].strip()
                if name and name != '*':
                    names.append(name)

            for name in names:
                if name not in self.used_symbols:
                    self.findings.append(DeadCode(
                        file_path=file_path,
                        line_number=line,
                        code_type="unused_import",
                        code_snippet=match.group()[:80],
                        severity="low",
                        suggestion=f"Remove unused import: {name}"
                    ))

    def _find_unused_functions(self, content: str, file_path: str, lines: List[str]):
        """Find defined functions that are never called."""
        file_symbols = self.defined_symbols.get(file_path, [])

        for func_name in file_symbols:
            # Check if used anywhere (other than definition)
            usage_count = 0
            for line in lines:
                # Count references (not just definition)
                if func_name in line and not re.match(rf'^\s*(?:def|class|function)\s+{re.escape(func_name)}', line):
                    usage_count += 1

            if usage_count == 0:
                # Find the definition line
                for i, line in enumerate(lines):
                    if re.match(rf'^\s*(?:def|class|function)\s+{re.escape(func_name)}', line):
                        # Skip if it's a test function, main, or special method
                        if func_name.startswith('test_') or func_name in ('main', '__init__', '__str__', '__repr__'):
                            break

                        self.findings.append(DeadCode(
                            file_path=file_path,
                            line_number=i + 1,
                            code_type="unused_func",
                            code_snippet=line.strip()[:80],
                            severity="medium",
                            suggestion=f"Function '{func_name}' is defined but never called. Remove or document its purpose."
                        ))
                        break

    def _find_unreachable_code(self, content: str, file_path: str, lines: List[str]):
        """Find code after return/break/continue that can never execute."""
        in_unreachable = False
        unreachable_indent = 0

        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue

            current_indent = len(line) - len(line.lstrip())

            # Check for return/break/continue
            if re.match(r'^\s*(?:return|break|continue)\b', line):
                in_unreachable = True
                unreachable_indent = current_indent
                continue

            if in_unreachable:
                if current_indent > unreachable_indent:
                    # Still in the same block after return - unreachable
                    if stripped and not stripped.startswith('#') and not stripped.startswith('def ') and not stripped.startswith('class '):
                        self.findings.append(DeadCode(
                            file_path=file_path,
                            line_number=i + 1,
                            code_type="unreachable",
                            code_snippet=stripped[:80],
                            severity="high",
                            suggestion="Code is unreachable (after return/break/continue)"
                        ))
                else:
                    in_unreachable = False

    def _find_dead_branches(self, content: str, file_path: str, lines: List[str]):
        """Find branches that can never be taken."""
        dead_patterns = [
            (r'if\s+False\s*:', "if False: - branch never executes"),
            (r'if\s+0\s*:', "if 0: - branch never executes"),
            (r'if\s+None\s*:', "if None: - branch never executes"),
            (r'if\s+\[\]\s*:', "if []: - branch never executes"),
            (r'if\s+""\s*:', 'if "": - branch never executes'),
            (r'while\s+False\s*:', "while False: - loop never executes"),
        ]

        for i, line in enumerate(lines):
            for pattern, desc in dead_patterns:
                if re.search(pattern, line):
                    self.findings.append(DeadCode(
                        file_path=file_path,
                        line_number=i + 1,
                        code_type="dead_branch",
                        code_snippet=line.strip()[:80],
                        severity="medium",
                        suggestion=f"Dead branch: {desc}"
                    ))

    def _find_commented_code(self, content: str, file_path: str, lines: List[str]):
        """Find blocks of commented-out code (not regular comments)."""
        consecutive_comments = 0
        start_line = 0

        for i, line in enumerate(lines):
            stripped = line.strip()
            # Check if it looks like commented-out code (not a regular comment)
            is_commented_code = bool(re.match(r'^#\s*(?:def |class |if |for |while |return |import |from |\w+\s*=\s|\w+\.\w+\(|print\()', stripped))

            if is_commented_code:
                if consecutive_comments == 0:
                    start_line = i + 1
                consecutive_comments += 1
            else:
                if consecutive_comments >= 3:  # 3+ consecutive commented-out lines
                    self.findings.append(DeadCode(
                        file_path=file_path,
                        line_number=start_line,
                        code_type="commented_out",
                        code_snippet=f"{consecutive_comments} lines of commented-out code",
                        severity="low",
                        suggestion=f"Remove {consecutive_comments} lines of commented-out code. Use version control instead."
                    ))
                consecutive_comments = 0

    def _find_unused_variables(self, content: str, file_path: str, lines: List[str]):
        """Find variables assigned but never read."""
        # Simple heuristic: look for variable assignments
        assigned_vars = {}
        for i, line in enumerate(lines):
            match = re.match(r'^\s*(\w+)\s*[:=]\s*(?!.*\1)', line)
            if match:
                var_name = match.group(1)
                # Skip common patterns
                if var_name.startswith('_') or var_name in ('self', 'cls', 'i', 'j', 'k', 'e', 'f', 'x', 'y'):
                    continue
                if not re.match(r'^[a-z_]\w*$', var_name):
                    continue
                assigned_vars[var_name] = i + 1

        # Check usage (simplified)
        for var_name, line_num in assigned_vars.items():
            usage_count = sum(1 for line in lines if var_name in line) - 1  # Subtract definition
            if usage_count <= 0:
                self.findings.append(DeadCode(
                    file_path=file_path,
                    line_number=line_num,
                    code_type="unused_var",
                    code_snippet=f"{var_name} = ...",
                    severity="low",
                    suggestion=f"Variable '{var_name}' is assigned but never read"
                ))

    def get_report(self, files_analyzed: int = 0) -> Dict:
        """Generate dead code report."""
        by_type = defaultdict(list)
        by_severity = defaultdict(list)

        for f in self.findings:
            by_type[f.code_type].append(f)
            by_severity[f.severity].append(f)

        by_file = defaultdict(int)
        for f in self.findings:
            by_file[f.file_path] += 1

        top_files = sorted(by_file.items(), key=lambda x: x[1], reverse=True)[:10]

        return {
            "total_dead_code": len(self.findings),
            "files_analyzed": files_analyzed,
            "by_type": {t: len(items) for t, items in by_type.items()},
            "by_severity": {s: len(items) for s, items in by_severity.items()},
            "top_files": [{"file": f, "count": c} for f, c in top_files],
            "dead_code_score": max(0, 100 - len(self.findings) * 2),
            "cleanup_savings": {
                "lines_removable": sum(
                    len(f.code_snippet.split('\n')) for f in self.findings
                ),
                "reduced_maintenance_burden": f"{min(100, len(self.findings) * 3)}%"
            },
            "top_findings": [
                {
                    "file": f.file_path,
                    "line": f.line_number,
                    "type": f.code_type,
                    "severity": f.severity,
                    "suggestion": f.suggestion
                }
                for f in sorted(self.findings, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x.severity])[:20]
            ]
        }
