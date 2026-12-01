import os
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Strike Reports - Dashboard v3", layout="wide")
st.title("Análisis Interactivo de Reportes de Impacto")

RUTA_CSV = "STRIKE_REPORTS.csv"

MESES = [
    "Ene", "Feb", "Mar", "Abr", "May", "Jun",
    "Jul", "Ago", "Sep", "Oct", "Nov", "Dic",
]

FASES_ES = {
    "Approach": "Aproximación",
    "Take-off Run": "Carrera de despegue",
    "Landing Roll": "Carrera de aterrizaje",
    "Climb": "Ascenso",
    "Departure": "Salida",
    "Descent": "Descenso",
    "En Route": "En ruta",
    "Taxi": "Rodaje",
    "Parked": "Estacionado",
    "Arrival": "Llegada",
    "Local": "Vuelo local",
}

NOMBRES_DANO = {
    "N": "Sin daño",
    "M": "Menor",
    "M?": "Indeterminado",
    "S": "Sustancial",
    "D": "Destruido",
}

PARTES = {
    "RAD": "Radomo (nariz frontal)",
    "WINDSHLD": "Parabrisas",
    "NOSE": "Nariz",
    "ENG1": "Motor 1",
    "ENG2": "Motor 2",
    "ENG3": "Motor 3",
    "ENG4": "Motor 4",
    "PROP": "Hélice",
    "WING_ROT": "Ala / rotor",
    "FUSE": "Fuselaje",
    "LG": "Tren de aterrizaje",
    "TAIL": "Cola",
    "LGHTS": "Luces",
    "OTHER": "Otro",
}

MOMENTOS = {
    "Dawn": "Amanecer",
    "Day": "Día",
    "Dusk": "Atardecer",
    "Night": "Noche",
}

CLASES_AVION = {
    "A": "Avión",
    "B": "Helicóptero",
}

MASAS_AVION = {
    1: "Hasta 2.250 kg",
    2: "2.251 a 5.700 kg",
    3: "5.701 a 27.000 kg",
    4: "27.001 a 272.000 kg",
    5: "Más de 272.000 kg",
}

CIELO_ES = {
    "No Cloud": "Despejado",
    "Some Cloud": "Parcialmente nublado",
    "Overcast": "Cubierto",
}

TAMANO_AVE = {
    "Small": "Pequeña",
    "Medium": "Mediana",
    "Large": "Grande",
}

REGIONES_FAA = {
    "AAL": "Alaska",
    "ACE": "Central",
    "AEA": "Este",
    "AGL": "Grandes Lagos",
    "ANE": "Nueva Inglaterra",
    "ANM": "Noroeste montañoso",
    "ASO": "Sur",
    "ASW": "Suroeste",
    "AWP": "Oeste-Pacífico",
    "FGN": "Extranjero",
}

PRECIP_ES = {
    "None": "Sin precipitación",
    "Rain": "Lluvia",
    "Fog": "Niebla",
    "Snow": "Nieve",
}

COLUMNAS_BASE = [
    "INCIDENT_YEAR",
    "INCIDENT_MONTH",
    "TIME",
    "PHASE_OF_FLIGHT",
    "DAMAGE_LEVEL",
    "TIME_OF_DAY",
    "AC_CLASS",
    "AC_MASS",
    "SKY",
    "SIZE",
    "FAAREGION",
    "NR_INJURIES",
    "NR_FATALITIES",
    "AIRCRAFT",
    "HEIGHT",
    "AIRPORT",
    "LATITUDE",
    "LONGITUDE",
    "STATE",
    "ENROUTE_STATE",
    "INDEX_NR",
    "SPECIES",
    "EFFECT",
    "PRECIPITATION",
]


@st.cache_data(show_spinner="Cargando y optimizando datos...")
def cargar_datos(fuente) -> pd.DataFrame:
    cols_partes = []
    for p in PARTES:
        for prefijo in ("STR_", "DAM_"):
            cols_partes.append(prefijo + p)

    # Detecta columnas disponibles sin cargar todo el archivo si es posible
    encabezado = pd.read_csv(fuente, nrows=0).columns.tolist()
    if hasattr(fuente, "seek"):
        fuente.seek(0)

    cols_a_leer = [c for c in COLUMNAS_BASE + cols_partes if c in encabezado]
    df = pd.read_csv(
        fuente,
        usecols=cols_a_leer if cols_a_leer else None,
        low_memory=False,
    )

    if "INCIDENT_YEAR" in df.columns:
        df["INCIDENT_YEAR"] = pd.to_numeric(df["INCIDENT_YEAR"], errors="coerce")
    if "INCIDENT_MONTH" in df.columns:
        df["INCIDENT_MONTH"] = pd.to_numeric(df["INCIDENT_MONTH"], errors="coerce")