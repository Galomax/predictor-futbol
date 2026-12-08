import os
import inspect
import importlib
import urllib.parse
import streamlit as st
import predecir

importlib.reload(predecir)

st.set_page_config(
    page_title="Predictor de Fútbol",
    page_icon="⚽",
    layout="wide",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    .grid-2x2 {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px;
        margin-top: 6px;
        margin-bottom: 10px;
    }
    .kpi-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 8px 10px;
    }
    .kpi-label {
        font-size: 11px;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }
    .kpi-val {
        font-size: 15px;
        font-weight: 700;
        color: #f8fafc;
        margin-top: 2px;
    }
    .kpi-val-green {
        font-size: 15px;
        font-weight: 700;
        color: #4ade80;
        margin-top: 2px;
    }
    .kpi-sub {
        font-size: 11px;
        color: #94a3b8;
        margin-top: 1px;
    }
    .meta-box {
        font-size: 12.5px;
        color: #cbd5e1;
        line-height: 1.45;
        background: #0f172a;
        padding: 8px 10px;
        border-radius: 6px;
        border-left: 3px solid #38bdf8;
    }
    .badge {
        display: inline-block;
        padding: 2px 7px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: bold;
        background: #0284c7;
        color: #fff;
        margin-left: 6px;
    }
    .btn-google {
        display: inline-block;
        margin-top: 8px;
        padding: 6px 12px;
        background: #38bdf8;
        color: #0f172a !important;
        text-decoration: none;
        border-radius: 6px;
        font-weight: 700;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)

api_key = None
if "API_FOOTBALL_KEY" in st.secrets:
    api_key = st.secrets["API_FOOTBALL_KEY"]
else:
    api_key = predecir.cargar_api_key()

st.markdown("### ⚽ Predictor Estadístico de Fútbol")
st.caption("Modelo Poisson + Rachas Cronológicas + Ambos Marcan + Bajas y Árbitro")

if not os.path.exists("data") or not os.listdir("data"):
    with st.spinner("Descargando estadísticas iniciales de las ligas..."):
        exec(open("actualizar.py", encoding="utf-8").read())

with st.sidebar:
    st.header("Opciones")
    if st.button("🔄 Actualizar datos de ligas", use_container_width=True):
        with st.spinner("Actualizando estadísticas..."):
            exec(open("actualizar.py", encoding="utf-8").read())
        st.success("Ligas actualizadas.")

texto_defecto = ""
if os.path.exists("partidos.txt"):
    with open("partidos.txt", "r", encoding="utf-8") as f:
        texto_defecto = f.read().strip()

entrada = st.text_area(
    "Partidos a analizar (uno por línea):",
    value=texto_defecto,
    height=150,
    placeholder="Ejemplo:\nArsenal vs Everton\nColo Colo vs U. de Chile\nRiver Plate vs Boca Juniors",
)

if st.button("🚀 Analizar Jornada", type="primary", use_container_width=True):
    lineas = [l.strip() for l in entrada.splitlines() if l.strip() and not l.startswith("#")]
    if not lineas:
        st.warning("Escribe al menos un partido con formato 'Equipo A vs Equipo B'.")
    else:
        with st.spinner("Calculando probabilidades y consultando bajas/árbitro..."):
            fixtures_map, injuries_map = predecir.obtener_contexto_api(api_key)
            datos = predecir.cargar_datos()
            acepta_api_key = len(inspect.signature(predecir.predecir_partido).parameters) >= 6
            resultados = []
            for item in lineas:
                sep = " vs " if " vs " in item.lower() else " - "
                idx = item.lower().find(sep)
                if idx != -1:
                    eq1 = item[:idx].strip()
                    eq2 = item[idx + len(sep):].strip()
                    if acepta_api_key:
                        resultados.append(predecir.predecir_partido(datos, eq1, eq2, fixtures_map, injuries_map, api_key))
                    else:
                        resultados.append(predecir.predecir_partido(datos, eq1, eq2, fixtures_map, injuries_map))

        validos = sorted([r for r in resultados if r.get("pick_combinada")], key=lambda x: x.get("prob_max", 0), reverse=True)
        combinada = [r["pick_combinada"] for r in validos[:4]]

        st.markdown("#### 🎯 Combinada Moderada Sugerida")
        if combinada:
            for c in combinada:
                st.success(f"• {c}")
        else:
            st.info("Agrega al menos 2 partidos con datos disponibles para armar la combinada.")

        st.markdown("#### 📊 Análisis por Partido")
        for r in resultados:
            partido_txt = r.get("partido", "")
            sug_txt = r.get("sug_1x2", "No disponible")
            confianza = r.get("confianza", "-")
            btts = r.get("btts", "-")
            goles = r.get("goles", "-")
            goles_sub = r.get("goles_sub", "")
            corners = r.get("corners", "-")
            corners_sub = r.get("corners_sub", "")
            tarjetas = r.get("tarjetas", "-")
            tarjetas_sub = r.get("tarjetas_sub", "")
            perfil = r.get("perfil", "-")
            racha = r.get("racha", "-")
            contexto = r.get("contexto", "")

            query_google = urllib.parse.quote_plus(partido_txt)
            url_versus = r.get("url_versus") or f"https://www.google.com/search?q={query_google}"

            with st.expander(f"{partido_txt} — {sug_txt}", expanded=True):
                st.markdown(f"""
                <div class="grid-2x2">
                    <div class="kpi-card">
                        <div class="kpi-label">Sugerencia <span class="badge">{confianza}</span></div>
                        <div class="kpi-val-green">{sug_txt}</div>
                        <div class="kpi-sub">Ambos marcan: {btts}</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Goles</div>
                        <div class="kpi-val">{goles}</div>
                        <div class="kpi-sub">{goles_sub}</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Córners</div>
                        <div class="kpi-val">{corners}</div>
                        <div class="kpi-sub">{corners_sub}</div>
                    </div>
                    <div class="kpi-card">
                        <div class="kpi-label">Tarjetas</div>
                        <div class="kpi-val">{tarjetas}</div>
                        <div class="kpi-sub">{tarjetas_sub}</div>
                    </div>
                </div>
                <div class="meta-box">
                    <strong>Perfil:</strong> {perfil}<br>
                    <strong>Racha (Últ. 5):</strong> {racha}<br>
                    {contexto}<br>
                    <a class="btn-google" href="{url_versus}" target="_blank" rel="noopener">🔍 Ver partido y tabla en Google</a>
                </div>
                """, unsafe_allow_html=True)
