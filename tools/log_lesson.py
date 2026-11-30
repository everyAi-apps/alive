#!/usr/bin/env python3
"""log_lesson.py - append a lesson to learnings/LEARNINGS.md so the skill improves with use.

  python3 tools/log_lesson.py --domain web --tool css --problem "..." --fix "..." --evidence "..."
  python3 tools/log_lesson.py --list [--domain web]      # show lessons, open ones first
  python3 tools/log_lesson.py --repeats                   # problems that appear more than once (promote these)

MIT License. Part of the "alive" animation skill.
"""
import argparse, datetime, os, re, collections

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'learnings', 'LEARNINGS.md')


def entries():
    text = open(LOG).read()
    out = []
    for m in re.finditer(r'^## (\d{4}-\d{2}-\d{2}) \| ([^|]+)\| (.+)\n((?:(?!^## ).*\n?)*)', text, re.M):
        body = m.group(4)
        get = lambda k: (re.search(rf'^{k}: (.*)$', body, re.M) or [None, ''])[1].strip()
        out.append({'date': m.group(1), 'domain': m.group(2).strip(), 'tool': m.group(3).strip(),
                    'problem': get('problem'), 'fix': get('fix'), 'status': get('status')})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--domain'); ap.add_argument('--tool', default='any')
    ap.add_argument('--problem'); ap.add_argument('--fix'); ap.add_argument('--evidence', default='')
    ap.add_argument('--status', default='open')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--repeats', action='store_true')
    a = ap.parse_args()
    if a.list:
        es = [e for e in entries() if not a.domain or e['domain'] == a.domain]
        for e in sorted(es, key=lambda e: (not e['status'].startswith('open'), e['date'])):
            print(f"[{e['status']}] {e['date']} {e['domain']}/{e['tool']}: {e['problem']} -> {e['fix']}")
        return
    if a.repeats:
        words = lambda s: frozenset(w for w in re.findall(r'[a-z]{4,}', s.lower()))
        es = entries(); seen = collections.defaultdict(list)
        for i, e in enumerate(es):
            for j in range(i):
                A, B = words(e['problem']), words(es[j]['problem'])
                if A and B and len(A & B) / len(A | B) > 0.35:
                    seen[j].append(i)
        for j, ks in seen.items():
            print(f"repeat: {es[j]['problem']}  ({1 + len(ks)} times) -> promote into a reference and add an eval")
        if not seen:
            print('no repeats yet')
        return
    if not (a.domain and a.problem and a.fix):
        ap.error('--domain, --problem and --fix are required to log a lesson')
    block = (f"\n## {datetime.date.today().isoformat()} | {a.domain} | {a.tool}\n"
             f"problem: {a.problem}\nfix: {a.fix}\nevidence: {a.evidence}\nstatus: {a.status}\n")
    with open(LOG, 'a') as f:
        f.write(block)
    print('logged to', os.path.normpath(LOG))


if __name__ == '__main__':
    main()
