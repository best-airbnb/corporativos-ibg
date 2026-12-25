"""Lee los calendarios iCal de Airbnb de cada apartamento y genera availability.json.

Los enlaces NO van en el código: se guardan como secretos del repositorio en GitHub
(ICAL_APTO_1 ... ICAL_APTO_9). El archivo resultante solo contiene las fechas ocupadas.
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timezone, date, timedelta

def leer(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Boreal calendar sync)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def fecha(v):
    v = v.strip()[:8]
    return date(int(v[:4]), int(v[4:6]), int(v[6:8]))

def ocupados(ics):
    ics = re.sub(r"\r?\n[ \t]", "", ics)  # une líneas plegadas del formato iCal
    rangos = []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", ics, re.S):
        ini = re.search(r"^DTSTART[^:\n]*:(\d{8})", ev, re.M)
        fin = re.search(r"^DTEND[^:\n]*:(\d{8})", ev, re.M)
        if not ini:
            continue
        a = fecha(ini.group(1))
        b = fecha(fin.group(1)) if fin else a + timedelta(days=1)  # DTEND = día de salida (libre)
        if b > a:
            rangos.append([a, b])
    rangos.sort()
    unidos = []
    for a, b in rangos:  # une reservas pegadas o superpuestas
        if unidos and a <= unidos[-1][1]:
            unidos[-1][1] = max(unidos[-1][1], b)
        else:
            unidos.append([a, b])
    hoy = date.today() - timedelta(days=1)
    return [[a.isoformat(), b.isoformat()] for a, b in unidos if b > hoy]

def main():
    salida = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "apts": {}}
    errores = 0
    for i in range(1, 10):
        url = os.environ.get(f"ICAL_APTO_{i}", "").strip()
        if not url:
            continue
        try:
            salida["apts"][str(i)] = ocupados(leer(url))
            print(f"Apto {i}: {len(salida['apts'][str(i)])} bloques ocupados")
        except Exception as e:  # si un calendario falla, ese apartamento queda sin datos
            errores += 1
            print(f"Apto {i}: no se pudo leer el calendario ({e.__class__.__name__})", file=sys.stderr)
    with open("availability.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    print(f"availability.json listo · {len(salida['apts'])} apartamentos · {errores} errores")

if __name__ == "__main__":
    main()
