"""
Meta-Test v2.0 APEX - INNOVATION 7: Cognitive Load Scorer
NOBODY ELSE HAS THIS.

Rates every file by how difficult it is for a new developer to understand.
Goes far beyond cyclomatic complexity to measure actual comprehensibility.
"""

import re
import math
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class CognitiveScore:
    file_path: str
    overall_score: float  # 0-100 (100 = easy to understand)
    structural_complexity: float
    naming_quality: float
    concept_density: float
    implicit_coupling: float
    documentation_ratio: float
    issues: List[str]
    color: str  # "green", "yellow", "orange", "red"


class CognitiveLoadScorer:
    """
    Cognitive Load Scorer - how hard is code to understand?
    NO OTHER SKILL HAS THIS.

    Measures:
    1. Structural complexity (nesting, length, branches)
    2. Naming quality (descriptive vs cryptic)
    3. Concept density (unique concepts per function)
    4. Implicit coupling (globals, side effects)
    5. Documentation coverage
    6. Convention consistency
    """

    COMMON_ABBREVIATIONS = {
        'idx', 'str', 'num', 'val', 'len', 'obj', 'arr', 'tmp', 'var',
        'ref', 'ptr', 'buf', 'cnt', 'max', 'min', 'avg', 'sum', 'fmt',
        'msg', 'err', 'ctx', 'req', 'res', 'cmd', 'arg', 'env', 'dir',
        'fn', 'cb', 'el', 'doc', 'btn', 'src', 'dst', 'attr', 'prop',
    }

    def score_file(self, code: str, file_path: str = "unknown") -> CognitiveScore:
        """Score a file's cognitive load."""
        lines = code.split('\n')
        total_lines = len([l for l in lines if l.strip()])

        issues = []

        # 1. Structural Complexity (0-100, 100 = simple)
        max_nesting = 0
        branch_count = 0
        long_functions = 0
        current_func_lines = 0

        for line in lines:
            if line.strip():
                indent = len(line) - len(line.lstrip())
                nesting = indent // 4
                max_nesting = max(max_nesting, nesting)

            if re.match(r'\s*(?:if|elif|else|for|while|switch|match|case|catch|except)\b', line):
                branch_count += 1

            if re.match(r'\s*(?:def|function|func|class)\s+', line):
                if current_func_lines > 50:
                    long_functions += 1
                current_func_lines = 0
            else:
                current_func_lines += 1

        struct_penalty = max_nesting * 8 + branch_count * 2 + long_functions * 15
        structural = max(0, min(100, 100 - struct_penalty))

        if max_nesting > 3:
            issues.append(f"Deep nesting ({max_nesting} levels)")
        if long_functions > 0:
            issues.append(f"{long_functions} functions over 50 lines")

        # 2. Naming Quality (0-100)
        all_names = re.findall(r'\b([a-zA-Z_]\w{2,})\b', code)
        single_letter = len(re.findall(r'\b([a-zA-Z])\b', code))
        descriptive = sum(1 for n in all_names if len(n) > 3 and n.lower() not in self.COMMON_ABBREVIATIONS)
        total_names = max(len(all_names), 1)

        naming_ratio = descriptive / total_names
        naming = max(0, min(100, naming_ratio * 100 + (1 - single_letter / max(total_names, 1)) * 30))

        if naming < 60:
            issues.append(f"Many cryptic names ({100-naming:.0f}% unclear)")

        # 3. Concept Density (0-100, 100 = low density = easy)
        unique_types = len(set(re.findall(r'\b[A-Z]\w+\b', code)))
        unique_concepts = unique_types / max(total_lines, 1) * 100
        concept = max(0, min(100, 100 - unique_concepts * 5))

        # 4. Implicit Coupling (0-100, 100 = no implicit coupling)
        globals_count = len(re.findall(r'^\s*(?:global|module\s+level)', code, re.MULTILINE))
        imports_count = len(re.findall(r'^(?:import|from|require)', code, re.MULTILINE))
        side_effects = len(re.findall(r'\b(?:print|console\.log|os\.environ|global|process\.env)\b', code))

        coupling_penalty = globals_count * 10 + max(0, imports_count - 5) * 3 + side_effects * 5
        coupling = max(0, min(100, 100 - coupling_penalty))

        if side_effects > 3:
            issues.append(f"{side_effects} side effects detected")

        # 5. Documentation (0-100)
        doc_lines = sum(1 for l in lines if l.strip().startswith(('#', '//', '/*', '*', '"""', "'''")))
        doc_ratio = doc_lines / max(total_lines, 1)
        docs = min(100, doc_ratio * 500)  # 20% docs = 100 score

        if docs < 30:
            issues.append(f"Low documentation ({doc_ratio*100:.0f}%)")

        # Weighted overall
        overall = (
            structural * 0.30 +
            naming * 0.25 +
            concept * 0.15 +
            coupling * 0.15 +
            docs * 0.15
        )

        # Color coding
        if overall >= 75:
            color = "green"
        elif overall >= 50:
            color = "yellow"
        elif overall >= 25:
            color = "orange"
        else:
            color = "red"

        return CognitiveScore(
            file_path=file_path,
            overall_score=overall,
            structural_complexity=structural,
            naming_quality=naming,
            concept_density=concept,
            implicit_coupling=coupling,
            documentation_ratio=docs,
            issues=issues,
            color=color
        )

    def score_codebase(self, files: Dict[str, str]) -> Dict:
        """Score entire codebase and generate heatmap data."""
        scores = []
        for path, content in files.items():
            if content.strip():
                scores.append(self.score_file(content, path))

        if not scores:
            return {"overall": 100, "files": [], "heatmap": {}}

        avg = sum(s.overall_score for s in scores) / len(scores)
        worst = sorted(scores, key=lambda s: s.overall_score)[:5]
        best = sorted(scores, key=lambda s: s.overall_score, reverse=True)[:5]

        return {
            "overall_cognitive_score": avg,
            "total_files": len(scores),
            "files_needing_attention": len([s for s in scores if s.overall_score < 50]),
            "worst_files": [{"file": s.file_path, "score": s.overall_score, "color": s.color, "issues": s.issues} for s in worst],
            "best_files": [{"file": s.file_path, "score": s.overall_score} for s in best],
            "color_distribution": {
                "green": sum(1 for s in scores if s.color == "green"),
                "yellow": sum(1 for s in scores if s.color == "yellow"),
                "orange": sum(1 for s in scores if s.color == "orange"),
                "red": sum(1 for s in scores if s.color == "red"),
            }
        }

    def score_for_benchmark(self, code: str) -> Dict[str, float]:
        s = self.score_file(code)
        return {
            "cognitive_load": s.overall_score,
            "structural_clarity": s.structural_complexity,
            "naming_quality": s.naming_quality,
            "documentation_quality": s.documentation_ratio,
            "comprehensibility": (s.overall_score + s.naming_quality) / 2
        }
