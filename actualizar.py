import os
import json
import urllib.request
from datetime import datetime

FOOTBALL_KEY = os.environ.get("FOOTBALL_API_KEY")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

# 1. Buscar partidos de hoy en API-Football (Liga 2 = Champions League, 39 = Premier, 140 = LaLiga, 128 = Liga Argentina)
hoy = datetime.utcnow().strftime('%Y-%m-%d')
url_futbol = f"https://api-sports.io{hoy}"
req_futbol = urllib.request.Request(url_futbol, headers={"x-apisports-key": FOOTBALL_KEY})

partido_nombre = "Sin partidos destacados hoy"
marcador = "- : -"
estado = "En espera"
local_jugadores = []
visitante_jugadores = []

try:
    with urllib.request.urlopen(req_futbol) as res:
        data = json.loads(res.read().decode())
        partidos = data.get("response", [])
        if partidos:
            # Toma el primer partido disponible del día
            p = partidos[0]
            fixture_id = p["fixture"]["id"]
            eq_local = p["teams"]["home"]["name"]
            eq_vis = p["teams"]["away"]["name"]
            goles_l = p["goals"]["home"] if p["goals"]["home"] is not None else 0
            goles_v = p["goals"]["away"] if p["goals"]["away"] is not None else 0
            
            partido_nombre = f"{eq_local} vs {eq_vis}"
            marcador = f"{goles_l} - {goles_v}"
            estado = p["fixture"]["status"]["long"]

            # Buscar alineaciones del partido
            url_lineup = f"https://api-sports.io{fixture_id}"
            req_lineup = urllib.request.Request(url_lineup, headers={"x-apisports-key": FOOTBALL_KEY})
            with urllib.request.urlopen(req_lineup) as res_l:
                lineups = json.loads(res_l.read().decode()).get("response", [])
                if len(lineups) >= 2:
                    local_jugadores = [j["player"]["name"] for j in lineups[0].get("startXI", [])]
                    visitante_jugadores = [j["player"]["name"] for j in lineups[1].get("startXI", [])]
except Exception as e:
    estado = f"Error buscando datos: {str(e)}"

# 2. Pedirle un breve análisis táctico a Gemini
prompt = f"Escribí un comentario corto de 2 oraciones en español sobre este partido: {partido_nombre}, marcador actual {marcador} ({estado}). Locales: {', '.join(local_jugadores)}. Visitantes: {', '.join(visitante_jugadores)}."
url_gemini = f"https://googleapis.com{GEMINI_KEY}"
payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
req_gemini = urllib.request.Request(url_gemini, data=payload, headers={"Content-Type": "application/json"})

analisis_ia = "Análisis no disponible por el momento."
try:
    with urllib.request.urlopen(req_gemini) as res_g:
        resp_g = json.loads(res_g.read().decode())
        analisis_ia = resp_g["candidates"][0]["content"]["parts"][0]["text"]
except Exception as e:
    analisis_ia = "Esperando actualización de la IA."

# 3. Guardar todo en datos.json
resultado_final = {
    "partido": partido_nombre,
    "marcador": marcador,
    "estado": estado,
    "local": local_jugadores if local_jugadores else ["Alineación aún no confirmada"],
    "visitante": visitante_jugadores if visitante_jugadores else ["Alineación aún no confirmada"],
    "analisis_ia": analisis_ia
}

with open("datos.json", "w", encoding="utf-8") as f:
    json.dump(resultado_final, f, ensure_ascii=False, indent=2)
