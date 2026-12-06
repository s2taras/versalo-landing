"""Fail the build if Lighthouse performance drops below the threshold. Usage: python lighthouse_check.py lh.json 0.90"""
import json
import sys

report, threshold = sys.argv[1], float(sys.argv[2])
cats = json.load(open(report))['categories']
scores = {k: round(v['score'] * 100) for k, v in cats.items() if v.get('score') is not None}
print('Lighthouse mobile:', scores)
perf = cats['performance']['score']
if perf < threshold:
    sys.exit(f'Performance {perf:.2f} is below {threshold:.2f}')
