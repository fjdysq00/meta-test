"""
Meta-Test v2.0 APEX - Engine: Documentation Completeness Checker
NOBODY ELSE HAS THIS.

Checks if all public APIs, classes, and functions are documented.
Generates documentation coverage reports.
"""

import re
from typing import Dict, List

class DocCompletenessEngine:
    """
    Check documentation completeness for code.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_python(self, code: str) -> Dict:
        """Check Python code documentation completeness."""
        findings = []
        documented = 0
        undocumented = 0

        # Find all functions and check for docstrings
        func_pattern = re.compile(r'^(\s*)(async\s+)?def\s+(\w+)\s*\([^)]*\)(?:\s*->.*?)?:\s*\n(\s+)(.*?)(?=\n\S|\Z)', re.MULTILINE | re.DOTALL)

        for match in func_pattern.finditer(code):
            indent = match.group(1)
            name = match.group(3)
            body_start = match.group(5)

            # Skip private methods (but include __init__, __str__)
            if name.startswith('_') and name not in ('__init__', '__str__', '__repr__', '__call__'):
                continue

            # Check for docstring
            has_docstring = bool(re.match(r'\s*(?:"""|\'\'\')', body_start))

            if has_docstring:
                documented += 1
                # Check docstring quality
                doc_match = re.search(r'(?:"""|\'\'\')(.*?)(?:"""|\'\'\')', body_start, re.DOTALL)
                if doc_match:
                    doc = doc_match.group(1)
                    if len(doc.strip()) < 10:
                        findings.append({
                            "type": "thin_docstring",
                            "severity": "low",
                            "function": name,
                            "description": f"Function '{name}' has minimal docstring (< 10 chars)",
                            "suggestion": "Add description, parameters, return value, and exceptions"
                        })
                    # Check for Args/Returns sections
                    if '(' in match.group(0) and 'Args' not in doc and 'Parameters' not in doc and 'params' not in doc.lower():
                        params = re.findall(r'(\w+)\s*(?::\s*\w+)?(?:\s*=\s*\w+)?', match.group(0).split('(', 1)[1].split(')')[0] if '(' in match.group(0) else '')
                        params = [p for p in params if p not in ('self', 'cls', '')]
                        if params:
                            findings.append({
                                "type": "missing_param_docs",
                                "severity": "medium",
                                "function": name,
                                "description": f"Function '{name}' has {len(params)} params but no Args section",
                                "suggestion": "Add Args: section documenting each parameter"
                            })
            else:
                undocumented += 1
                findings.append({
                    "type": "missing_docstring",
                    "severity": "high" if not name.startswith('_') else "medium",
                    "function": name,
                    "description": f"Function '{name}' has no docstring",
                    "suggestion": f'Add docstring: def {name}(...): """Description."""'
                })

        # Check classes
        class_pattern = re.compile(r'^class\s+(\w+)(?:\(.*?\))?:\s*\n(.*?)(?=\nclass\s|\Z)', re.MULTILINE | re.DOTALL)
        for match in class_pattern.finditer(code):
            name = match.group(1)
            body = match.group(2)

            has_docstring = bool(re.search(r'^\s*(?:"""|\'\'\')', body, re.MULTILINE))
            if not has_docstring:
                findings.append({
                    "type": "missing_class_docstring",
                    "severity": "high",
                    "function": name,
                    "description": f"Class '{name}' has no docstring",
                    "suggestion": f'Add docstring explaining the class purpose and usage'
                })

        total = documented + undocumented
        coverage = documented / max(total, 1) * 100

        return {
            "total_public_functions": total,
            "documented": documented,
            "undocumented": undocumented,
            "documentation_coverage": round(coverage, 1),
            "findings": findings,
            "quality_score": max(0, round(coverage - len(findings) * 2, 1))
        }

    def analyze_js_ts(self, code: str) -> Dict:
        """Check JavaScript/TypeScript documentation completeness."""
        findings = []

        # Find exported functions
        exported_funcs = re.findall(r'export\s+(?:async\s+)?(?:function|const)\s+(\w+)', code)
        jsdoc_count = len(re.findall(r'/\*\*.*?\*/', code, re.DOTALL))

        total = len(exported_funcs)
        documented = min(jsdoc_count, total)
        undocumented = total - documented

        for func_name in exported_funcs:
            # Check if there's a JSDoc before it
            pattern = rf'/\*\*.*?\*/\s*(?:export\s+)?(?:async\s+)?(?:function|const)\s+{re.escape(func_name)}'
            if not re.search(pattern, code, re.DOTALL):
                findings.append({
                    "type": "missing_jsdoc",
                    "severity": "high",
                    "function": func_name,
                    "description": f"Exported function '{func_name}' has no JSDoc",
                    "suggestion": f"Add JSDoc: /** {func_name} description */"
                })

        coverage = documented / max(total, 1) * 100

        return {
            "total_exported": total,
            "documented": documented,
            "undocumented": undocumented,
            "documentation_coverage": round(coverage, 1),
            "findings": findings
        }

    def generate_docs_template(self, code: str, language: str = "python") -> str:
        """Generate documentation templates for undocumented functions."""
        templates = []

        if language == "python":
            func_pattern = re.compile(r'(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)(?:\s*->\s*(\w+))?', re.MULTILINE)
            for match in func_pattern.finditer(code):
                name = match.group(1)
                params_str = match.group(2)
                return_type = match.group(3) or "None"

                if name.startswith('_'):
                    continue

                params = [p.strip().split(':')[0].strip() for p in params_str.split(',') if p.strip() and p.strip() not in ('self', 'cls')]

                template = f'    """\n    TODO: Describe {name}.\n\n'
                if params:
                    template += "    Args:\n"
                    for p in params:
                        template += f"        {p}: TODO: Describe parameter.\n"
                template += f"\n    Returns:\n        TODO: Describe return value ({return_type}).\n"
                template += '    """'
                templates.append({"function": name, "template": template})

        return "\n".join(f"# Template for {t['function']}:\n{t['template']}" for t in templates[:10])
