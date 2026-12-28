"""A new person from an existing one.   python new.py NAME --from maya [--set body/height_cm=182 look/skin/tone=#8a5a3c ...]
Writes people/NAME.json: one plain file, change anything in it. All words are explained in the skill's references/settings.md."""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda n: os.path.join(HERE, 'people', n + '.json')
def value(s):
    try: return json.loads(s)
    except ValueError: return s
def main():
    a = argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('--from', dest='src', default='maya'); a.add_argument('--set', nargs='*', default=[]); a.add_argument('--force', action='store_true'); o = a.parse_args()
    if os.path.exists(P(o.name)) and not o.force: sys.exit('people/%s.json is there already (--force to write over it)' % o.name)
    j = json.load(open(P(o.src), encoding='utf8')); j['id'] = o.name; j.pop('kind', None)
    for s in o.set:
        k, _, v = s.partition('='); d = j; parts = k.split('/')
        for x in parts[:-1]: d = d[int(x)] if isinstance(d, list) else d.setdefault(x, {})
        if isinstance(d, list): d[int(parts[-1])] = value(v)
        else: d[parts[-1]] = value(v)
    if j['body'].get('age', 25) < 18: sys.exit('only adults: age 18 or more')
    json.dump(j, open(P(o.name), 'w', encoding='utf8'), indent=1); print('people/%s.json   see it:  python sheet.py %s' % (o.name, o.name))
if __name__ == '__main__': main()
