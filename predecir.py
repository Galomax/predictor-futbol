import sys
import os
import glob
import math
import difflib
import csv
import json
import urllib.request
from datetime import datetime, timedelta

ALIAS_EQUIPOS = {
    "psg": "Paris SG",
    "paris saint germain": "Paris SG",
    "bayer munchen": "Bayern Munich",
    "bayern munchen": "Bayern Munich",
    "sporting cp": "Sp Lisbon",
    "sporting lisboa": "Sp Lisbon",
    "man utd": "Man United",
    "manchester united": "Man United",
    "manchester city": "Man City",
    "atletico madrid": "Ath Madrid",
    "athletic bilbao": "Ath Bilbao",
    "real betis": "Betis",
    "real sociedad": "Sociedad",
    "inter milan": "Inter",
    "ac milan": "Milan",
    "wolves": "Wolverhampton",
    "nottingham forest": "Nott'm Forest",
    "sheffield utd": "Sheffield United",
    "u de chile": "Universidad de Chile",
    "u. de chile": "Universidad de Chile",
    "catolica": "Universidad Catolica",
}

def cargar_api_key():
    if os.environ.get("API_FOOTBALL_KEY"):
        return os.environ["API_FOOTBALL_KEY"].strip()
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("API_FOOTBALL_KEY="):
                    return line.strip().split("=", 1)[1].strip()
    return None

def api_football_get(endpoint, api_key):
    url = f"https://v3.football.api-sports.io/{endpoint}"
    req = urllib.request.Request(url, headers={"x-apisports-key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

def obtener_contexto_api(api_key):
    if not api_key or api_key == "PEGA_AQUI_TU_API_KEY":
        return {}, {}

    os.makedirs("data", exist_ok=True)
    cache_file = os.path.join("data", "cache_api_contexto.json")
    ahora = datetime.now()

    if os.path.exists(cache_file):
        mod_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
        if (ahora - mod_time) < timedelta(hours=3):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data_cache = json.load(f)
                    return data_cache.get("fixtures", {}), data_cache.get("injuries", {})
            except Exception:
                pass

    fechas = [
        ahora.strftime("%Y-%m-%d"),
        (ahora + timedelta(days=1)).strftime("%Y-%m-%d"),
    ]
    fixtures_map = {}
    injuries_map = {}

    for fecha in fechas:
        res_fix = api_football_get(f"fixtures?date={fecha}", api_key)
        if res_fix and res_fix.get("response"):
            for item in res_fix["response"]:
                fix = item.get("fixture", {})
                teams = item.get("teams", {})
                h_name = teams.get("home", {}).get("name", "")
                a_name = teams.get("away", {}).get("name", "")
                clave = f"{h_name.lower()}|{a_name.lower()}"
                fixtures_map[clave] = {
                    "fixture_id": fix.get("id"),
                    "home": h_name,
                    "away": a_name,
                    "referee": fix.get("referee") or "Por confirmar",
                    "date": fecha,
                }

        res_inj = api_football_get(f"injuries?date={fecha}", api_key)
        if res_inj and res_inj.get("response"):
            for item in res_inj["response"]:
                fid = str(item.get("fixture", {}).get("id", ""))
                team_name = item.get("team", {}).get("name", "")
                player_name = item.get("player", {}).get("name", "")
                if fid and player_name:
                    injuries_map.setdefault(fid, {}).setdefault(team_name, []).append(player_name)

    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"fixtures": fixtures_map, "injuries": injuries_map}, f, ensure_ascii=False)
    except Exception:
        pass

    return fixtures_map, injuries_map

def buscar_contexto_partido(local, visita, fixtures_map, injuries_map):
    if not fixtures_map:
        return "Revisa tu API_FOOTBALL_KEY"

    l_low = local.lower()
    v_low = visita.lower()
    mejor_match = None

    for clave, info in fixtures_map.items():
        h_api, a_api = clave.split("|", 1)
        sim_h = difflib.SequenceMatcher(None, l_low, h_api).ratio()
        sim_a = difflib.SequenceMatcher(None, v_low, a_api).ratio()
        if (l_low in h_api or h_api in l_low or sim_h >= 0.65) and (v_low in a_api or a_api in v_low or sim_a >= 0.65):
            mejor_match = info
            break

    if not mejor_match:
        return "Sin partido programado hoy/mañana en API"

    fid = str(mejor_match["fixture_id"])
    arbitro = mejor_match["referee"]
    lista_bajas = injuries_map.get(fid, {})

    if lista_bajas:
        partes_bajas = []
        for eq, jugadores in lista_bajas.items():
            unicos = list(dict.fromkeys(jugadores))
            partes_bajas.append(f"<strong>Bajas {eq}:</strong> {', '.join(unicos)}")
        bloque_bajas = "<br>".join(partes_bajas)
    else:
        bloque_bajas = "<strong>Bajas:</strong> Sin bajas reportadas aún"

    return f"<strong>Árbitro:</strong> {arbitro}<br>{bloque_bajas}"

def parse_float(val):
    if val is None:
        return None
    s = str(val).strip()
    try:
        return float(s)
    except ValueError:
        return None

def parse_int(val):
    if val is None:
        return None
    s = str(val).strip()
    try:
        return int(float(s))
    except ValueError:
        return None

def cargar_datos():
    archivos = glob.glob("data/*.csv")
    if not archivos:
        print("No hay datos en data/. Ejecuta primero: python3 actualizar.py")
        sys.exit(1)
    partidos = []
    for f in archivos:
        liga = os.path.basename(f).replace(".csv", "")
        try:
            with open(f, mode="r", encoding="utf-8-sig", errors="ignore") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    ht = (row.get("HomeTeam") or row.get("Home") or row.get("home_team") or "").strip()
                    at = (row.get("AwayTeam") or row.get("Away") or row.get("away_team") or "").strip()
                    hg = parse_int(row.get("FTHG") if row.get("FTHG") is not None else (row.get("HG") if row.get("HG") is not None else row.get("home_goals")))
                    ag = parse_int(row.get("FTAG") if row.get("FTAG") is not None else (row.get("AG") if row.get("AG") is not None else row.get("away_goals")))
                    if ht and at and hg is not None and ag is not None:
                        partidos.append({
                            "Liga": liga,
                            "HomeTeam": ht,
                            "AwayTeam": at,
                            "FTHG": hg,
                            "FTAG": ag,
                            "HC": parse_float(row.get("HC") or row.get("home_corners")),
                            "AC": parse_float(row.get("AC") or row.get("away_corners")),
                            "HY": parse_float(row.get("HY") or row.get("home_yellow")),
                            "AY": parse_float(row.get("AY") or row.get("away_yellow")),
                        })
        except Exception:
            continue
    return partidos

def buscar_equipo(nombre_buscado, lista_equipos):
    nombre_limpio = nombre_buscado.strip()
    clave_alias = nombre_limpio.lower()

    if clave_alias in ALIAS_EQUIPOS:
        objetivo = ALIAS_EQUIPOS[clave_alias]
        for eq in lista_equipos:
            if eq.lower() == objetivo.lower():
                return eq

    for eq in lista_equipos:
        if eq.lower() == clave_alias:
            return eq

    coincidencias = difflib.get_close_matches(nombre_limpio, lista_equipos, n=1, cutoff=0.72)
    if coincidencias:
        return coincidencias[0]

    if len(clave_alias) >= 6:
        for eq in lista_equipos:
            if clave_alias in eq.lower() or eq.lower() in clave_alias:
                return eq

    return None

def promedio(valores, defecto):
    validos = [v for v in valores if v is not None]
    return sum(validos) / len(validos) if validos else defecto

def racha_reciente(datos, equipo, n=5):
    ultimos = [p for p in datos if p["HomeTeam"] == equipo or p["AwayTeam"] == equipo][-n:]
    if not ultimos:
        return "Sin historial"
    secuencia = []
    for p in ultimos:
        if p["HomeTeam"] == equipo:
            if p["FTHG"] > p["FTAG"]:
                secuencia.append("G")
            elif p["FTHG"] == p["FTAG"]:
                secuencia.append("E")
            else:
                secuencia.append("P")
        else:
            if p["FTAG"] > p["FTHG"]:
                secuencia.append("G")
            elif p["FTAG"] == p["FTHG"]:
                secuencia.append("E")
            else:
                secuencia.append("P")
    return "-".join(secuencia)

def metricas_equipo(datos, equipo, es_local=True, n=8):
    if es_local:
        sub = [p for p in datos if p["HomeTeam"] == equipo][-n:]
        gf = promedio([p["FTHG"] for p in sub], 1.35)
        gc = promedio([p["FTAG"] for p in sub], 1.15)
        cf = promedio([p["HC"] for p in sub], 5.1)
        cc = promedio([p["AC"] for p in sub], 4.5)
        am = promedio([p["HY"] for p in sub], 1.9)
    else:
        sub = [p for p in datos if p["AwayTeam"] == equipo][-n:]
        gf = promedio([p["FTAG"] for p in sub], 1.10)
        gc = promedio([p["FTHG"] for p in sub], 1.40)
        cf = promedio([p["AC"] for p in sub], 4.4)
        cc = promedio([p["HC"] for p in sub], 5.2)
        am = promedio([p["AY"] for p in sub], 2.2)
    return gf, gc, cf, cc, am

def poisson_prob(k, lam):
    return (math.exp(-lam) * (lam ** k)) / math.factorial(k)

def predecir_partido(datos, eq_local_raw, eq_visita_raw, fixtures_map, injuries_map):
    equipos_unicos = sorted(set([p["HomeTeam"] for p in datos] + [p["AwayTeam"] for p in datos]))
    local = buscar_equipo(eq_local_raw, equipos_unicos)
    visita = buscar_equipo(eq_visita_raw, equipos_unicos)

    nombre_mostrar = f"{local or eq_local_raw} vs {visita or eq_visita_raw}"
    contexto_html = buscar_contexto_partido(local or eq_local_raw, visita or eq_visita_raw, fixtures_map, injuries_map)

    if not local or not visita:
        faltante = []
        if not local:
            faltante.append(eq_local_raw)
        if not visita:
            faltante.append(eq_visita_raw)
        return {
            "partido": nombre_mostrar,
            "perfil": f"Sin datos de: {', '.join(faltante)}",
            "confianza": "-",
            "sug_1x2": "No disponible",
            "goles": "-",
            "goles_sub": "",
            "btts": "-",
            "corners": "-",
            "corners_sub": "",
            "tarjetas": "-",
            "tarjetas_sub": "",
            "racha": "-",
            "contexto": contexto_html,
            "prob_max": 0.0,
            "pick_combinada": None,
        }

    gf_l, gc_l, cf_l, cc_l, am_l = metricas_equipo(datos, local, es_local=True)
    gf_v, gc_v, cf_v, cc_v, am_v = metricas_equipo(datos, visita, es_local=False)

    lam_l = max(0.35, (gf_l * 0.55 + gc_v * 0.45) * 1.06)
    lam_v = max(0.30, (gf_v * 0.55 + gc_l * 0.45) * 0.94)
    exp_goles = lam_l + lam_v

    p_home, p_draw, p_away = 0.0, 0.0, 0.0
    p_over15, p_over25, p_btts = 0.0, 0.0, 0.0
    for i in range(9):
        for j in range(9):
            p = poisson_prob(i, lam_l) * poisson_prob(j, lam_v)
            if i > j:
                p_home += p
            elif i == j:
                p_draw += p
            else:
                p_away += p
            if (i + j) >= 2:
                p_over15 += p
            if (i + j) >= 3:
                p_over25 += p
            if i >= 1 and j >= 1:
                p_btts += p

    if p_home >= 0.62:
        sug_1x2 = f"Gana {local} ({p_home*100:.0f}%)"
        prob_1x2 = p_home
        pick_1x2 = f"{local} gana"
    elif p_away >= 0.60:
        sug_1x2 = f"Gana {visita} ({p_away*100:.0f}%)"
        prob_1x2 = p_away
        pick_1x2 = f"{visita} gana"
    elif (p_home + p_draw) >= (p_away + p_draw):
        prob_1x2 = p_home + p_draw
        sug_1x2 = f"1X {local} ({prob_1x2*100:.0f}%)"
        pick_1x2 = f"1X ({local} o Empate)"
    else:
        prob_1x2 = p_away + p_draw
        sug_1x2 = f"X2 {visita} ({prob_1x2*100:.0f}%)"
        pick_1x2 = f"X2 (Empate o {visita})"

    if exp_goles >= 2.85:
        sug_goles = "+2.5 goles"
        prob_goles = p_over25
        pick_goles = "Más de 2.5 goles"
    elif exp_goles >= 2.15:
        sug_goles = "+1.5 goles"
        prob_goles = p_over15
        pick_goles = "Más de 1.5 goles"
    else:
        sug_goles = "-3.5 goles"
        prob_goles = 1.0 - (p_over25 * 0.55)
        pick_goles = "Menos de 3.5 goles"
    goles_sub = f"Prom. esperado: {exp_goles:.1f}"

    btts_txt = f"Sí ({p_btts*100:.0f}%)" if p_btts >= 0.54 else f"No ({(1-p_btts)*100:.0f}%)"

    exp_corners = ((cf_l + cc_v) / 2.0) + ((cf_v + cc_l) / 2.0)
    if exp_corners >= 10.2:
        sug_corners = "+8.5 córners"
    elif exp_corners >= 8.8:
        sug_corners = "+7.5 córners"
    else:
        sug_corners = "+6.5 córners"
    corners_sub = f"Prom. esperado: {exp_corners:.1f}"

    exp_amarillas = am_l + am_v
    if exp_amarillas >= 4.4:
        sug_amarillas = "+3.5 tarjetas"
    elif exp_amarillas >= 3.3:
        sug_amarillas = "+2.5 tarjetas"
    else:
        sug_amarillas = "-4.5 tarjetas"
    tarjetas_sub = f"Prom. esperado: {exp_amarillas:.1f}"

    if exp_goles >= 2.85 and exp_corners >= 9.5:
        perfil = "Ofensivo / Ritmo alto"
    elif exp_amarillas >= 4.4:
        perfil = "Friccionado / Cortado"
    elif p_home >= 0.60:
        perfil = "Dominio local"
    elif p_away >= 0.58:
        perfil = "Dominio visitante"
    else:
        perfil = "Equilibrado / Táctico"

    if prob_1x2 >= prob_goles:
        mejor_prob = prob_1x2
        mejor_pick = f"{local} vs {visita} -> {pick_1x2} ({prob_1x2*100:.0f}%)"
    else:
        mejor_prob = prob_goles
        mejor_pick = f"{local} vs {visita} -> {pick_goles} ({prob_goles*100:.0f}%)"

    if mejor_prob >= 0.76:
        confianza = "Alta"
    elif mejor_prob >= 0.66:
        confianza = "Media"
    else:
        confianza = "Ajustada"

    racha_l = racha_reciente(datos, local, 5)
    racha_v = racha_reciente(datos, visita, 5)
    racha_txt = f"{local}: {racha_l} | {visita}: {racha_v}"

    return {
        "partido": nombre_mostrar,
        "perfil": perfil,
        "confianza": confianza,
        "sug_1x2": sug_1x2,
        "goles": sug_goles,
        "goles_sub": goles_sub,
        "btts": btts_txt,
        "corners": sug_corners,
        "corners_sub": corners_sub,
        "tarjetas": sug_amarillas,
        "tarjetas_sub": tarjetas_sub,
        "racha": racha_txt,
        "contexto": contexto_html,
        "prob_max": mejor_prob,
        "pick_combinada": mejor_pick,
    }

def generar_html(resultados, combinada):
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    filas_html = ""
    for r in resultados:
        clase_estado = "warning" if r["sug_1x2"] == "No disponible" else "highlight"
        filas_html += f"""
        <tr>
            <td><strong>{r['partido']}</strong><br><span class="small">{r['racha']}</span></td>
            <td>{r['perfil']}<br><span class="small">Confianza: <strong>{r['confianza']}</strong></span></td>
            <td class="{clase_estado}">{r['sug_1x2']}</td>
            <td>{r['goles']}<br><span class="small">{r['goles_sub']} | Ambos marcan: {r['btts']}</span></td>
            <td>{r['corners']}<br><span class="small">{r['corners_sub']}</span></td>
            <td>{r['tarjetas']}<br><span class="small">{r['tarjetas_sub']}</span></td>
            <td class="ctx">{r['contexto']}</td>
        </tr>"""

    items_comb = "".join(f"<li>{c}</li>" for c in combinada) if combinada else "<li>Agrega al menos 2 partidos válidos.</li>"

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Pronósticos Fútbol - {fecha}</title>
<style>
    body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 24px; }}
    h1 {{ color: #38bdf8; margin-bottom: 4px; }}
    .sub {{ color: #94a3b8; font-size: 14px; margin-bottom: 20px; }}
    table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; }}
    th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #334155; font-size: 13.5px; vertical-align: top; }}
    th {{ background: #0284c7; color: #ffffff; }}
    tr:hover {{ background: #263349; }}
    .highlight {{ color: #4ade80; font-weight: bold; }}
    .warning {{ color: #fbbf24; font-weight: bold; }}
    .small {{ font-size: 11.5px; color: #94a3b8; }}
    .ctx {{ font-size: 12.5px; color: #cbd5e1; max-width: 320px; line-height: 1.4; }}
    .box {{ margin-top: 24px; background: #1e293b; padding: 16px 20px; border-left: 4px solid #4ade80; border-radius: 6px; }}
    .box h2 {{ margin-top: 0; color: #4ade80; font-size: 18px; }}
    li {{ margin-bottom: 6px; }}
</style>
</head>
<body>
    <h1>Análisis Estadístico de Jornada</h1>
    <div class="sub">Generado el {fecha} | Modelo Poisson + Rachas + Bajas y Árbitro en Vivo</div>
    <table>
        <thead>
            <tr>
                <th>Partido y Racha (Últ. 5)</th>
                <th>Perfil y Confianza</th>
                <th>Sugerencia Moderada</th>
                <th>Goles / BTTS</th>
                <th>Córners</th>
                <th>Tarjetas</th>
                <th>Árbitro y Bajas (Hoy / Mañana)</th>
            </tr>
        </thead>
        <tbody>{filas_html}
        </tbody>
    </table>
    <div class="box">
        <h2>Combinada Moderada Sugerida (Top selecciones por probabilidad)</h2>
        <ul>{items_comb}</ul>
    </div>
</body>
</html>"""
    with open("reporte.html", "w", encoding="utf-8") as f:
        f.write(html)

def main():
    partidos_raw = []
    if len(sys.argv) > 1:
        entrada = " ".join(sys.argv[1:])
        partidos_raw = [p.strip() for p in entrada.split(";") if p.strip()]
    elif os.path.exists("partidos.txt"):
        with open("partidos.txt", "r", encoding="utf-8") as f:
            partidos_raw = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    else:
        print('Uso: python3 predecir.py "Colo Colo vs U. de Chile; River Plate vs Boca Juniors"')
        sys.exit(1)

    api_key = cargar_api_key()
    fixtures_map, injuries_map = obtener_contexto_api(api_key)
    datos = cargar_datos()
    resultados = []
    for item in partidos_raw:
        sep = " vs " if " vs " in item.lower() else " - "
        idx = item.lower().find(sep)
        if idx != -1:
            eq1 = item[:idx].strip()
            eq2 = item[idx + len(sep):].strip()
            resultados.append(predecir_partido(datos, eq1, eq2, fixtures_map, injuries_map))

    validos = sorted([r for r in resultados if r["pick_combinada"]], key=lambda x: x["prob_max"], reverse=True)
    combinada = [r["pick_combinada"] for r in validos[:4]]

    generar_html(resultados, combinada)
    print("\n[OK] Reporte actualizado en reporte.html\n")

if __name__ == "__main__":
    main()
