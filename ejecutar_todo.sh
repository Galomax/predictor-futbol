#!/bin/bash
cd ~/predictor_futbol || exit 1

echo "=================================================="
echo " 1. Abriendo partidos.txt en el editor..."
echo " 2. Escribe tus partidos, guarda (Ctrl+S) y cierra."
echo "=================================================="

mousepad partidos.txt &
sleep 1
echo ""
read -p ">>> Cuando hayas GUARDADO los partidos, presiona ENTER aqui para calcular..."

echo ""
if [ -z "$(find data -name '*.csv' -mmin -4320 2>/dev/null)" ]; then
    echo "Actualizando estadisticas de las ligas (espera unos segundos)..."
    python3 actualizar.py
fi

echo "Calculando pronosticos..."
python3 predecir.py
xdg-open reporte.html >/dev/null 2>&1 &

echo ""
read -p "Listo. Reporte abierto en el navegador. Presiona ENTER para cerrar esta ventana..."
