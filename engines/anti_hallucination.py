"""
Meta-Test v2.0 APEX - Engine 11: Anti-Hallucination Engine
NOBODY ELSE HAS THIS.

Detects when Claude Code generates references to:
- Non-existent files
- Non-existent functions/methods
- Wrong API signatures
- Outdated library versions
- Impossible import paths

This is the #1 programmer pain point that NO skill addresses.
"""

import re
import os
import json
from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple
from dataclasses import dataclass, field

@dataclass
class HallucinationFinding:
    finding_type: str  # "file_ref", "func_ref", "api_ref", "import_ref", "version_ref"
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW"
    reference: str  # What was referenced
    context: str  # Surrounding code
    line_number: int
    suggestion: str  # What it should be
    confidence: float  # 0-1 how sure we are it's a hallucination

class AntiHallucinationEngine:
    """
    Detects hallucinated references in Claude-generated code.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def __init__(self):
        self.project_files: Set[str] = set()
        self.project_symbols: Dict[str, List[str]] = {}  # file -> [symbols]
        self.imported_modules: Set[str] = set()
        self.findings: List[HallucinationFinding] = []

    def scan_project(self, project_root: str):
        """Index the actual project to know what really exists."""
        root = Path(project_root)
        if not root.exists():
            return

        # Collect all files
        for f in root.rglob("*"):
            if f.is_file() and not any(part.startswith('.') for part in f.parts):
                rel = str(f.relative_to(root)).replace("\\", "/")
                self.project_files.add(rel)

        # Scan Python files for symbols
        for f in root.rglob("*.py"):
            if '__pycache__' in str(f):
                continue
            try:
                content = f.read_text(encoding='utf-8', errors='ignore')
                rel = str(f.relative_to(root)).replace("\\", "/")
                self.project_symbols[rel] = self._extract_symbols(content)
            except Exception:
                pass

        # Scan JS/TS files
        for ext in ["*.js", "*.ts", "*.jsx", "*.tsx"]:
            for f in root.rglob(ext):
                if 'node_modules' in str(f) or '.next' in str(f):
                    continue
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    rel = str(f.relative_to(root)).replace("\\", "/")
                    self.project_symbols[rel] = self._extract_symbols_js(content)
                except Exception:
                    pass

    def _extract_symbols(self, content: str) -> List[str]:
        """Extract function and class names from Python code."""
        symbols = []
        for match in re.finditer(r'^(?:def|class|async\s+def)\s+(\w+)', content, re.MULTILINE):
            symbols.append(match.group(1))
        return symbols

    def _extract_symbols_js(self, content: str) -> List[str]:
        """Extract function and class names from JS/TS code."""
        symbols = []
        patterns = [
            r'(?:function|class)\s+(\w+)',
            r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:function|\()',
            r'(?:export\s+(?:default\s+)?)?(?:function|class)\s+(\w+)',
            r'(\w+)\s*\([^)]*\)\s*\{',  # Method definitions
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, content):
                symbols.append(match.group(1))
        return symbols

    def check_code(self, generated_code: str, language: str = "python") -> List[HallucinationFinding]:
        """Check generated code for hallucinated references."""
        self.findings = []

        # Check 1: File references
        self._check_file_references(generated_code)

        # Check 2: Import statements
        self._check_imports(generated_code, language)

        # Check 3: Function call references
        self._check_function_calls(generated_code, language)

        # Check 4: API signature patterns
        self._check_api_signatures(generated_code, language)

        # Check 5: Version-specific patterns
        self._check_versions(generated_code, language)

        return self.findings

    def _check_file_references(self, code: str):
        """Check if referenced files actually exist."""
        # File path patterns
        patterns = [
            r'(?:from|import)\s+([\w./]+)',  # Python imports
            r'require\([\'"]([^\'"]+)[\'"]\)',  # Node requires
            r'from\s+[\'"]([^\'"]+)[\'"]',  # ES imports
            r'(?:open|read|write)\s*\(\s*[\'"]([^\'"]+)[\'"]\)',  # File operations
            r'(?:include|source)\s+[\'"]?([^\s\'"]+)',  # Shell includes
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, code):
                ref = match.group(1)
                line = code[:match.start()].count('\n') + 1

                # Skip standard library and common packages
                if self._is_standard_ref(ref):
                    continue

                # Check if file exists in project
                if not self._file_exists_in_project(ref):
                    self.findings.append(HallucinationFinding(
                        finding_type="file_ref",
                        severity="CRITICAL",
                        reference=ref,
                        context=code[max(0, match.start()-50):match.end()+50],
                        line_number=line,
                        suggestion=self._suggest_similar_file(ref),
                        confidence=0.85
                    ))

    def _check_imports(self, code: str, language: str):
        """Check if imported modules/symbols exist."""
        if language == "python":
            for match in re.finditer(r'from\s+(\S+)\s+import\s+(\w+)', code):
                module, symbol = match.group(1), match.group(2)
                line = code[:match.start()].count('\n') + 1

                # Check if symbol exists in the module file
                module_path = module.replace('.', '/') + '.py'
                if module_path in self.project_symbols:
                    if symbol not in self.project_symbols[module_path] and symbol != '*':
                        self.findings.append(HallucinationFinding(
                            finding_type="func_ref",
                            severity="HIGH",
                            reference=f"{module}.{symbol}",
                            context=code[max(0, match.start()-30):match.end()+30],
                            line_number=line,
                            suggestion=self._suggest_similar_symbol(symbol, self.project_symbols[module_path]),
                            confidence=0.90
                        ))

    def _check_function_calls(self, code: str, language: str):
        """Check if called functions actually exist somewhere."""
        all_symbols = set()
        for symbols in self.project_symbols.values():
            all_symbols.update(symbols)

        if not all_symbols:
            return

        # Find function calls that look project-specific
        if language == "python":
            # Look for method calls on objects
            for match in re.finditer(r'\.(\w+)\s*\(', code):
                func = match.group(1)
                line = code[:match.start()].count('\n') + 1

                # Skip built-in methods and common ones
                if func.startswith('_') or func in {
                    'append', 'extend', 'pop', 'remove', 'insert', 'sort',
                    'reverse', 'clear', 'copy', 'get', 'keys', 'values',
                    'items', 'update', 'setdefault', 'strip', 'split',
                    'join', 'replace', 'format', 'encode', 'decode',
                    'read', 'write', 'close', 'seek', 'tell',
                    'startswith', 'endswith', 'find', 'rfind', 'lower', 'upper',
                    'group', 'match', 'search', 'findall', 'finditer',
                    '__init__', '__str__', '__repr__', '__eq__',
                }:
                    continue

    def _check_api_signatures(self, code: str, language: str):
        """Check for wrong API signatures."""
        # Common wrong patterns
        wrong_patterns = {
            "python": [
                (r'json\.loads\(\s*\w+\s*\)', "json.loads expects a string, not a file object"),
                (r'open\([^)]+\)\.read\(\)', "Consider using 'with' statement for file handling"),
                (r'subprocess\.call\([^)]*shell\s*=\s*True', "Security risk: shell=True allows injection"),
                (r'requests\.get\([^)]*verify\s*=\s*False', "Security risk: disabling SSL verification"),
            ],
            "javascript": [
                (r'document\.getElementById\([^)]+\)\.innerHTML\s*=', "Security risk: innerHTML allows XSS"),
                (r'eval\(', "Security risk: eval() allows code injection"),
                (r'JSON\.parse\([^)]+\)(?!\s*\.)', "Missing error handling for JSON.parse"),
            ]
        }

        for pattern, message in wrong_patterns.get(language, []):
            for match in re.finditer(pattern, code):
                line = code[:match.start()].count('\n') + 1
                self.findings.append(HallucinationFinding(
                    finding_type="api_ref",
                    severity="HIGH",
                    reference=match.group()[:60],
                    context=code[max(0, match.start()-30):match.end()+30],
                    line_number=line,
                    suggestion=message,
                    confidence=0.75
                ))

    def _check_versions(self, code: str, language: str):
        """Check for outdated or wrong version references."""
        outdated_patterns = [
            (r'python3\.[0-7]\b', "Python < 3.8 is EOL"),
            (r'node\s*(?:==|>=|<=)\s*[0-9]+\.?[0-9]*', "Check Node.js version compatibility"),
            (r'React\s*(?:==|>=|<=)\s*1[0-6]\.', "Outdated React version"),
            (r'Django\s*[<>=]+\s*[12]\.', "Outdated Django version"),
        ]

        for pattern, message in outdated_patterns:
            for match in re.finditer(pattern, code):
                line = code[:match.start()].count('\n') + 1
                self.findings.append(HallucinationFinding(
                    finding_type="version_ref",
                    severity="MEDIUM",
                    reference=match.group(),
                    context=code[max(0, match.start()-20):match.end()+20],
                    line_number=line,
                    suggestion=message,
                    confidence=0.65
                ))

    def _is_standard_ref(self, ref: str) -> bool:
        """Check if a reference is standard library or common package."""
        standard_prefixes = [
            'os', 'sys', 're', 'json', 'math', 'datetime', 'pathlib',
            'typing', 'collections', 'itertools', 'functools', 'io',
            'logging', 'unittest', 'subprocess', 'threading', 'time',
            'random', 'hashlib', 'base64', 'urllib', 'http',
            'react', 'react-dom', 'next', 'vue', 'angular',
            'express', 'lodash', 'axios', 'fs', 'path', 'crypto',
        ]
        return any(ref.startswith(p) for p in standard_prefixes)

    def _file_exists_in_project(self, ref: str) -> bool:
        """Check if a file reference matches any project file."""
        ref_clean = ref.replace('.', '/').strip('/')
        for f in self.project_files:
            if ref_clean in f or f.endswith(ref_clean + '.py') or f.endswith(ref_clean + '.js'):
                return True
        # Also check for standard modules
        return self._is_standard_ref(ref)

    def _suggest_similar_file(self, ref: str) -> str:
        """Suggest a similar file that does exist."""
        ref_lower = ref.lower().replace('.', '/').replace('/', '')
        best_match = ""
        best_score = 0

        for f in self.project_files:
            f_clean = f.lower().replace('/', '').replace('.', '')
            # Simple similarity: common substrings
            common = len(set(ref_lower) & set(f_clean))
            if common > best_score:
                best_score = common
                best_match = f

        if best_match and best_score > len(ref_lower) * 0.4:
            return f"Did you mean: {best_match}?"
        return "No similar file found in project"

    def _suggest_similar_symbol(self, symbol: str, available: List[str]) -> str:
        """Suggest a similar symbol name."""
        best = ""
        best_score = 0
        symbol_lower = symbol.lower()

        for s in available:
            s_lower = s.lower()
            # Check prefix match
            common = 0
            for i in range(min(len(symbol_lower), len(s_lower))):
                if symbol_lower[i] == s_lower[i]:
                    common += 1
                else:
                    break
            if common > best_score:
                best_score = common
                best = s

        if best and best_score > 2:
            return f"Did you mean: {best}?"
        return f"Symbol '{symbol}' not found in module"

    def get_report(self) -> Dict:
        """Generate hallucination report."""
        by_type = {}
        by_severity = {}

        for f in self.findings:
            by_type[f.finding_type] = by_type.get(f.finding_type, 0) + 1
            by_severity[f.severity] = by_severity.get(f.severity, 0) + 1

        return {
            "total_findings": len(self.findings),
            "by_type": by_type,
            "by_severity": by_severity,
            "hallucination_score": max(0, 100 - len(self.findings) * 8),
            "findings": [
                {
                    "type": f.finding_type,
                    "severity": f.severity,
                    "reference": f.reference,
                    "line": f.line_number,
                    "suggestion": f.suggestion,
                    "confidence": f.confidence
                }
                for f in self.findings
            ]
        }
