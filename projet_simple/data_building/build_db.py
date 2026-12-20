# Build data/drones.csv = 70 curated rows + rows parsed from Wikipedia (parse_wiki.py output)
import csv, json, re, sys, unicodedata
from urllib.parse import unquote

cur = list(csv.DictReader(open('data/curated_70.csv')))
hdr = list(cur[0].keys())
parsed = json.load(open(sys.argv[1]))
titles = json.load(open(sys.argv[2]))  # list-page title -> country

def k(s):
    s = s.replace('ı', 'i').replace('İ', 'I')
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\(.*?\)', '', s)
    return re.sub(r'[^a-z0-9]', '', s)

def page(r):
    return unquote(r['source'].split('/wiki/')[-1]).replace('_', ' ')

ck = {k(r['name']) for r in cur} | {k(page(r)) for r in cur}
tm = {kk.replace('_', ' ').lower(): v for kk, v in titles.items()}
MFR = {'general atomics': 'United States', 'northrop': 'United States', 'boeing': 'United States', 'lockheed': 'United States',
       'radioplane': 'United States', 'ryan': 'United States', 'aerovironment': 'United States', 'culver': 'United States',
       'beechcraft': 'United States', 'globe': 'United States', 'iai': 'Israel', 'israel aerospace': 'Israel', 'elbit': 'Israel',
       'baykar': 'Turkey', 'turkish aerospace': 'Turkey', 'hesa': 'Iran', 'qods': 'Iran', 'shahed': 'Iran', 'dji': 'China',
       'casc': 'China', 'avic': 'China', 'chengdu': 'China', 'zala': 'Russia', 'kronshtadt': 'Russia', 'tupolev': 'Russia',
       'drdo': 'India', 'bae': 'United Kingdom', 'dassault': 'France', 'sagem': 'France', 'safran': 'France', 'parrot': 'France',
       'rheinmetall': 'Germany', 'ncsist': 'Taiwan', 'denel': 'South Africa', 'skydio': 'United States', 'anduril': 'United States',
       'kratos': 'United States', 'insitu': 'United States', 'textron': 'United States', 'ehang': 'China', 'autel': 'China',
       'yuneec': 'China', 'leonardo': 'Italy', 'selex': 'Italy', 'alenia': 'Italy', 'schiebel': 'Austria', 'kamov': 'Russia',
       'yakovlev': 'Russia', 'granta': 'Ukraine'}
FIX = {'Carcará': 'Brazil', 'PR-5 Wiewiór plus': 'Poland', 'ASN-206': 'China', 'Rotem L': 'Israel', 'Griffon Aerospace Valiant': 'United States',
       'XRQ-73 SHEPARD': 'United States', 'Sheshnaag-150': 'India', 'L-Spike 1x': 'Israel', 'THOR': 'Germany', 'Sarad': 'Iran', 'VRT-300': 'Russia'}
rows = list(cur)
seen = set()
for r in parsed:
    name = r['name']
    if re.search(r'[^\x00-\u024F\s]', name) or name.strip().lower() in ('uav', 'drone', 'ucav', 'unmanned aerial vehicle') or len(name) < 3:
        name = page(r)
    if name == 'Orion' and 'Aurora' in r['source']:
        name = 'Aurora Orion'  # different from the Russian Orion (Inokhodets)
    kn, ks = k(name), k(page(r))
    if 'PD-2' in name:
        continue  # already in the curated rows
    if kn in ck or ks in ck or kn in seen or ks in seen:
        continue
    seen.add(kn); seen.add(ks)
    c = r['country']
    if c in ("People's Republic of China", 'PRC'): c = 'China'
    if not c:
        c = tm.get(page(r).lower(), '') or FIX.get(name, '')
    if not c:
        m = (r['manufacturer'] + ' ' + name).lower()
        for kk, v in MFR.items():
            if re.search(r'\b' + re.escape(kk), m):
                c = v; break
    typ = r['type'].lstrip('* ').strip()
    note = 'Type: ' + typ + '.'
    if r['status']: note += ' Status: ' + r['status'] + '.'
    note += ' Values read automatically from the Wikipedia infobox / specifications template (units converted to metric).'
    if name == 'Pegaz': note += ' Endurance 6-10 h (lower bound stored).'
    if 'A160' in name: note += ' Ceiling 6,100-9,150 m (lower bound stored).'
    row = {'name': name, 'manufacturer': r['manufacturer'], 'country': c, 'use': r['use'], 'type': typ, 'year': r['year'],
           'mtow_kg': r['mtow_kg'], 'payload_kg': r['payload_kg'], 'max_speed_kmh': r['max_speed_kmh'], 'range_km': r['range_km'],
           'endurance_h': r['endurance_h'], 'ceiling_m': r['ceiling_m'], 'propulsion': r['propulsion'], 'satcom': '', 'armed': r['armed'],
           'notes': note, 'source': r['source'], 'other_sources': ''}
    if name == 'Model 324 Scarab': row['ceiling_m'] = None
    if row['ceiling_m'] is not None and row['ceiling_m'] < 100: row['ceiling_m'] = None
    for f in ['mtow_kg', 'payload_kg', 'max_speed_kmh', 'range_km', 'endurance_h', 'ceiling_m']:
        v = row[f]
        row[f] = '' if v is None else (str(int(round(v))) if v >= 10 else str(round(v, 2)))
    rows.append(row)
for i, r in enumerate(rows):
    r['id'] = 'D%03d' % (i + 1)
w = csv.DictWriter(open('data/drones.csv', 'w', newline=''), fieldnames=hdr)
w.writeheader(); w.writerows(rows)
print(len(rows), 'rows')
