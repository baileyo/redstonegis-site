# Adds up the current leases by the state the land is in, for the infographic on the leasing Home page.
# lease_data/summary.json only has totals by BLM state office, and one office can cover several states (New Mexico's
# also runs Texas, Oklahoma and Kansas; Eastern States runs everything east of the Mississippi). The first two letters
# of a serial number are the state of the land. Runs on every deploy, so it follows the weekly push from Aurelius1.
import collections, glob, json, os

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public_lands', 'leasing', 'lease_data')
states = {}
for path in sorted(glob.glob(os.path.join(DATA, 'leases', '*.json'))):
    office = os.path.basename(path)[:2]
    with open(path, encoding='utf-8') as f:
        for r in json.load(f):
            s = states.setdefault(r['s'][:2], {'leases': 0, 'acres': 0, 'offices': collections.Counter()})
            s['leases'] += 1
            s['acres'] += r['a'] or 0
            s['offices'][office] += 1
with open(os.path.join(DATA, 'summary.json'), encoding='utf-8') as f:
    summary = json.load(f)
out = {'as_of': summary['as_of'], 'by_state': {
    k: {'leases': v['leases'], 'acres': round(v['acres']), 'office': v['offices'].most_common(1)[0][0]} for k, v in sorted(states.items())}}
if not states or sum(s['leases'] for s in states.values()) != sum(s['leases'] for s in summary['by_state'].values()):
    raise SystemExit('The lease files and summary.json do not agree, so by_state.json was not written')
with open(os.path.join(DATA, 'by_state.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, separators=(',', ':'))
print('%d states, %d leases, %d acres' % (len(states), sum(s['leases'] for s in states.values()), sum(s['acres'] for s in states.values())))
