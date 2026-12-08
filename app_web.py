import os
import streamlit as st
import actualizar
import predecir

st.set_page_config(
    page_title="Predictor de Fútbol",
    page_icon="⚽",
    layout="wide",
)

# Carga la API Key desde Streamlit Secrets (en la nube) o desde .env (en local)
api_key = None
if "API_FOOTBALL_KEY" in st.secrets:
    api_key = st.secrets["API_FOOTBALL_KEY"]
else:
    api_key = predecir.cargar_api_key()

st.title("⚽ Predictor Estadístico de Fútbol")
st.caption("Modelo Poisson + Córners + Tarjetas + Bajas y Árbitro en Vivo")

# Descarga inicial automática si el servidor en la nube aún no tiene los CSV
if not os.path.exists("data") or not os.listdir("data"):
    with st.spinner("Descargando estadísticas iniciales de las 28 ligas..."):
        exec(open("actualizar.py", encoding="utf-8").read())

with st.sidebar:
    st.header("Opciones")
    if st.button("🔄 Actualizar datos de ligas", use_container_width=True):
        with st.spinner("Actualizando estadísticas de las ligas..."):
            exec(open("actualizar.py", encoding="utf-8").read())
        st.success("Ligas actualizadas correctamente.")
    st.info("Compatible con iPhone y Android. Usa 'Agregar a pantalla de inicio' en tu navegador para instalarla como app.")

texto_defecto = ""
if os.path.exists("partidos.txt"):
    with open("partidos.txt", "r", encoding="utf-8") as f:
        texto_defecto = f.read().strip()

entrada = st.text_area(
    "Escribe tus partidos (uno por línea):",
    value=texto_defecto,
    height=180,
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
            resultados = []
            for item in lineas:
                sep = " vs " if " vs " in item.lower() else " - "
                idx = item.lower().find(sep)
                if idx != -1:
                    eq1 = item[:idx].strip()
                    eq2 = item[idx + len(sep):].strip()
                    resultados.append(predecir.predecir_partido(datos, eq1, eq2, fixtures_map, injuries_map))

        validos = sorted([r for r in resultados if r["pick_combinada"]], key=lambda x: x["prob_max"], reverse=True)
        combinada = [r["pick_combinada"] for r in validos[:4]]

        st.subheader("🎯 Combinada Moderada Sugerida")
        if combinada:
            for c in combinada:
                st.success(f"• {c}")
        else:
            st.info("Agrega al menos 2 partidos con datos disponibles para armar la combinada.")

        st.subheader("📊 Análisis Detallado por Partido")
        for r in resultados:
            with st.expander(f"{r['partido']} — {r['sug_1x2']}", expanded=True):
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Sugerencia", r["sug_1x2"])
                c2.metric("Goles", r["goles"])
                c3.metric("Córners", r["corners"])
                c4.metric("Tarjetas", r["tarjetas"])
                st.markdown(f"**Perfil:** {r['perfil']}")
                st.markdown(r["contexto"], unsafe_allow_html=True)
