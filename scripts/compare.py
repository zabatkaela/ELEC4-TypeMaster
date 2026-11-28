"""Run identical scoring contracts against original and engineered functions.
No Flask server or database needed. The baseline source is never modified.
"""
import ast
import json
from pathlib import Path
from services.typing_engine import TypingEngine, TypingError

ROOT = Path(__file__).resolve().parents[1]

def baseline_function(path=None):
    path = path or ROOT / 'ai-slop/app.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'calculate_result')
    namespace = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), namespace)
    return namespace['calculate_result']

CASES = (
    ('Perfect input', 'hello', 'hello', 30, {'wpm':2.0,'accuracy':100.0}),
    ('Incorrect characters must not inflate WPM', 'hello', 'hxllo', 30, {'wpm':1.6,'accuracy':80.0}),
    ('All characters wrong', 'hello', 'xxxxx', 30, {'wpm':0.0,'accuracy':0.0}),
    ('Empty typed text', 'hello', '', 30, {'wpm':0.0,'accuracy':0.0}),
    ('Partial correct text', 'hello', 'hel', 30, {'wpm':1.2,'accuracy':100.0}),
    ('Zero elapsed time', 'hello', 'hello', 0, 'TypingError'),
    ('Negative elapsed time', 'hello', 'hello', -1, 'TypingError'),
    ('Non-string typed input', 'hello', None, 30, 'TypingError'),
    ('Excessively long input', 'hello', 'x'*206, 30, 'TypingError'),
)

def observe(func, target, typed, seconds):
    try:
        result = func(target, typed, seconds)
        return {key:result[key] for key in ('wpm','accuracy')}
    except Exception as exc:
        return type(exc).__name__

def compare(path=None):
    before = baseline_function(path)
    after = TypingEngine().score
    rows = []
    for name, target, typed, seconds, expected in CASES:
        b, a = (observe(f,target,typed,seconds) for f in (before,after))
        rows.append({'case':name,'expected':expected,'baseline':b,'engineered':a,
                     'baseline_pass':b==expected,'engineered_pass':a==expected})
    return {'scope':'Identical Python scoring contracts; not full HTTP or performance tests.',
            'baseline_passed':sum(r['baseline_pass'] for r in rows),
            'engineered_passed':sum(r['engineered_pass'] for r in rows), 'total':len(rows),'cases':rows}

def main():
    report=compare()
    out=ROOT/'docs/comparison-results.json'
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    print(f"Baseline: {report['baseline_passed']}/{report['total']} passed; engineered: {report['engineered_passed']}/{report['total']} passed.")
    return int(report['engineered_passed'] != report['total'])

if __name__=='__main__':
    raise SystemExit(main())
