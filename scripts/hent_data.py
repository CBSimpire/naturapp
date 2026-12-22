"""Henter vær, soltider, fuglefunn og nyheter og lagrer dem i data/idag.json.

Kjøres av GitHub Actions hver time. Hver del feiler for seg selv,
så en treg tjeneste stopper ikke resten.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = ZoneInfo("Europe/Oslo")

with open(os.path.join(ROT, "config.json"), encoding="utf-8") as f:
    CFG = json.load(f)
with open(os.path.join(ROT, "data", "fugler.json"), encoding="utf-8") as f:
    FUGLER = json.load(f)

UA = f"naturapp/1.0 {CFG.get('kontakt_for_met', '')}"


def hent(url, json_svar=True):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return json.loads(data) if json_svar else data


def offset_for(d):
    off = datetime(d.year, d.month, d.day, 12, tzinfo=TZ).utcoffset()
    timer = int(off.total_seconds() // 3600)
    return f"{'+' if timer >= 0 else '-'}{abs(timer):02d}:00"


# ---------- Dagens fugl ----------
def dagens_fugl(idag):
    aktuelle = [f for f in FUGLER if idag.month in f["mnd"]] or FUGLER
    fugl = dict(aktuelle[idag.toordinal() % len(aktuelle)])
    try:
        s = hent("https://no.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(fugl["wiki"]))
        bilde = (s.get("thumbnail") or {}).get("source")
        if bilde:
            fugl["bilde"] = bilde
            fugl["bilde_kilde"] = "https://no.wikipedia.org/wiki/" + urllib.parse.quote(fugl["wiki"])
    except Exception as e:
        print("Bilde feilet:", e, file=sys.stderr)
    nokkel = os.environ.get("XENO_CANTO_KEY")
    if nokkel:
        try:
            q = urllib.parse.quote(f'sp:"{fugl["latin"]}" q:A')
            r = hent(f"https://xeno-canto.org/api/3/recordings?query={q}&key={nokkel}")
            opptak = r.get("recordings") or []
            sang = [o for o in opptak if "song" in (o.get("type") or "")] or opptak
            if sang:
                o = sang[0]
                fugl["lyd"] = o["file"]
                fugl["lyd_kilde"] = f'{o.get("rec", "")}, xeno-canto.org/{o.get("id", "")}'
        except Exception as e:
            print("Lyd feilet:", e, file=sys.stderr)
    return fugl


# ---------- Sol ----------
def soltider(d):
    url = (f"https://api.met.no/weatherapi/sunrise/3.0/sun?lat={CFG['lat']}&lon={CFG['lon']}"
           f"&date={d.isoformat()}&offset={urllib.parse.quote(offset_for(d))}")
    p = hent(url)["properties"]
    opp = datetime.fromisoformat(p["sunrise"]["time"])
    ned = datetime.fromisoformat(p["sunset"]["time"])
    return opp, ned


def sol(idag):
    opp, ned = soltider(idag)
    opp_i_gar, ned_i_gar = soltider(idag - timedelta(days=1))
    lengde = (ned - opp).total_seconds() / 60
    endring = lengde - (ned_i_gar - opp_i_gar).total_seconds() / 60
    return {
        "opp": opp.strftime("%H:%M"),
        "ned": ned.strftime("%H:%M"),
        "dagslys_min": round(lengde),
        "endring_min": round(endring, 1),
    }


# ---------- Vær ----------
VAER = {
    "clearsky": "Klarvær", "fair": "Lettskyet", "partlycloudy": "Delvis skyet",
    "cloudy": "Skyet", "fog": "Tåke", "lightrain": "Lett regn", "rain": "Regn",
    "heavyrain": "Kraftig regn", "lightsnow": "Lett snø", "snow": "Snø",
    "heavysnow": "Kraftig snø", "lightsleet": "Lett sludd", "sleet": "Sludd",
    "heavysleet": "Kraftig sludd", "lightrainshowers": "Lette regnbyger",
    "rainshowers": "Regnbyger", "heavyrainshowers": "Kraftige regnbyger",
    "lightsnowshowers": "Lette snøbyger", "snowshowers": "Snøbyger",
    "heavysnowshowers": "Kraftige snøbyger", "lightsleetshowers": "Lette sluddbyger",
    "sleetshowers": "Sluddbyger", "heavysleetshowers": "Kraftige sluddbyger",
}


def vaertekst(kode):
    if not kode:
        return ""
    grunn = kode.split("_")[0]
    if "thunder" in grunn:
        return "Torden"
    return VAER.get(grunn, grunn)


def vaer(idag):
    url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={CFG['lat']}&lon={CFG['lon']}"
    serie = hent(url)["properties"]["timeseries"]
    na = serie[0]["data"]
    kode_na = ((na.get("next_1_hours") or na.get("next_6_hours") or {}).get("summary") or {}).get("symbol_code")
    i_morgen = idag + timedelta(days=1)
    temps, kode_morgen = [], None
    for t in serie:
        tid = datetime.fromisoformat(t["time"].replace("Z", "+00:00")).astimezone(TZ)
        if tid.date() == i_morgen:
            temps.append(t["data"]["instant"]["details"]["air_temperature"])
            if tid.hour == 12 or (kode_morgen is None and tid.hour > 12):
                s = (t["data"].get("next_6_hours") or t["data"].get("next_1_hours") or {}).get("summary") or {}
                kode_morgen = s.get("symbol_code") or kode_morgen
    return {
        "temp": round(na["instant"]["details"]["air_temperature"]),
        "tekst": vaertekst(kode_na),
        "symbol": kode_na,
        "i_morgen_min": round(min(temps)) if temps else None,
        "i_morgen_maks": round(max(temps)) if temps else None,
        "i_morgen_tekst": vaertekst(kode_morgen),
    }


# ---------- Fuglefunn (Artsobservasjoner via GBIF) ----------
def fuglefunn(idag):
    fra = idag - timedelta(days=30)
    params = {
        "taxonKey": 212,  # fugler
        "geoDistance": f"{CFG['lat']},{CFG['lon']},{CFG.get('radius_km', 30)}km",
        "eventDate": f"{fra.isoformat()},{idag.isoformat()}",
        "limit": 300,
    }
    r = hent("https://api.gbif.org/v1/occurrence/search?" + urllib.parse.urlencode(params))
    norske = {f["latin"]: f["navn"] for f in FUGLER}
    beste = {}
    for o in r.get("results", []):
        art = o.get("species")
        dato = (o.get("eventDate") or "")[:10]
        if not art or not dato:
            continue
        if art not in beste or dato > beste[art]["dato"]:
            navn = norske.get(art) or o.get("vernacularName") or art
            beste[art] = {"navn": navn[:1].upper() + navn[1:], "sted": o.get("locality") or o.get("municipality") or "", "dato": dato}
    return sorted(beste.values(), key=lambda x: x["dato"], reverse=True)[:6]


# ---------- Nyheter ----------
def nyheter():
    rot = ET.fromstring(hent(CFG["nyheter_rss"], json_svar=False))
    ut = []
    for item in rot.iter("item"):
        tittel = (item.findtext("title") or "").strip()
        lenke = (item.findtext("link") or "").strip()
        if tittel and lenke.startswith("https://"):
            ut.append({"tittel": tittel, "lenke": lenke})
        if len(ut) == 3:
            break
    return ut


def main():
    idag = datetime.now(TZ).date()
    ut = {"oppdatert": datetime.now(TZ).isoformat(timespec="minutes"), "dato": idag.isoformat()}
    for navn, fn in [("fugl", lambda: dagens_fugl(idag)), ("sol", lambda: sol(idag)),
                     ("vaer", lambda: vaer(idag)), ("funn", lambda: fuglefunn(idag)),
                     ("nyheter", nyheter)]:
        try:
            ut[navn] = fn()
        except Exception as e:
            print(f"{navn} feilet: {e}", file=sys.stderr)
    with open(os.path.join(ROT, "data", "idag.json"), "w", encoding="utf-8") as f:
        json.dump(ut, f, ensure_ascii=False, indent=1)
    print("Lagret data/idag.json med:", ", ".join(k for k in ut if k not in ("oppdatert", "dato")))


if __name__ == "__main__":
    main()
