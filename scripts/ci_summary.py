#!/usr/bin/env python3
"""Build GitHub Actions job-summary markdown from real test output (JUnit XML, coverage, Playwright JSON, axe JSON).

Usage: ci_summary.py unit | e2e <browser> | a11y
Markdown goes to stdout (append it to $GITHUB_STEP_SUMMARY). Exit status 1 means a gate failed.
Nothing here is hand-entered: every figure is parsed from files produced by the test run.
"""
import glob
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

REPORTS = 'reports'
COVERAGE_THRESHOLD = 90.0
IMPACTS = ('critical', 'serious', 'moderate', 'minor')


def stamp():
    sha = os.getenv('GITHUB_SHA', 'local')
    return f"**Commit:** `{sha[:12]}` · **Executed:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}"


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def unit():
    total = failed = errors = skipped = 0
    for path in glob.glob(f'{REPORTS}/junit/*.xml'):
        root = ET.parse(path).getroot()
        for suite in [root] if root.tag == 'testsuite' else root.iter('testsuite'):
            total += int(suite.get('tests', 0))
            failed += int(suite.get('failures', 0))
            errors += int(suite.get('errors', 0))
            skipped += int(suite.get('skipped', 0))
    cov = load(f'{REPORTS}/coverage.json')['totals']
    pct = cov['percent_covered']
    passed = total - failed - errors - skipped
    gate = pct >= COVERAGE_THRESHOLD
    ok = total > 0 and failed == 0 and errors == 0 and gate
    print(f"## {'✅' if ok else '❌'} Build, Test and Coverage\n\n{stamp()}\n")
    print('| Metric | Result |\n|---|---|')
    print(f'| Total tests executed | {total} |\n| Passed | {passed} |\n| Failed | {failed + errors} |\n| Skipped | {skipped} |')
    print(f"| Statement coverage | {pct:.2f}% ({cov['covered_lines']}/{cov['num_statements']} statements) |")
    print(f"| Coverage quality gate (≥ {COVERAGE_THRESHOLD:.0f}%) | {'✅ Passed' if gate else '❌ Failed'} |")
    print(f"| Tests discovered | {'✅ Yes' if total else '❌ None found'} |")
    return 0 if ok else 1


def e2e(browser):
    stats = load(f'{REPORTS}/playwright-results-{browser}.json')['stats']
    total = stats['expected'] + stats['unexpected'] + stats['skipped'] + stats['flaky']
    ok = total > 0 and stats['unexpected'] == 0 and stats['flaky'] == 0
    print(f"## {'✅' if ok else '❌'} End-to-End Browser Testing: {browser}\n\n{stamp()}\n")
    print('| Metric | Result |\n|---|---|')
    print(f"| Browser | {browser} |\n| Total tests | {total} |\n| Passed | {stats['expected']} |")
    print(f"| Failed | {stats['unexpected']} |\n| Skipped | {stats['skipped']} |\n| Flaky | {stats['flaky']} |")
    print(f"| Duration | {stats['duration'] / 1000:.1f}s |")
    return 0 if ok else 1


def a11y():
    scans = [load(p) for p in sorted(glob.glob(f'{REPORTS}/accessibility/*.json')) if not p.endswith('summary.json')]
    by_impact = dict.fromkeys(IMPACTS, 0)
    violations = []
    for scan in scans:
        for v in scan['violations']:
            by_impact[v['impact']] = by_impact.get(v['impact'], 0) + 1
            violations.append((scan['scenario'], v))
    pw = glob.glob(f'{REPORTS}/playwright-results-a11y*.json')
    stats = load(pw[0])['stats'] if pw else {}
    total = len(violations)
    ok = bool(scans) and total == 0 and stats.get('unexpected', 1) == 0
    print(f"## {'✅' if ok else '❌'} Accessibility Testing (axe-core, WCAG 2.2 A/AA automated rules)\n\n{stamp()}\n")
    print(f"Scans run: **{len(scans)}** · Playwright checks passed: **{stats.get('expected', 0)}**, failed: **{stats.get('unexpected', 0)}**\n")
    print('| Severity | Violations |\n|---|---|')
    for impact in IMPACTS:
        print(f'| {impact.capitalize()} | {by_impact[impact]} |')
    if violations:
        print('\n| Scenario | Rule | Impact | Affected elements |\n|---|---|---|---|')
        for scenario, v in violations:
            targets = ', '.join(f"`{' '.join(n['target'])}`" for n in v['affectedElements'])
            print(f"| {scenario} | [{v['ruleId']}]({v['helpUrl']}) | {v['impact']} | {targets} |")
    print('\n> Automated testing detects only a subset of WCAG issues. This result is not a statement of full WCAG compliance; '
          'see docs/ACCESSIBILITY.md for the manual checklist.')
    os.makedirs(f'{REPORTS}/accessibility', exist_ok=True)
    with open(f'{REPORTS}/accessibility/summary.json', 'w', encoding='utf-8') as fh:
        json.dump({'scans': len(scans), 'violationsByImpact': by_impact, 'totalViolations': total,
                   'commit': os.getenv('GITHUB_SHA', 'local'),
                   'timestamp': datetime.now(timezone.utc).isoformat()}, fh, indent=2)
    return 0 if ok else 1


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'unit':
        sys.exit(unit())
    if cmd == 'e2e' and len(sys.argv) > 2:
        sys.exit(e2e(sys.argv[2]))
    if cmd == 'a11y':
        sys.exit(a11y())
    sys.exit(__doc__)
