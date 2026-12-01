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


@st.cache_data
def cargar_datos(fuente) -> pd.DataFrame:
    df = pd.read_csv(fuente)
    df["HORA"] = pd.to_datetime(df["TIME"], format="%H:%M", errors="coerce").dt.hour
    df["FASE"] = df["PHASE_OF_FLIGHT"].map(FASES_ES).fillna(df["PHASE_OF_FLIGHT"])
    df["CON_DANO"] = df["DAMAGE_LEVEL"].isin(["M", "M?", "S", "D"])
    df["DANO"] = df["DAMAGE_LEVEL"].map(NOMBRES_DANO).fillna(df["DAMAGE_LEVEL"])
    df["MOMENTO_DIA"] = df["TIME_OF_DAY"].map(MOMENTOS)
    df["CLASE_AV"] = df["AC_CLASS"].dropna().map(lambda c: CLASES_AVION.get(c, "Otros"))
    df["MASA_AV"] = df["AC_MASS"].map(MASAS_AVION)
    df["WEATHER"] = df["SKY"].map(CIELO_ES)
    df["TAMANO_AVE"] = df["SIZE"].map(TAMANO_AVE).fillna(df["SIZE"])
    df["REGION_FAA"] = df["FAAREGION"].map(REGIONES_FAA).fillna(df["FAAREGION"])

    for p in PARTES:
        for prefijo in ("STR_", "DAM_"):
            col = prefijo + p
            if col in df.columns:
                df[col] = (
                    df[col].notna()
                    & (df[col].astype(str).str.strip() != "")
                    & (df[col].astype(str).str.strip() != "0")
                ).astype(int)

    return df


if os.path.exists(RUTA_CSV):
    df = cargar_datos(RUTA_CSV)
else:
    archivo = st.file_uploader(
        "No se encontró STRIKE_REPORTS.csv en la carpeta. Súbelo aquí:",
        type="csv",
    )
    if archivo is None:
        st.stop()
    df = cargar_datos(archivo)


with st.sidebar:
    st.header("Filtros")

    anios_disp = sorted(df["INCIDENT_YEAR"].dropna().unique())
    rango_anios = st.select_slider(
        "Rango de años",
        options=anios_disp,
        value=(anios_disp[0], anios_disp[-1]),
    )

    solo_con_dano = st.checkbox("Solo incidentes con daño", value=False)

    fases_disp = sorted(df["FASE"].dropna().unique())
    fases_sel = st.multiselect("Fases de vuelo", options=fases_disp, default=fases_disp)

    excluir_unknown = st.checkbox("Excluir 'Unknown' en aeronaves, aeropuertos y especies", value=True)


df_f = df[
    (df["INCIDENT_YEAR"] >= rango_anios[0])
    & (df["INCIDENT_YEAR"] <= rango_anios[1])
    & (df["FASE"].isin(fases_sel))
]
if solo_con_dano:
    df_f = df_f[df_f["CON_DANO"]]

if df_f.empty:
    st.warning("No hay registros con los filtros seleccionados.")
    st.stop()


k1, k2, k3, k4 = st.columns(4)
k1.metric("Total incidentes", "{:,}".format(len(df_f)))
k2.metric("% con daño", "{:.1f}%".format(df_f["CON_DANO"].mean() * 100))
k3.metric("Heridos totales", "{:,}".format(int(df_f["NR_INJURIES"].fillna(0).sum())))
k4.metric("Muertes totales", "{:,}".format(int(df_f["NR_FATALITIES"].fillna(0).sum())))


(
    tab_tiempo,
    tab_fase_av,
    tab_altura,
    tab_partes,
    tab_geo,
    tab_aves,
    tab_consec,
    tab_clima,
) = st.tabs(
    [
        "Tiempo",
        "Fases y Aeronaves",
        "Altura",
        "Partes del avión",
        "Aeropuertos, Estados y Regiones",
        "Especies y Tamaño de ave",
        "Consecuencias y Gravedad",
        "Clima",
    ]
)

with tab_tiempo:
    vista_tiempo = st.segmented_control(
        "Elige cómo analizar el tiempo",
        options=[
            "Línea por año",
            "Barras por año",
            "Barras por mes (%)",
            "Mapa de calor (Año x Mes)",
            "Barras por hora (%)",
            "Momento del día",
            "Mapa de calor (Hora x Mes)",
        ],
        default="Línea por año",
        key="btn_tiempo",
    )

    fig = None

    if vista_tiempo == "Línea por año":
        d_anio = df_f["INCIDENT_YEAR"].dropna().value_counts().sort_index().reset_index()
        d_anio.columns = ["Año", "Incidentes"]
        if not d_anio.empty:
            fig = px.line(d_anio, x="Año", y="Incidentes", markers=True, title="Incidentes por año")
            fig.update_traces(hovertemplate="Año: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    elif vista_tiempo == "Barras por año":
        d_anio = df_f["INCIDENT_YEAR"].dropna().value_counts().sort_index().reset_index()
        d_anio.columns = ["Año", "Incidentes"]
        if not d_anio.empty:
            fig = px.bar(d_anio, x="Año", y="Incidentes", text="Incidentes", title="Incidentes por año (barras)")
            fig.update_traces(hovertemplate="Año: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    elif vista_tiempo == "Barras por mes (%)":
        meses_num = pd.to_numeric(df_f["INCIDENT_MONTH"], errors="coerce").dropna().astype(int)
        meses_num = meses_num[meses_num.between(1, 12)]
        por_mes = meses_num.value_counts().sort_index().reset_index()
        por_mes.columns = ["Mes_num", "Incidentes"]
        if not por_mes.empty and por_mes["Incidentes"].sum() > 0:
            por_mes["Mes"] = por_mes["Mes_num"].map(lambda m: MESES[m - 1])
            por_mes["%"] = (por_mes["Incidentes"] / por_mes["Incidentes"].sum() * 100).round(1)
            fig = px.bar(
                por_mes,
                x="Mes",
                y="Incidentes",
                text="%",
                hover_data=["%"],
                title="Incidentes por mes (texto = % del total)",
            )
            fig.update_traces(
                hovertemplate="Mes: %{x}<br>Incidentes: %{y:,}<br>% del total: %{customdata[0]}%<extra></extra>"
            )

    elif vista_tiempo == "Mapa de calor (Año x Mes)":
        meses_hm = pd.to_numeric(df_f["INCIDENT_MONTH"], errors="coerce")
        mask_hm = df_f["INCIDENT_YEAR"].notna() & meses_hm.between(1, 12)
        if mask_hm.any():
            tabla_hm = pd.crosstab(
                df_f.loc[mask_hm, "INCIDENT_YEAR"],
                meses_hm.loc[mask_hm].astype(int),
            )
            tabla_hm = tabla_hm.reindex(columns=range(1, 13), fill_value=0)
            tabla_hm.columns = MESES
            fig = px.imshow(
                tabla_hm,
                aspect="auto",
                color_continuous_scale="Reds",
                labels={"x": "Mes", "y": "Año", "color": "Incidentes"},
                title="Incidentes por año y mes",
            )
            fig.update_traces(hovertemplate="Año: %{y}<br>Mes: %{x}<br>Incidentes: %{z:,}<extra></extra>")

    elif vista_tiempo == "Barras por hora (%)":
        horas_num = pd.to_numeric(df_f["HORA"], errors="coerce").dropna().astype(int)
        horas_num = horas_num[horas_num.between(0, 23)]
        por_hora = horas_num.value_counts().sort_index().reset_index()
        por_hora.columns = ["Hora", "Incidentes"]
        if not por_hora.empty and por_hora["Incidentes"].sum() > 0:
            por_hora["%"] = (por_hora["Incidentes"] / por_hora["Incidentes"].sum() * 100).round(1)
            fig = px.bar(
                por_hora,
                x="Hora",
                y="Incidentes",
                text="%",
                hover_data=["%"],
                title="Incidentes por hora del día (texto = % del total)",
            )
            fig.update_xaxes(dtick=1)
            fig.update_traces(
                hovertemplate="Hora: %{x}:00<br>Incidentes: %{y:,}<br>% del total: %{customdata[0]}%<extra></extra>"
            )

    elif vista_tiempo == "Momento del día":
        orden_m = list(MOMENTOS.values())
        por_m = df_f["MOMENTO_DIA"].value_counts().reindex(orden_m).fillna(0).astype(int).reset_index()
        por_m.columns = ["Momento del día", "Incidentes"]
        if por_m["Incidentes"].sum() > 0:
            fig = px.bar(
                por_m,
                x="Momento del día",
                y="Incidentes",
                text="Incidentes",
                title="Incidentes según momento del día",
            )
            fig.update_traces(hovertemplate="%{x}<br>Incidentes: %{y:,}<extra></extra>")

    else:
        horas_hm = pd.to_numeric(df_f["HORA"], errors="coerce")
        meses_hm2 = pd.to_numeric(df_f["INCIDENT_MONTH"], errors="coerce")
        mask_hm2 = horas_hm.between(0, 23) & meses_hm2.between(1, 12)
        if mask_hm2.any():
            hm_hora_mes = pd.crosstab(
                horas_hm.loc[mask_hm2].astype(int),
                meses_hm2.loc[mask_hm2].astype(int),
            )
            hm_hora_mes = hm_hora_mes.reindex(columns=range(1, 13), fill_value=0)
            hm_hora_mes.columns = MESES
            fig = px.imshow(
                hm_hora_mes,
                aspect="auto",
                color_continuous_scale="Blues",
                labels={"x": "Mes", "y": "Hora", "color": "Incidentes"},
                title="Incidentes por hora y mes",
            )
            fig.update_traces(hovertemplate="Hora: %{y}:00<br>Mes: %{x}<br>Incidentes: %{z:,}<extra></extra>")

    if fig is not None:
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No hay suficientes datos válidos para esta vista con los filtros actuales.")
        
with tab_fase_av:
    vista_fase = st.segmented_control(
        "Elige el gráfico de fases o aeronaves",
        options=[
            "Impactos por fase (%)",
            "% con daño por fase",
            "Evolución top 5 fases",
            "Top 15 aeronaves",
            "Clase de aeronave",
            "Tamaño (masa) de aeronave",
        ],
        default="Impactos por fase (%)",
        key="btn_fase_av",
    )

    por_fase = df_f["FASE"].value_counts()

    if vista_fase == "Impactos por fase (%)":
        d_fase = por_fase.reset_index()
        d_fase.columns = ["Fase", "impactos"]
        d_fase["%"] = (d_fase["impactos"] / d_fase["impactos"].sum() * 100).round(1)
        fig = px.bar(
            d_fase,
            x="impactos",
            y="Fase",
            orientation="h",
            text="%",
            hover_data=["impactos", "%"],
            title="Impactos según fase del vuelo (texto = % del total)",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(
            hovertemplate="%{y}<br>Impactos: %{x:,}<br>% del total: %{customdata[1]}%<extra></extra>"
        )

    elif vista_fase == "% con daño por fase":
        dano_fase = (df_f.groupby("FASE")["CON_DANO"].mean() * 100).round(1).sort_values(ascending=False)
        d_dano = dano_fase.reset_index()
        d_dano.columns = ["Fase", "% con daño"]
        fig = px.bar(
            d_dano,
            x="% con daño",
            y="Fase",
            orientation="h",
            text="% con daño",
            title="Porcentaje de impactos que causaron daño, por fase",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="%{y}<br>% con daño: %{x}%<extra></extra>")

    elif vista_fase == "Evolución top 5 fases":
        top5 = por_fase.head(5).index
        d_fase_anio = (
            df_f[df_f["FASE"].isin(top5)]
            .groupby(["INCIDENT_YEAR", "FASE"])
            .size()
            .reset_index(name="impactos")
        )
        fig = px.line(
            d_fase_anio,
            x="INCIDENT_YEAR",
            y="impactos",
            color="FASE",
            markers=True,
            title="Impactos por año en las 5 fases principales",
            labels={"INCIDENT_YEAR": "Año", "FASE": "Fase"},
        )

    elif vista_fase == "Top 15 aeronaves":
        base_av = (
            df_f[~df_f["AIRCRAFT"].fillna("").str.upper().str.contains("UNKNOWN")]
            if excluir_unknown
            else df_f.dropna(subset=["AIRCRAFT"])
        )
        top_av = base_av["AIRCRAFT"].value_counts().head(15).reset_index()
        top_av.columns = ["Aeronave", "Incidentes"]
        fig = px.bar(
            top_av,
            x="Incidentes",
            y="Aeronave",
            orientation="h",
            text="Incidentes",
            title="Top 15 aeronaves con más incidentes",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="Aeronave: %{y}<br>Incidentes: %{x:,}<extra></extra>")

    elif vista_fase == "Clase de aeronave":
        d_clase = df_f["CLASE_AV"].dropna().value_counts().reset_index()
        d_clase.columns = ["Clase", "Incidentes"]
        fig = px.pie(
            d_clase,
            names="Clase",
            values="Incidentes",
            title="Incidentes según clase de aeronave",
        )

    else:
        orden_masas = list(MASAS_AVION.values())
        d_masa = (
            df_f["MASA_AV"]
            .value_counts()
            .reindex(orden_masas)
            .fillna(0)
            .astype(int)
            .reset_index()
        )
        d_masa.columns = ["Masa de la aeronave", "Incidentes"]
        fig = px.bar(
            d_masa,
            x="Masa de la aeronave",
            y="Incidentes",
            text="Incidentes",
            title="Incidentes según tamaño de la aeronave",
        )
        fig.update_traces(hovertemplate="%{x}<br>Incidentes: %{y:,}<extra></extra>")

    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, use_container_width=True)

with tab_altura:
    vista_altura = st.segmented_control(
        "Elige el gráfico de altura",
        options=["Barras por rango (%)", "Línea % acumulado"],
        default="Barras por rango (%)",
        key="btn_altura",
    )

    h = df_f["HEIGHT"].dropna()
    if h.empty:
        st.info("No hay datos de altura en el filtro actual.")
    else:
        limites = [
            -1, 0, 10, 25, 50, 100, 200, 300, 500, 750, 1000,
            1500, 2000, 3000, 4000, 5000, 7500, 10000, 15000, 20000,
            max(float(h.max()), 20001.0),
        ]
        etiquetas = [
            "0 (suelo)", "1-10", "11-25", "26-50", "51-100", "101-200", "201-300",
            "301-500", "501-750", "751-1.000", "1.001-1.500", "1.501-2.000",
            "2.001-3.000", "3.001-4.000", "4.001-5.000", "5.001-7.500",
            "7.501-10.000", "10.001-15.000", "15.001-20.000", ">20.000",
        ]
        rangos = pd.cut(h, bins=limites, labels=etiquetas)
        tabla_h = rangos.value_counts().sort_index().to_frame("impactos")
        tabla_h["% del total"] = (tabla_h["impactos"] / tabla_h["impactos"].sum() * 100).round(2)
        tabla_h["% acumulado"] = tabla_h["% del total"].cumsum().round(1)
        d_h = tabla_h.reset_index()
        d_h.columns = ["Altura (pies)", "impactos", "% del total", "% acumulado"]

        if vista_altura == "Barras por rango (%)":
            fig = px.bar(
                d_h,
                x="Altura (pies)",
                y="impactos",
                text="% del total",
                hover_data=["impactos", "% del total", "% acumulado"],
                title="Impactos por rango de altura (texto = % del total)",
            ).update_xaxes(tickangle=-45)
        else:
            fig = px.line(
                d_h,
                x="Altura (pies)",
                y="% acumulado",
                markers=True,
                hover_data=["impactos", "% del total", "% acumulado"],
                title="Porcentaje acumulado de impactos según altura",
            ).update_xaxes(tickangle=-45).update_yaxes(range=[0, 101])

        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig, use_container_width=True)

with tab_partes:
    cols_str = ["STR_" + p for p in PARTES if ("STR_" + p) in df_f.columns]
    cols_dam = ["DAM_" + p for p in PARTES if ("DAM_" + p) in df_f.columns]
    nombres_ok = [PARTES[p] for p in PARTES if ("STR_" + p) in df_f.columns and ("DAM_" + p) in df_f.columns]

    if cols_str and cols_dam:
        tabla_partes = pd.DataFrame(
            {
                "Parte": nombres_ok,
                "Golpes": [df_f["STR_" + p].sum() for p in PARTES if ("STR_" + p) in df_f.columns],
                "Daños": [df_f["DAM_" + p].sum() for p in PARTES if ("DAM_" + p) in df_f.columns],
            }
        )
        tabla_partes["% golpes con daño"] = np.where(
            tabla_partes["Golpes"] > 0,
            (tabla_partes["Daños"] / tabla_partes["Golpes"] * 100).round(1),
            0.0,
        )
        tabla_partes = tabla_partes.sort_values("Daños", ascending=False)

        fig = px.bar(
            tabla_partes,
            x="Parte",
            y=["Golpes", "Daños"],
            barmode="group",
            hover_data=["% golpes con daño"],
            title="Partes del avión golpeadas vs. dañadas",
            labels={"value": "Cantidad", "variable": ""},
        ).update_xaxes(tickangle=-35)
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(tabla_partes, use_container_width=True, hide_index=True)
    else:
        st.info("No se encontraron columnas STR_* / DAM_* en el dataset.")

with tab_geo:
    vista_geo = st.segmented_control(
        "Elige el gráfico geográfico o de aeropuertos",
        options=[
            "Top 15 aeropuertos",
            "Mapa de aeropuertos (Top 300)",
            "Top 15 estados",
            "Evolución top 5 estados",
            "Región de la FAA",
            "En ruta por estado (Top 15)",
        ],
        default="Top 15 aeropuertos",
        key="btn_geo",
    )

    aero_base = df_f[df_f["AIRPORT"].notna()]
    if excluir_unknown:
        aero_base = aero_base[aero_base["AIRPORT"].astype(str).str.upper() != "UNKNOWN"]

    if vista_geo == "Top 15 aeropuertos":
        top_aero = aero_base["AIRPORT"].value_counts().head(15).reset_index()
        top_aero.columns = ["Aeropuerto", "Incidentes"]
        fig = px.bar(
            top_aero,
            x="Incidentes",
            y="Aeropuerto",
            orientation="h",
            text="Incidentes",
            title="Top 15 aeropuertos con más incidentes",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="Aeropuerto: %{y}<br>Incidentes: %{x:,}<extra></extra>")

    elif vista_geo == "Mapa de aeropuertos (Top 300)":
        if {"LATITUDE", "LONGITUDE"}.issubset(aero_base.columns):
            geo = aero_base[
                aero_base["LATITUDE"].between(-90, 90)
                & aero_base["LONGITUDE"].between(-180, 180)
            ]
            col_conteo = "INDEX_NR" if "INDEX_NR" in geo.columns else "AIRPORT"
            mapa = (
                geo.groupby("AIRPORT", as_index=False)
                .agg(
                    Incidentes=(col_conteo, "count"),
                    lat=("LATITUDE", "mean"),
                    lon=("LONGITUDE", "mean"),
                    Estado=("STATE", "first"),
                )
                .sort_values("Incidentes", ascending=False)
                .head(300)
            )
            fig = px.scatter_geo(
                mapa,
                lat="lat",
                lon="lon",
                size="Incidentes",
                color="Incidentes",
                hover_name="AIRPORT",
                hover_data={"Estado": True, "Incidentes": ":,", "lat": False, "lon": False},
                scope="usa",
                color_continuous_scale="Reds",
                size_max=35,
                title="Mapa de incidentes por aeropuerto (top 300)",
            )
        else:
            st.info("No se encontraron columnas LATITUDE y LONGITUDE.")
            fig = None

    elif vista_geo == "Top 15 estados":
        top_est = df_f["STATE"].dropna().value_counts().head(15).reset_index()
        top_est.columns = ["Estado", "Incidentes"]
        fig = px.bar(
            top_est,
            x="Estado",
            y="Incidentes",
            text="Incidentes",
            title="Top 15 estados con más incidentes",
        )
        fig.update_traces(hovertemplate="Estado: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    elif vista_geo == "Evolución top 5 estados":
        top5_est = df_f["STATE"].dropna().value_counts().head(5).index
        d_est_anio = (
            df_f[df_f["STATE"].isin(top5_est)]
            .groupby(["INCIDENT_YEAR", "STATE"])
            .size()
            .reset_index(name="Incidentes")
        )
        fig = px.line(
            d_est_anio,
            x="INCIDENT_YEAR",
            y="Incidentes",
            color="STATE",
            markers=True,
            title="Choques por año en los 5 estados principales",
            labels={"INCIDENT_YEAR": "Año", "STATE": "Estado"},
        )

    elif vista_geo == "Región de la FAA":
        d_reg = df_f["REGION_FAA"].dropna().value_counts().reset_index()
        d_reg.columns = ["Región FAA", "Incidentes"]
        fig = px.bar(
            d_reg,
            x="Región FAA",
            y="Incidentes",
            text="Incidentes",
            title="Incidentes por región de la FAA",
        )
        fig.update_traces(hovertemplate="Región: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    else:
        if "ENROUTE_STATE" in df_f.columns:
            d_ruta = df_f["ENROUTE_STATE"].dropna().value_counts().head(15).reset_index()
            d_ruta.columns = ["Estado", "Incidentes"]
            fig = px.bar(
                d_ruta,
                x="Estado",
                y="Incidentes",
                text="Incidentes",
                title="Estados con más incidentes en ruta",
            )
            fig.update_traces(hovertemplate="Estado en ruta: %{x}<br>Incidentes: %{y:,}<extra></extra>")
        else:
            st.info("No se encontró la columna ENROUTE_STATE.")
            fig = None

    if fig is not None:
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig, use_container_width=True)

with tab_aves:
    vista_aves = st.segmented_control(
        "Elige el gráfico de especies o tamaño de ave",
        options=[
            "Top 15 especies",
            "Evolución top 5 especies",
            "% con daño según tamaño de ave",
            "Especies que más daño causan (Top 10)",
        ],
        default="Top 15 especies",
        key="btn_aves",
    )

    base_aves = (
        df_f[~df_f["SPECIES"].fillna("").str.contains("Unknown", case=False)]
        if excluir_unknown
        else df_f.dropna(subset=["SPECIES"])
    )

    if vista_aves == "Top 15 especies":
        aves = base_aves["SPECIES"].value_counts().head(15).reset_index()
        aves.columns = ["Especie", "Incidentes"]
        fig = px.bar(
            aves,
            x="Incidentes",
            y="Especie",
            orientation="h",
            text="Incidentes",
            title="Top 15 especies con más incidentes",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="Especie: %{y}<br>Incidentes: %{x:,}<extra></extra>")

    elif vista_aves == "Evolución top 5 especies":
        top5_aves = base_aves["SPECIES"].value_counts().head(5).index
        d_aves_anio = (
            base_aves[base_aves["SPECIES"].isin(top5_aves)]
            .groupby(["INCIDENT_YEAR", "SPECIES"])
            .size()
            .reset_index(name="Incidentes")
        )
        fig = px.line(
            d_aves_anio,
            x="INCIDENT_YEAR",
            y="Incidentes",
            color="SPECIES",
            markers=True,
            title="Incidentes por año de las 5 especies principales",
            labels={"INCIDENT_YEAR": "Año", "SPECIES": "Especie"},
        )

    elif vista_aves == "% con daño según tamaño de ave":
        d_tam = (df_f.groupby("TAMANO_AVE")["CON_DANO"].mean() * 100).round(1).reset_index()
        d_tam.columns = ["Tamaño del ave", "% con daño"]
        fig = px.bar(
            d_tam,
            x="Tamaño del ave",
            y="% con daño",
            text="% con daño",
            title="Porcentaje de incidentes con daño según tamaño del ave",
        )
        fig.update_traces(hovertemplate="Tamaño: %{x}<br>% con daño: %{y}%<extra></extra>")

    else:
        aves_dano = (
            base_aves[base_aves["CON_DANO"]]["SPECIES"]
            .value_counts()
            .head(10)
            .reset_index()
        )
        aves_dano.columns = ["Especie", "Incidentes con daño"]
        fig = px.bar(
            aves_dano,
            x="Incidentes con daño",
            y="Especie",
            orientation="h",
            text="Incidentes con daño",
            title="Especies que más daño causan",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="Especie: %{y}<br>Incidentes con daño: %{x:,}<extra></extra>")

    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, use_container_width=True)

with tab_consec:
    vista_cons = st.segmented_control(
        "Elige el gráfico de consecuencias o gravedad",
        options=[
            "Consecuencias para el vuelo",
            "Nivel de daño (%)",
            "Incidentes graves por año",
            "Heridos y muertes por año",
        ],
        default="Consecuencias para el vuelo",
        key="btn_consec",
    )

    if vista_cons == "Consecuencias para el vuelo":
        efecto = df_f["EFFECT"].dropna().value_counts().reset_index()
        efecto.columns = ["Consecuencia", "Incidentes"]
        fig = px.bar(
            efecto,
            x="Incidentes",
            y="Consecuencia",
            orientation="h",
            text="Incidentes",
            title="Consecuencias de los incidentes para el vuelo",
        ).update_yaxes(autorange="reversed")
        fig.update_traces(hovertemplate="Consecuencia: %{y}<br>Incidentes: %{x:,}<extra></extra>")

    elif vista_cons == "Nivel de daño (%)":
        d_dano = df_f["DANO"].dropna().value_counts().reset_index()
        d_dano.columns = ["Nivel de daño", "Incidentes"]
        d_dano["%"] = (d_dano["Incidentes"] / d_dano["Incidentes"].sum() * 100).round(1)
        fig = px.bar(
            d_dano,
            x="Nivel de daño",
            y="Incidentes",
            text="%",
            hover_data=["%"],
            title="Nivel de daño en la aeronave (texto = % del total)",
        )
        fig.update_traces(
            hovertemplate="Nivel: %{x}<br>Incidentes: %{y:,}<br>% del total: %{customdata[0]}%<extra></extra>"
        )

    elif vista_cons == "Incidentes graves por año":
        graves = (
            df_f[df_f["DAMAGE_LEVEL"].isin(["S", "D"])]
            .groupby("INCIDENT_YEAR")
            .size()
            .reset_index(name="Incidentes graves")
        )
        fig = px.line(
            graves,
            x="INCIDENT_YEAR",
            y="Incidentes graves",
            markers=True,
            title="Incidentes con daño sustancial o destrucción por año",
            labels={"INCIDENT_YEAR": "Año"},
        )

    else:
        personas = (
            df_f.groupby("INCIDENT_YEAR")[["NR_INJURIES", "NR_FATALITIES"]]
            .sum()
            .reset_index()
        )
        personas.columns = ["Año", "Heridos", "Muertes"]
        fig = px.line(
            personas,
            x="Año",
            y=["Heridos", "Muertes"],
            markers=True,
            title="Personas heridas y fallecidas por año",
            labels={"value": "Personas", "variable": ""},
        )

    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, use_container_width=True)

with tab_clima:
    vista_clima = st.segmented_control(
        "Elige el gráfico climático",
        options=[
            "Nubosidad",
            "Precipitación",
            "% con daño según nubosidad",
        ],
        default="Nubosidad",
        key="btn_clima",
    )

    if vista_clima == "Nubosidad":
        d_cielo = df_f["WEATHER"].dropna().value_counts().reset_index()
        d_cielo.columns = ["Cielo", "Incidentes"]
        fig = px.bar(
            d_cielo,
            x="Cielo",
            y="Incidentes",
            text="Incidentes",
            title="Incidentes según nubosidad",
        )
        fig.update_traces(hovertemplate="Cielo: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    elif vista_clima == "Precipitación":
        precip = df_f["PRECIPITATION"].dropna().str.split(",").explode().str.strip()
        precip = precip.map(PRECIP_ES).fillna(precip)
        d_precip = precip.value_counts().reset_index()
        d_precip.columns = ["Precipitación", "Incidentes"]
        fig = px.bar(
            d_precip,
            x="Precipitación",
            y="Incidentes",
            text="Incidentes",
            title="Incidentes según precipitación",
        )
        fig.update_traces(hovertemplate="Precipitación: %{x}<br>Incidentes: %{y:,}<extra></extra>")

    else:
        d_dano_cielo = (df_f.groupby("WEATHER")["CON_DANO"].mean() * 100).round(1).reset_index()
        d_dano_cielo.columns = ["Cielo", "% con daño"]
        fig = px.bar(
            d_dano_cielo,
            x="Cielo",
            y="% con daño",
            text="% con daño",
            title="Porcentaje de incidentes con daño según nubosidad",
        )
        fig.update_traces(hovertemplate="Cielo: %{x}<br>% con daño: %{y}%<extra></extra>")

    fig.update_layout(hovermode="closest")
    st.plotly_chart(fig, use_container_width=True)


with st.expander("Ver tabla de datos filtrados y descargar CSV"):
    st.dataframe(df_f.head(500), use_container_width=True)
    csv_bytes = df_f.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Descargar subconjunto filtrado (.csv)",
        data=csv_bytes,
        file_name="strike_reports_filtrado.csv",
        mime="text/csv",
    )