import os
import requests

os.makedirs("data", exist_ok=True)

# 1. Ligas con estadísticas completas (goles, córners, tarjetas amarillas) desde football-data.co.uk
LIGAS_EUROPEAS = {
    "E0": "Premier League (Inglaterra)",
    "E1": "Championship (Inglaterra)",
    "E2": "League One (Inglaterra)",
    "SP1": "LaLiga (España)",
    "SP2": "LaLiga 2 (España)",
    "I1": "Serie A (Italia)",
    "I2": "Serie B (Italia)",
    "D1": "Bundesliga (Alemania)",
    "D2": "2. Bundesliga (Alemania)",
    "F1": "Ligue 1 (Francia)",
    "F2": "Ligue 2 (Francia)",
    "N1": "Eredivisie (Países Bajos)",
    "T1": "Superliga (Turquía)",
    "P1": "Primeira Liga (Portugal)",
    "B1": "Jupiler Pro League (Bélgica)",
    "G1": "Super League (Grecia)",
    "SC0": "Premiership (Escocia)",
}

# 2. Ligas extra desde football-data.co.uk/new (incluye Argentina, Brasil, Austria, Dinamarca, Suiza, etc.)
LIGAS_EXTRA = {
    "ARG": "Liga Profesional (Argentina)",
    "BRA": "Brasileirão Série A (Brasil)",
    "AUT": "Bundesliga (Austria)",
    "DNK": "Superliga (Dinamarca)",
    "SWZ": "Super League (Suiza)",
    "POL": "Ekstraklasa (Polonia)",
    "ROU": "Liga 1 (Rumanía)",
    "SWE": "Allsvenskan (Suecia)",
    "NOR": "Eliteserien (Noruega)",
    "USA": "MLS (Estados Unidos)",
    "MEX": "Liga MX (México)",
}

# 3. Fuentes abiertas de GitHub para Primera División de Chile y Champions League
FUENTES_GITHUB = {
    "CHL": (
        "Primera División (Chile)",
        "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/CHI_1_primera-division/results_2627.csv",
    ),
    "UCL": (
        "UEFA Champions League",
        "https://raw.githubusercontent.com/oladeeayo/open-matchday/master/data/UEFA_1_champions-league/results_2627.csv",
    ),
}

TEMPORADAS = ["2627", "2526"]

print("Descargando datos actualizados...\n")

for codigo, nombre in LIGAS_EUROPEAS.items():
    descargado = False
    for temp in TEMPORADAS:
        url = f"https://www.football-data.co.uk/mmz4281/{temp}/{codigo}.csv"
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200 and len(r.content) > 1000:
                with open(os.path.join("data", f"{codigo}.csv"), "wb") as f:
                    f.write(r.content)
                print(f"[OK] {nombre} ({codigo}) -> Temp {temp}")
                descargado = True
                break
        except Exception:
            pass
    if not descargado:
        print(f"[AVISO] No disponible aún: {nombre} ({codigo})")

for codigo, nombre in LIGAS_EXTRA.items():
    url = f"https://www.football-data.co.uk/new/{codigo}.csv"
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200 and len(r.content) > 1000:
            with open(os.path.join("data", f"{codigo}.csv"), "wb") as f:
                f.write(r.content)
            print(f"[OK] {nombre} ({codigo})")
        else:
            print(f"[AVISO] Sin datos en {nombre} ({codigo})")
    except Exception:
        print(f"[AVISO] Error de red en {nombre} ({codigo})")

for codigo, (nombre, url) in FUENTES_GITHUB.items():
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200 and len(r.content) > 500:
            with open(os.path.join("data", f"{codigo}.csv"), "wb") as f:
                f.write(r.content)
            print(f"[OK] {nombre} ({codigo})")
        else:
            print(f"[AVISO] Sin datos actuales en {nombre} ({codigo})")
    except Exception:
        print(f"[AVISO] Error de red en {nombre} ({codigo})")

print("\nActualización completada.")

import urllib.request, os
os.makedirs("data", exist_ok=True)
urllib.request.urlretrieve("https://www.football-data.co.uk/new/CHL.csv", "data/CHL.csv")
