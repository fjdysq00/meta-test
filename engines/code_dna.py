"""
Meta-Test v2.0 APEX - Engine 15: Code DNA Fingerprinting
NOBODY ELSE HAS THIS.

Creates a unique "DNA fingerprint" of a codebase - its architectural DNA.
Identifies patterns, conventions, coding style, and structural characteristics.
Used to:
- Detect when generated code doesn't match project DNA (style inconsistency)
- Track how codebase DNA evolves over time
- Compare DNA between projects
- Auto-generate style guides from DNA analysis
"""

import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass, field
from collections import Counter, defaultdict

@dataclass
class CodeDNA:
    fingerprint: str  # Unique hash
    style_profile: Dict
    architecture_pattern: str
    naming_conventions: Dict
    complexity_profile: Dict
    language_distribution: Dict
    pattern_signatures: List[str]
    health_indicators: Dict


class CodeDNAEngine:
    """
    Creates a DNA fingerprint of any codebase.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def __init__(self):
        self.dna: Optional[CodeDNA] = None

    def analyze_project(self, project_root: str) -> CodeDNA:
        """Generate DNA fingerprint of a project."""
        root = Path(project_root)
        if not root.exists():
            return self._empty_dna()

        # Collect all source files
        files_by_lang = defaultdict(list)
        all_content = []

        for ext, lang in [('.py', 'python'), ('.js', 'javascript'), ('.ts', 'typescript'),
                          ('.go', 'go'), ('.rs', 'rust'), ('.java', 'java')]:
            for f in root.rglob(f'*{ext}'):
                if any(skip in str(f) for skip in ['node_modules', '__pycache__', '.git', 'dist', 'build', 'vendor']):
                    continue
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    rel = str(f.relative_to(root)).replace("\\", "/")
                    files_by_lang[lang].append({"path": rel, "content": content})
                    all_content.append(content)
                except Exception:
                    continue

        # Analyze each dimension
        style = self._analyze_style(all_content)
        naming = self._analyze_naming(all_content)
        complexity = self._analyze_complexity(all_content)
        arch = self._detect_architecture(root, files_by_lang)
        patterns = self._detect_patterns(all_content)
        health = self._health_indicators(all_content, files_by_lang)

        # Generate fingerprint hash
        dna_string = json.dumps({
            "style": style, "naming": naming, "complexity": complexity,
            "arch": arch, "patterns": sorted(patterns)
        }, sort_keys=True)
        fingerprint = hashlib.md5(dna_string.encode()).hexdigest()[:16]

        lang_dist = {lang: len(files) for lang, files in files_by_lang.items()}

        self.dna = CodeDNA(
            fingerprint=fingerprint,
            style_profile=style,
            architecture_pattern=arch,
            naming_conventions=naming,
            complexity_profile=complexity,
            language_distribution=lang_dist,
            pattern_signatures=patterns,
            health_indicators=health
        )
        return self.dna

    def _analyze_style(self, contents: List[str]) -> Dict:
        """Analyze coding style."""
        indent_sizes = Counter()
        line_lengths = []
        comment_density = 0
        docstring_count = 0
        total_lines = 0

        for content in contents:
            lines = content.split('\n')
            total_lines += len(lines)

            for line in lines:
                # Indentation
                if line and line[0] == ' ':
                    spaces = len(line) - len(line.lstrip())
                    if spaces > 0 and spaces % 2 == 0:
                        indent_sizes[spaces // 2] += 1
                    elif spaces > 0:
                        indent_sizes[spaces] += 1

                line_lengths.append(len(line))

                # Comments
                stripped = line.strip()
                if stripped.startswith('#') or stripped.startswith('//'):
                    comment_density += 1

                # Docstrings
                if '"""' in line or "'''" in line:
                    docstring_count += 1

        avg_line_len = sum(line_lengths) / max(len(line_lengths), 1)
        dominant_indent = indent_sizes.most_common(1)[0][0] if indent_sizes else 4

        return {
            "dominant_indent": dominant_indent,
            "avg_line_length": round(avg_line_len, 1),
            "comment_density": round(comment_density / max(total_lines, 1) * 100, 2),
            "docstring_frequency": round(docstring_count / max(total_lines, 1) * 100, 2),
            "max_line_length": max(line_lengths) if line_lengths else 0,
            "style_consistency": round(100 - (len(indent_sizes) * 10), 1)  # Fewer indent sizes = more consistent
        }

    def _analyze_naming(self, contents: List[str]) -> Dict:
        """Analyze naming conventions."""
        snake_case = 0
        camel_case = 0
        pascal_case = 0
        screaming_case = 0
        single_letter = 0
        total_names = 0

        all_text = '\n'.join(contents)

        # Function/class names
        for match in re.finditer(r'(?:def|class|function|const|let|var)\s+(\w+)', all_text):
            name = match.group(1)
            total_names += 1

            if re.match(r'^[a-z]+_[a-z]+', name):
                snake_case += 1
            elif re.match(r'^[a-z]+[A-Z]', name):
                camel_case += 1
            elif re.match(r'^[A-Z][a-z]+[A-Z]', name):
                pascal_case += 1
            elif re.match(r'^[A-Z_]+$', name) and '_' in name:
                screaming_case += 1
            elif len(name) <= 2:
                single_letter += 1

        total = max(total_names, 1)

        # Determine dominant convention
        scores = {
            "snake_case": snake_case,
            "camelCase": camel_case,
            "PascalCase": pascal_case,
            "SCREAMING_CASE": screaming_case,
        }
        dominant = max(scores, key=scores.get) if any(scores.values()) else "unknown"

        return {
            "dominant_convention": dominant,
            "snake_case_pct": round(snake_case / total * 100, 1),
            "camelCase_pct": round(camel_case / total * 100, 1),
            "PascalCase_pct": round(pascal_case / total * 100, 1),
            "SCREAMING_CASE_pct": round(screaming_case / total * 100, 1),
            "single_letter_pct": round(single_letter / total * 100, 1),
            "naming_consistency": round(max(scores.values()) / total * 100 if scores else 0, 1)
        }

    def _analyze_complexity(self, contents: List[str]) -> Dict:
        """Analyze complexity distribution."""
        all_text = '\n'.join(contents)
        total_lines = len(all_text.split('\n'))

        # Count patterns
        if_count = len(re.findall(r'\bif\b', all_text))
        loop_count = len(re.findall(r'\b(?:for|while)\b', all_text))
        try_count = len(re.findall(r'\b(?:try|catch|except)\b', all_text))
        func_count = len(re.findall(r'\b(?:def|function)\b', all_text))
        class_count = len(re.findall(r'\bclass\b', all_text))

        return {
            "total_lines": total_lines,
            "decision_density": round(if_count / max(total_lines, 1) * 100, 2),
            "loop_density": round(loop_count / max(total_lines, 1) * 100, 2),
            "error_handling_density": round(try_count / max(total_lines, 1) * 100, 2),
            "function_density": round(func_count / max(total_lines, 1) * 100, 2),
            "class_density": round(class_count / max(total_lines, 1) * 100, 2),
            "avg_function_size": round(total_lines / max(func_count, 1), 1),
            "complexity_rating": "low" if if_count / max(total_lines, 1) < 0.03 else
                                "medium" if if_count / max(total_lines, 1) < 0.06 else "high"
        }

    def _detect_architecture(self, root: Path, files_by_lang: Dict) -> str:
        """Detect project architecture pattern."""
        all_paths = []
        for lang, files in files_by_lang.items():
            all_paths.extend(f["path"] for f in files)

        path_str = ' '.join(all_paths).lower()

        if 'mvc' in path_str or ('models' in path_str and 'views' in path_str and 'controllers' in path_str):
            return "MVC"
        elif 'src/components' in path_str or 'src/pages' in path_str:
            return "Component-Based (React/Vue)"
        elif 'src/modules' in path_str or 'src/features' in path_str:
            return "Feature-Module"
        elif 'api/' in path_str and 'services/' in path_str:
            return "Service-Oriented"
        elif 'domain/' in path_str and 'infrastructure/' in path_str:
            return "Clean Architecture / DDD"
        elif 'cmd/' in path_str and 'internal/' in path_str:
            return "Go Standard Layout"
        elif any('test' in p for p in all_paths) and len(all_paths) < 20:
            return "Simple / Script"
        else:
            return "Flat / Conventional"

    def _detect_patterns(self, contents: List[str]) -> List[str]:
        """Detect code patterns used."""
        all_text = '\n'.join(contents)
        patterns = []

        if re.search(r'class\s+\w+.*ABC|from\s+abc\s+import', all_text):
            patterns.append("Abstract Base Classes")
        if re.search(r'@\w+\.route|@app\.\w+', all_text):
            patterns.append("Decorator-based Routing")
        if re.search(r'async\s+def|await\s+', all_text):
            patterns.append("Async/Await")
        if re.search(r'dataclass|@dataclass|TypedDict|BaseModel', all_text):
            patterns.append("Data Classes / Pydantic")
        if re.search(r'class\s+\w+.*Enum|IntEnum|StrEnum', all_text):
            patterns.append("Enumerations")
        if re.search(r'logging\.(?:info|debug|error|warning)', all_text):
            patterns.append("Structured Logging")
        if re.search(r'pytest|unittest|describe\(|it\(|test\(', all_text):
            patterns.append("Test Framework")
        if re.search(r'docker|Dockerfile|docker-compose', all_text):
            patterns.append("Containerized")
        if re.search(r'github\.com.*actions|\.github/workflows', all_text):
            patterns.append("CI/CD Pipeline")

        return patterns

    def _health_indicators(self, contents: List[str], files_by_lang: Dict) -> Dict:
        """Calculate codebase health indicators."""
        total_files = sum(len(files) for files in files_by_lang.values())
        total_lines = sum(len(c.split('\n')) for c in contents)
        all_text = '\n'.join(contents)

        todo_count = len(re.findall(r'TODO|FIXME|HACK|XXX', all_text))
        type_hint_count = len(re.findall(r':\s*(?:str|int|float|bool|List|Dict|Optional|Union)', all_text))
        func_count = len(re.findall(r'\bdef\s+\w+', all_text))

        return {
            "total_files": total_files,
            "total_lines": total_lines,
            "todo_count": todo_count,
            "type_hint_coverage": round(type_hint_count / max(func_count, 1) * 100, 1),
            "files_per_language": {lang: len(files) for lang, files in files_by_lang.items()},
            "health_score": max(0, min(100, 100 - todo_count * 2 + type_hint_count * 0.5))
        }

    def analyze_code_inline(self, code: str) -> CodeDNA:
        """Generate DNA from a code snippet directly (no project needed)."""
        contents = [code]
        style = self._analyze_style(contents)
        naming = self._analyze_naming(contents)
        complexity = self._analyze_complexity(contents)

        import hashlib, json
        dna_string = json.dumps({"style": style, "naming": naming}, sort_keys=True)
        fingerprint = hashlib.md5(dna_string.encode()).hexdigest()[:16]

        self.dna = CodeDNA(
            fingerprint=fingerprint,
            style_profile=style,
            architecture_pattern="inline",
            naming_conventions=naming,
            complexity_profile=complexity,
            language_distribution={"unknown": 1},
            pattern_signatures=[],
            health_indicators={"total_lines": len(code.split('\n')), "total_files": 1}
        )
        return self.dna

    def check_style_match(self, generated_code: str) -> Dict:
        """Check if generated code matches project DNA."""
        if not self.dna or self.dna.fingerprint == "empty":
            # Create a basic DNA from the code itself for comparison
            self.analyze_code_inline(generated_code)
            if not self.dna or self.dna.fingerprint == "empty":
                return {"match_score": 80, "issues": [], "total_issues": 0, "project_dna": "none", "project_style": {}}

        issues = []
        style = self.dna.style_profile or {"dominant_indent": 4, "avg_line_length": 80, "max_line_length": 120}
        naming = self.dna.naming_conventions or {"dominant_convention": "snake_case"}

        # Check indentation
        lines = generated_code.split('\n')
        for i, line in enumerate(lines):
            if line and line[0] == ' ':
                spaces = len(line) - len(line.lstrip())
                if spaces % style["dominant_indent"] != 0 and style["dominant_indent"] > 0:
                    issues.append({
                        "line": i + 1,
                        "issue": f"Indent uses {spaces} spaces, project standard is {style['dominant_indent']}",
                        "severity": "low"
                    })

        # Check naming convention
        dominant = naming["dominant_convention"]
        for match in re.finditer(r'(?:def|class|const|let|var)\s+(\w+)', generated_code):
            name = match.group(1)
            if dominant == "snake_case" and re.match(r'^[a-z]+[A-Z]', name):
                issues.append({
                    "line": generated_code[:match.start()].count('\n') + 1,
                    "issue": f"'{name}' uses camelCase but project uses snake_case",
                    "severity": "medium"
                })
            elif dominant == "camelCase" and '_' in name and not name.startswith('_'):
                issues.append({
                    "line": generated_code[:match.start()].count('\n') + 1,
                    "issue": f"'{name}' uses snake_case but project uses camelCase",
                    "severity": "medium"
                })

        # Check line length
        for i, line in enumerate(lines):
            if len(line) > style.get("max_line_length", 120):
                issues.append({
                    "line": i + 1,
                    "issue": f"Line too long ({len(line)} chars, project max ~{style.get('avg_line_length', 80):.0f})",
                    "severity": "low"
                })

        match_score = max(0, 100 - len(issues) * 5)

        return {
            "match_score": match_score,
            "issues": issues[:20],
            "total_issues": len(issues),
            "project_dna": self.dna.fingerprint,
            "project_style": {
                "indent": style["dominant_indent"],
                "naming": naming["dominant_convention"],
                "avg_line_length": style["avg_line_length"]
            }
        }

    def get_dna_report(self) -> Dict:
        """Generate DNA report."""
        if not self.dna:
            return {"error": "No DNA analyzed"}

        return {
            "fingerprint": self.dna.fingerprint,
            "architecture": self.dna.architecture_pattern,
            "style": self.dna.style_profile,
            "naming": self.dna.naming_conventions,
            "complexity": self.dna.complexity_profile,
            "languages": self.dna.language_distribution,
            "patterns": self.dna.pattern_signatures,
            "health": self.dna.health_indicators
        }

    def _empty_dna(self) -> CodeDNA:
        return CodeDNA(
            fingerprint="empty",
            style_profile={}, architecture_pattern="unknown",
            naming_conventions={}, complexity_profile={},
            language_distribution={}, pattern_signatures=[],
            health_indicators={}
        )
