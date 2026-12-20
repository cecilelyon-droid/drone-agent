# Parse Wikipedia wikitext of drone articles into rows of the drone database.
import json, re, csv, sys

def clean(v):
    v = re.sub(r'<!--.*?-->', '', v, flags=re.S)
    v = re.sub(r'<ref[^>]*/>', '', v)
    v = re.sub(r'<ref[^>]*>.*?</ref>', '', v, flags=re.S)
    v = re.sub(r'\{\{\s*(?:ubl|unbulleted list|plainlist|flatlist|hlist|nowrap)\s*\|', '{{X|', v, flags=re.I)
    v = re.sub(r'\{\{X\|([^{}]*)\}\}', lambda m: m.group(1).replace('|', ', '), v)
    v = re.sub(r'\{\{(?:cvt|convert)\|([^|}]+)\|([^|}]+)[^}]*\}\}', r'\1 \2', v, flags=re.I)
    v = re.sub(r'\{\{(?:start date|Start date|start date and age|Start date and age)\|(\d{4})[^}]*\}\}', r'\1', v)
    for _ in range(3):
        v = re.sub(r'\{\{[^{}]*\}\}', '', v)
    v = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', v)
    v = re.sub(r'<[^>]+>', ' ', v)
    v = v.replace("'''", '').replace("''", '').replace('&nbsp;', ' ')
    return re.sub(r'\s+', ' ', v).strip()

def fields(wt):
    # all "| key = value" lines (infobox + aircraft specs), first occurrence wins
    d = {}
    for m in re.finditer(r'^\s*\|\s*([A-Za-z_ 0-9\-()]+?)\s*=(.*?)(?=^\s*\||^\}\}|\Z)', wt, flags=re.M | re.S):
        k = m.group(1).strip().lower().replace('_', ' ')
        val = clean(m.group(2))
        if val and k not in d:
            d[k] = val
    return d

def num(s):
    if not s: return None
    s = s.replace(',', '')
    m = re.search(r'(\d+(?:\.\d+)?)', s)
    return float(m.group(1)) if m else None

def pick(d, keys):
    for k, f in keys:
        x = num(d.get(k))
        if x is not None and x > 0:
            return round(x * f, 3)
    return None

def year(s):
    if not s: return None
    m = re.search(r'(19|20)\d{2}', s)
    return int(m.group(0)) if m else None

DRONE = re.compile(r'UAV|UCAV|UAS|unmanned|drone|target|loitering|RPV|remotely|quadcopter|multicopter|autonomous', re.I)
NOTDRONE = re.compile(r'missile|glide bomb|guided bomb|rocket|spacecraft|space plane|torpedo|cruise', re.I)
CIV = re.compile(r'consumer|commercial|civil|delivery|agricultur|photograph|hobby|camera|toy|cinema|survey|mapping|inspection|selfie|racing|recreational|passenger|research|scientific|atmospheric|solar', re.I)

def prop(d, wt):
    t = (d.get('eng1 type', '') + ' ' + d.get('engine (prop)', '') + ' ' + d.get('engine (jet)', '') + ' ' + d.get('engine', '') + ' ' + d.get('powerplant', '')).lower()
    if not t.strip():
        t = ''
    if 'turboprop' in t or 'turboshaft' in t: return 'turboprop'
    if 'turbofan' in t or 'turbojet' in t or 'jet' in t: return 'jet'
    if 'electric' in t or 'battery' in t or 'brushless' in t: return 'electric'
    if 'hybrid' in t: return 'hybrid'
    if 'piston' in t or 'stroke' in t or 'wankel' in t or 'rotary' in t or 'cylinder' in t or 'boxer' in t: return 'piston'
    return ''

def parse(title, wt):
    d = fields(wt)
    typ = d.get('type', '') or d.get('aircraft type', '') or d.get('role', '')
    body = re.sub(r'\{\{[^{}]*\}\}', '', wt)
    lead = clean(body[body.find("'''"):][:1500]) if "'''" in body else ''
    if NOTDRONE.search(typ) or re.search(r'flying car|trainer|transport|light aircraft|^public$|^private$|scramjet|lifting body|decoy|bomb|company', typ, re.I):
        return None
    if not (DRONE.search(typ + ' ' + title) or re.search(r'unmanned|UAV|UCAV|\bdrone|remotely piloted|loitering munition', lead, re.I)):
        return None
    if not re.search(r'aircraft specs|specifications|infobox', wt, re.I):
        return None
    row = {}
    row['name'] = d.get('name') or title
    row['manufacturer'] = d.get('manufacturer', '')[:80]
    row['country'] = d.get('national origin', '') or d.get('country', '') or d.get('origin', '') or d.get('place of origin', '')
    row['type'] = typ[:80]
    row['year'] = year(d.get('first flight')) or year(d.get('introduction')) or year(d.get('introduced')) or year(d.get('service')) or ''
    row['mtow_kg'] = pick(d, [('max takeoff weight kg', 1), ('max takeoff weight lb', 0.4536), ('gross weight kg', 1), ('gross weight lb', 0.4536), ('weight', 1)])
    if d.get('weight') and 'lb' in d.get('weight') and not d.get('max takeoff weight kg') and not d.get('gross weight kg'):
        row['mtow_kg'] = pick(d, [('max takeoff weight lb', 0.4536), ('gross weight lb', 0.4536)])
    row['payload_kg'] = pick(d, [('payload kg', 1), ('payload', 1)]) if 'kg' in (d.get('payload', '') + 'kg' if d.get('payload kg') else d.get('payload', '')) else None
    row['max_speed_kmh'] = pick(d, [('max speed kmh', 1), ('max speed mph', 1.609), ('max speed kts', 1.852)])
    row['range_km'] = pick(d, [('range km', 1), ('range miles', 1.609), ('range nmi', 1.852), ('ferry range km', 1), ('combat range km', 1)])
    e = d.get('endurance', '')
    en = None
    if e:
        x = num(e)
        if x is not None:
            if re.search(r'min', e, re.I) and not re.search(r'hour|hr|\bh\b', e, re.I):
                en = round(x / 60, 2)
            elif re.search(r'day', e, re.I):
                en = x * 24
            else:
                en = x
    row['endurance_h'] = en
    row['ceiling_m'] = pick(d, [('ceiling m', 1), ('ceiling ft', 0.3048)])
    row['propulsion'] = prop(d, wt)
    arm = d.get('armament', '') or d.get('guns', '') or d.get('bombs', '') or d.get('missiles', '') or d.get('warhead', '')
    row['armed'] = 'True' if arm and not re.search(r'^(none|no|n/a)', arm, re.I) else ''
    users = d.get('primary user', '') + ' ' + d.get('more users', '')
    if CIV.search(typ) and not re.search(r'military|combat|reconnaissance|target|army|attack', typ, re.I):
        use = 'civilian'
    else:
        use = 'military' if (row['armed'] or re.search(r'army|air force|navy|military|marine|defen|forces|guard|police', users + ' ' + typ, re.I) or re.search(r'combat|attack|reconnaissance|target|loitering|surveillance|military', typ, re.I)) else 'dual'
    row['use'] = use
    row['status'] = d.get('status', '')[:40]
    # au moins une donnee chiffree, sinon c'est sans doute une page d'entreprise
    if not any(row[k] for k in ('mtow_kg', 'max_speed_kmh', 'range_km', 'endurance_h', 'ceiling_m')):
        if not (typ and row['year']):
            return None
    # garde-fous: valeurs aberrantes -> vide
    lim = {'mtow_kg': 40000, 'max_speed_kmh': 4000, 'range_km': 30000, 'endurance_h': 2000, 'ceiling_m': 35000}
    for k, mx in lim.items():
        if row[k] is not None and row[k] > mx:
            row[k] = None
    return row

if __name__ == '__main__':
    pages = json.load(open(sys.argv[1]))
    out = []
    for t, wt in pages.items():
        r = parse(t, wt)
        if r:
            r['source'] = 'https://en.wikipedia.org/wiki/' + t.replace(' ', '_')
            out.append(r)
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'drones parsed')
