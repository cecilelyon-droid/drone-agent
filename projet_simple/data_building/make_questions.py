# make_questions.py - fabrique questions.json, les reponses sont calculees depuis drones.csv
# (on saute les cases vides comme dans tools.py). Lancer: python make_questions.py
import csv
import json
import os
import re

ICI = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(ICI, "..", "data", "drones.csv")

f = open(CSV, encoding="utf-8")
drones = list(csv.DictReader(f))
f.close()


def nombre(d, champ):
    # None si la case est vide
    t = d[champ].strip()
    if t == "":
        return None
    return float(t)


def get(nom):
    # le drone dont le nom est exactement nom (il doit y en avoir un seul)
    trouves = [d for d in drones if d["name"] == nom]
    assert len(trouves) == 1, nom
    return trouves[0]


def valeurs(champ, filtre=None):
    res = []
    for d in drones:
        v = nombre(d, champ)
        if v is None:
            continue
        if filtre is not None and not filtre(d):
            continue
        res.append(v)
    return res


def moyenne(l):
    return sum(l) / len(l)


def top(champ, n, ordre_desc=True):
    # top n (nom, valeur) et on verifie qu'il n'y a pas d'egalite a la limite
    l = []
    for d in drones:
        v = nombre(d, champ)
        if v is not None:
            l.append([v, d["name"]])
    l.sort(reverse=ordre_desc)
    assert l[n - 1][0] != l[n][0], "egalite pour le top " + champ
    return l[:n]


def noms(filtre):
    return [d["name"] for d in drones if filtre(d)]


def note_unique(texte):
    # le drone dont les notes contiennent texte (un seul)
    trouves = [d for d in drones if texte.lower() in d["notes"].lower()]
    assert len(trouves) == 1, texte
    return trouves[0]


questions = []


def ajouter(cat, question, typ, reponse, tol):
    questions.append({"id": "", "question": question, "type": typ, "answer": reponse,
                      "tolerance": tol, "categorie": cat})


def arrondi(x):
    return round(x, 3)


# ---------- lookup ----------
ajouter("lookup", "What is the maximum speed of the MQ-9A Reaper, in km/h?", "numeric",
        nombre(get("MQ-9A Reaper"), "max_speed_kmh"), 0.02)
ajouter("lookup", "How many hours can the Aksungur stay in the air?", "numeric",
        nombre(get("Aksungur"), "endurance_h"), 0.02)
ajouter("lookup", "What is the service ceiling of the RQ-4 Global Hawk in metres?", "numeric",
        nombre(get("RQ-4 Global Hawk"), "ceiling_m"), 0.02)
ajouter("lookup", "What is the maximum take-off weight of the Eurodrone, in kg?", "numeric",
        nombre(get("Eurodrone"), "mtow_kg"), 0.02)
ajouter("lookup", "How far can the Switchblade 600 go, in km?", "numeric",
        nombre(get("Switchblade 600"), "range_km"), 0.02)
ajouter("lookup", "Which country does the Hermes 900 come from?", "name",
        get("Hermes 900")["country"], 0)
ajouter("lookup", "What payload can the Bayraktar Akinci carry, in kg?", "numeric",
        nombre(get("Bayraktar Akinci"), "payload_kg"), 0.02)
ajouter("lookup", "What type of propulsion does the DJI Mini 4 Pro use?", "name",
        get("Mini 4 Pro")["propulsion"], 0)

# ---------- filter_count ----------
n = len(noms(lambda d: d["country"] == "Turkey" and d["armed"] == "True"))
ajouter("filter_count", "How many armed drones from Turkey are in the database?", "numeric", n, 0.02)

l = noms(lambda d: d["use"] == "civilian" and nombre(d, "mtow_kg") is not None and nombre(d, "mtow_kg") < 2)
ajouter("filter_count", "Which civilian drones weigh under 2 kg at take-off?", "list", l, 0)

n = len(valeurs("endurance_h", lambda d: nombre(d, "endurance_h") > 35))
ajouter("filter_count", "How many drones can fly for more than 35 hours?", "numeric", n, 0.02)

n = len(noms(lambda d: d["satcom"] == "True"))
ajouter("filter_count", "How many drones in the database have satellite communication (SATCOM)?", "numeric", n, 0.02)

n = len(noms(lambda d: d["propulsion"] == "electric"))
ajouter("filter_count", "How many drones are electric-powered?", "numeric", n, 0.02)

l = noms(lambda d: d["country"] == "Turkey" and d["propulsion"] == "jet")
assert 1 <= len(l) <= 6, l
ajouter("filter_count", "Which Turkish drones are jet-powered?", "list", l, 0)

n = len(noms(lambda d: d["country"] == "China" and d["use"] == "military"))
ajouter("filter_count", "How many Chinese military drones are listed?", "numeric", n, 0.02)

n = len(valeurs("mtow_kg", lambda d: nombre(d, "mtow_kg") > 5000))
ajouter("filter_count", "How many drones have a take-off weight above 5,000 kg?", "numeric", n, 0.02)

# ---------- aggregate ----------
m = moyenne(valeurs("endurance_h", lambda d: d["type"] == "MALE combat drone"))
ajouter("aggregate", "What is the mean endurance, in hours, of the MALE combat drones?", "numeric", arrondi(m), 0.05)

m = moyenne(valeurs("max_speed_kmh", lambda d: d["propulsion"] == "jet"))
ajouter("aggregate", "On average, how fast are the jet-powered drones (km/h)?", "numeric", arrondi(m), 0.05)

m = moyenne(valeurs("ceiling_m", lambda d: d["country"] == "China"))
ajouter("aggregate", "What is the average ceiling of the Chinese drones, in metres?", "numeric", arrondi(m), 0.05)

# plus grande portee parmi les drones israeliens
meilleur = None
for d in drones:
    if d["country"] == "Israel" and nombre(d, "range_km") is not None:
        if meilleur is None or nombre(d, "range_km") > nombre(meilleur, "range_km"):
            meilleur = d
ajouter("aggregate", "Which Israeli drone has the longest range?", "name", meilleur["name"].split(" (")[0], 0)

ajouter("aggregate", "Which three drones fly the highest?", "list", [x[1] for x in top("ceiling_m", 3)], 0)

l = top("mtow_kg", 1)
ajouter("aggregate", "Which drone is the heaviest of the whole database?", "name", l[0][1].split()[-1], 0)

ajouter("aggregate", "Give me the top 3 drones by endurance.", "list", [x[1] for x in top("endurance_h", 3)], 0)

m = moyenne(valeurs("payload_kg", lambda d: d["country"] == "Turkey"))
ajouter("aggregate", "What is the mean payload of the Turkish drones, in kg?", "numeric", arrondi(m), 0.05)

# ---------- multi_hop ----------
a = nombre(get("Bayraktar Akinci"), "range_km")
b = nombre(get("Bayraktar TB2"), "range_km")
ajouter("multi_hop", "By how many kilometres does the Akinci out-range the TB2?", "numeric", a - b, 0.02)

d = get("Bayraktar Akinci")
ajouter("multi_hop", "What fraction of its take-off weight can the Akinci carry as payload?", "numeric",
        arrondi(nombre(d, "payload_kg") / nombre(d, "mtow_kg")), 0.02)

ajouter("multi_hop", "How many hours longer than the TB2 can the Aksungur stay airborne?", "numeric",
        nombre(get("Aksungur"), "endurance_h") - nombre(get("Bayraktar TB2"), "endurance_h"), 0.02)

ajouter("multi_hop", "How many times faster is the MQ-9A Reaper than the Switchblade 600?", "numeric",
        arrondi(nombre(get("MQ-9A Reaper"), "max_speed_kmh") / nombre(get("Switchblade 600"), "max_speed_kmh")), 0.02)

ajouter("multi_hop", "How much heavier (in kg) is the RQ-4 Global Hawk than the MQ-9A Reaper?", "numeric",
        nombre(get("RQ-4 Global Hawk"), "mtow_kg") - nombre(get("MQ-9A Reaper"), "mtow_kg"), 0.02)

ajouter("multi_hop", "How many times higher can the Global Hawk fly compared with the TB2?", "numeric",
        arrondi(nombre(get("RQ-4 Global Hawk"), "ceiling_m") / nombre(get("Bayraktar TB2"), "ceiling_m")), 0.02)

ajouter("multi_hop", "How many kilometres of extra range does the MQ-9A Reaper have compared with the Wing Loong II?", "numeric",
        nombre(get("MQ-9A Reaper"), "range_km") - nombre(get("Wing Loong II"), "range_km"), 0.02)

# ratio charge utile / masse, le plus grand parmi 3 drones
meilleur = None
for nom in ["Bayraktar TB2", "Anka-S", "Aksungur"]:
    d = get(nom)
    r = nombre(d, "payload_kg") / nombre(d, "mtow_kg")
    print(nom, r)
    if meilleur is None or r > meilleur[0]:
        meilleur = [r, nom]
ajouter("multi_hop", "Between the TB2, the Anka-S and the Aksungur, which one has the best payload-to-weight ratio?",
        "name", meilleur[1], 0)

# ---------- text_rag (reponse dans la colonne notes) ----------
ajouter("text_rag", "Which drone is produced in Russia under the name Geran-2?", "name",
        note_unique("Geran-2")["name"], 0)
ajouter("text_rag", "Which drone uses AI for target identification?", "name",
        note_unique("machine-learning target identification")["name"], 0)
ajouter("text_rag", "Which Turkish combat drone is designed to operate from a ship?", "name",
        note_unique("operate from a ship")["name"], 0)
assert note_unique("operate from a ship")["country"] == "Turkey"
ajouter("text_rag", "Which loitering munition has a 16 kg warhead and was developed from the Harpy?", "name",
        note_unique("16 kg warhead")["name"], 0)

t = note_unique("Hellfire missiles")["notes"]
ajouter("text_rag", "Up to how many Hellfire missiles can the Reaper carry?", "numeric",
        float(re.search(r"Up to (\d+) Hellfire", t).group(1)), 0.02)

t = get("Lancet")["notes"]
ajouter("text_rag", "Roughly how much does a Lancet cost for export, in US dollars?", "numeric",
        float(re.search(r"cost about \$([\d,]+)", t).group(1).replace(",", "")), 0.02)

# les 2 questions "pas de valeur fiable dans la base, la reponse est dans les notes"
d = note_unique("unverified")
assert d["range_km"] == ""
ajouter("text_rag", "Which Ukrainian strike drone has no verified range in the database, although 600 to 1,000 km is reported?",
        "name", d["name"].split(" (")[0], 0)
d = note_unique("prototype in Oct 2020")
ajouter("text_rag", "Which Indian drone has an 8 h endurance figure that comes from a prototype flight and not from a spec?",
        "name", d["name"].split()[0], 0)

# les ids q01, q02, ...
i = 1
for q in questions:
    q["id"] = "q%02d" % i
    i += 1

sortie = os.path.join(ICI, "questions.json")
f = open(sortie, "w", encoding="utf-8")
json.dump(questions, f, ensure_ascii=False, indent=1)
f.close()
print(len(questions), "questions ecrites dans", sortie)
for q in questions:
    print(q["id"], q["categorie"], q["type"], q["answer"], "|", q["question"])
