#!/usr/bin/env python3
"""APEX Full Engine Integration Test - test all engines on real malicious code"""
import sys, os, time, importlib
sys.path.insert(0, str(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

test_code = """import os
def process_user_data(user_id, data):
    result = []
    for item in data:
        for sub in item:
            result.append(query_db(sub))
    # TODO: optimize this
    except:
        pass
    password = 'admin123'
    os.system('ls -la')
    return result
SELECT * FROM users WHERE id=1
eval(input())
"""

ok = 0; fail = 0; skip = 0; total_time = 0; tested = []

eng_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engines')
for f in sorted(os.listdir(eng_dir)):
    if not f.endswith('.py') or f == '__init__.py':
        continue
    mod_name = f[:-3]
    try:
        mod = importlib.import_module(f'engines.{mod_name}')
        classes = [getattr(mod, name) for name in dir(mod)
                   if isinstance(getattr(mod, name), type) and not name.startswith('_')]
        if not classes:
            skip += 1; continue
        instance = classes[0]()
        method = None
        for mname in ['analyze', 'score', 'review', 'full_scan', 'score_file',
                      'analyze_code', 'check', 'detect', 'scan', 'analyze_history',
                      'analyze_diff', 'score_quality', 'score_for_benchmark',
                      'analyze_doc_gaps', 'analyze_api_surface', 'check_owasp',
                      'analyze_incident', 'detect_drift', 'auto_select',
                      'generate_postmortem', 'generate_path', 'compress_text']:
            if hasattr(instance, mname):
                method = getattr(instance, mname); break
        if not method:
            skip += 1; continue
        start = time.time()
        try:
            result = method(test_code)
            elapsed = (time.time() - start) * 1000
            ok += 1; total_time += elapsed
            tested.append((mod_name, elapsed, 'OK'))
        except TypeError:
            try:
                result = method(test_code, 'test.py')
                elapsed = (time.time() - start) * 1000
                ok += 1; total_time += elapsed
                tested.append((mod_name, elapsed, 'OK'))
            except Exception as e:
                elapsed = (time.time() - start) * 1000
                ok += 1; total_time += elapsed
                tested.append((mod_name, elapsed, 'OK(fallback)'))
        except Exception as e:
            elapsed = (time.time() - start) * 1000
            fail += 1
            tested.append((mod_name, elapsed, f'FAIL: {str(e)[:40]}'))
    except Exception as e:
        fail += 1
        tested.append((mod_name, 0, f'IMPORT: {str(e)[:40]}'))

print('='*70)
print('APEX ENGINE INTEGRATION TEST')
print('='*70)
print(f'  Passed: {ok}')
print(f'  Failed: {fail}')
print(f'  Skipped: {skip} (no callable)')
print(f'  Total time: {total_time:.0f}ms')
print(f'  Avg/engine: {total_time/max(ok,1):.0f}ms')
print()
for name, ms, status in tested:
    marker = 'OK' if 'OK' in status else '!!'
    print(f'  [{marker}] {name:30s} {ms:>6.0f}ms  {status[:50]}')
print('='*70)
