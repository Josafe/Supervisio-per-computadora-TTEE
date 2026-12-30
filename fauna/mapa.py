"""El mapa dels punts amb càmera (RF-50): què se'n diu i què no."""
from datetime import date, timedelta

OEST, SUD, EST, NORD = 0.52, 40.54, 0.91, 40.84  # el que es dibuixa: scripts/fa_mapa.py
QUADRE_LAT, QUADRE_LON = 0.03, 0.04  # graus: uns 3,3 per 3,4 quilòmetres
PERIODES = (1, 7, 30)  # dies
SETMANA = 7
SEGURES = {"no amenaçada"}


def punt(lat, lon, zona):
    """El que es desa. D'una zona només se'n desa el quadre: el lloc exacte no ha de quedar escrit enlloc."""
    if not (SUD <= lat <= NORD and OEST <= lon <= EST):
        raise ValueError("aquest lloc és fora del mapa")
    if zona:
        lat = SUD + (int((lat - SUD) / QUADRE_LAT + 1e-9) + 0.5) * QUADRE_LAT
        lon = OEST + (int((lon - OEST) / QUADRE_LON + 1e-9) + 0.5) * QUADRE_LON
    return {"lat": round(min(lat, NORD), 4), "lon": round(min(lon, EST), 4), "zona": zona}


def des_de(dies, avui=None):
    return str((avui or date.today()) - timedelta(days=dies - 1))


def ensenya(vistes, fitxes, dies):
    """Les espècies d'un punt. De les amenaçades, i de les que no se sap si ho són, no se'n diu el dia.

    Per això en un període de menys d'una setmana no hi surten: seria dir-lo. L'estat de la fitxa és el de tot el món;
    una espècie pot estar bé al món i malament a Catalunya. Per això el mapa encara no s'ensenya als convidats.
    """
    sortida = []
    for vista in vistes:
        segura = fitxes.get(vista["especie"], {}).get("conservacio") in SEGURES
        if segura or dies >= SETMANA:
            sortida.append({**vista, "ultima": vista["ultima"] if segura else None})
    return sortida
