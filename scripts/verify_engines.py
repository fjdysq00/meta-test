#!/usr/bin/env python3
"""Verify all engines work correctly."""
import sys
sys.path.insert(0, '.')

print('=' * 70)
print('Meta-Test v2.0 APEX - Engine Verification')
print('=' * 70)

errors = []
passed = []

# Engine 6: Memory
try:
    from engines.memory import MemoryEngine
    mem = MemoryEngine()
    mem.store('test memory content', 'instinct', ['test'])
    results = mem.search('test memory')
    mem.record_instinct('test trigger', 'test response', True)
    stats = mem.get_stats()
    passed.append('Memory Engine')
    print(f'  [PASS] Memory Engine - memories:{stats["total_memories"]}, instincts:{stats["total_instincts"]}')
except Exception as e:
    errors.append(('Memory Engine', str(e)))
    print(f'  [FAIL] Memory Engine: {e}')

# Engine 7: Security
try:
    from engines.security import SecurityEngine
    sec = SecurityEngine()
    code = 'cursor.execute("SELECT * FROM users WHERE id = " + user_id)'
    scan = sec.full_scan(code, 'test.py')
    zt = sec.zero_trust_check('read file', {'source': 'user', 'intent': 'debug'})
    passed.append('Security Engine')
    print(f'  [PASS] Security Engine - score:{scan["overall_score"]}, findings:{scan["total_findings"]}')
except Exception as e:
    errors.append(('Security Engine', str(e)))
    print(f'  [FAIL] Security Engine: {e}')

# Engine 8: Optimizer
try:
    from engines.optimizer import TokenOptimizer
    opt = TokenOptimizer()
    compressed, report = opt.compress_text('It is worth noting that this is a test. In order to verify.')
    route = opt.route_task('medium', 'generate')
    cost = opt.estimate_task_cost(1000, 500)
    passed.append('Token Optimizer')
    print(f'  [PASS] Token Optimizer - saved:{report["percent_saved"]:.1f}%, route:{route["model"]}')
except Exception as e:
    errors.append(('Token Optimizer', str(e)))
    print(f'  [FAIL] Token Optimizer: {e}')

# Engine 9: Workflow
try:
    from engines.workflow import WorkflowEngine
    wf = WorkflowEngine()
    spec = wf.create_spec('Test', 'Build test', ['Req 1'], approach='Simple approach')
    wf.set_persona('architect')
    passed.append('Workflow Engine')
    print(f'  [PASS] Workflow Engine - spec OK, persona:architect')
except Exception as e:
    errors.append(('Workflow Engine', str(e)))
    print(f'  [FAIL] Workflow Engine: {e}')

# Engine 10: Knowledge
try:
    from engines.knowledge import KnowledgeEngine
    kn = KnowledgeEngine()
    kn.index_code('def foo(): pass\ndef bar(): foo()', 'test.py', 'python')
    result = kn.query('foo')
    stats = kn.get_stats()
    passed.append('Knowledge Engine')
    print(f'  [PASS] Knowledge Engine - nodes:{stats["total_nodes"]}, edges:{stats["total_edges"]}')
except Exception as e:
    errors.append(('Knowledge Engine', str(e)))
    print(f'  [FAIL] Knowledge Engine: {e}')

# Engine 11: Anti-Hallucination
try:
    from engines.anti_hallucination import AntiHallucinationEngine
    ah = AntiHallucinationEngine()
    ah.project_files = {'src/utils.py', 'src/main.py'}
    ah.project_symbols = {'src/utils.py': ['helper', 'validate_input']}
    findings = ah.check_code('from nonexistent_module import fake_func\nprint("hello")')
    report = ah.get_report()
    passed.append('Anti-Hallucination')
    print(f'  [PASS] Anti-Hallucination - findings:{report["total_findings"]}')
except Exception as e:
    errors.append(('Anti-Hallucination', str(e)))
    print(f'  [FAIL] Anti-Hallucination: {e}')

# Engine 12: Debt Calculator
try:
    from engines.debt_calculator import TechnicalDebtEngine
    debt = TechnicalDebtEngine()
    items = debt.analyze_file('# TODO: fix\nexcept:\n  pass\ndef a(b,c,d,e,f,g,h):\n    42\n', 'test.py')
    report = debt.get_report()
    passed.append('Debt Calculator')
    print(f'  [PASS] Debt Calculator - debt:${report["summary"]["total_debt_usd"]}, findings:{report["summary"]["total_findings"]}')
except Exception as e:
    errors.append(('Debt Calculator', str(e)))
    print(f'  [FAIL] Debt Calculator: {e}')

# Engine 13: Predictive Bug
try:
    from engines.predictive_bug import PredictiveBugEngine
    pb = PredictiveBugEngine()
    code = 'def process(data):\n    r = data.name.first.upper()\n    return r\n'
    predictions = pb.analyze_code(code, 'test.py')
    report = pb.get_report()
    passed.append('Predictive Bug')
    print(f'  [PASS] Predictive Bug - predictions:{report["total_predictions"]}')
except Exception as e:
    errors.append(('Predictive Bug', str(e)))
    print(f'  [FAIL] Predictive Bug: {e}')

# Engine 14: Test Prioritizer
try:
    from engines.test_prioritizer import SmartTestPriorityEngine, ChangedFile
    tp = SmartTestPriorityEngine()
    result = tp.suggest_test_subset([ChangedFile('src/auth.py', 50, 'modified')])
    passed.append('Test Prioritizer')
    print(f'  [PASS] Test Prioritizer - selected:{result["summary"]["selected"]}')
except Exception as e:
    errors.append(('Test Prioritizer', str(e)))
    print(f'  [FAIL] Test Prioritizer: {e}')

# Engine 15: Code DNA
try:
    from engines.code_dna import CodeDNAEngine
    dna = CodeDNAEngine()
    check = dna.check_style_match('def my_function():\n    return True\n')
    passed.append('Code DNA')
    print(f'  [PASS] Code DNA - match_score:{check["match_score"]}')
except Exception as e:
    errors.append(('Code DNA', str(e)))
    print(f'  [FAIL] Code DNA: {e}')

# Engine 16: Dead Code
try:
    from engines.dead_code import DeadCodeEngine
    dc = DeadCodeEngine()
    findings = dc.analyze_code('import os\nimport sys\ndef unused():\n    return 42\nx = 1\n', 'test.py')
    report = dc.get_report()
    passed.append('Dead Code')
    print(f'  [PASS] Dead Code - findings:{report["total_dead_code"]}, types:{report["by_type"]}')
except Exception as e:
    errors.append(('Dead Code', str(e)))
    print(f'  [FAIL] Dead Code: {e}')

# Summary
print()
print('=' * 70)
total = len(passed) + len(errors)
print(f'RESULTS: {len(passed)}/{total} engines passed, {len(errors)} failed')
if errors:
    print('FAILURES:')
    for name, err in errors:
        print(f'  - {name}: {err}')
else:
    print('ALL ENGINES OPERATIONAL')
print('=' * 70)
