"""Gráficos del proyecto. Cada función guarda un PNG en graphs/ y devuelve la figura."""
import json
from pathlib import Path

import folium
import matplotlib.pyplot as plt
import seaborn as sns

RAIZ = Path(__file__).resolve().parents[1]
GRAFICOS = RAIZ / "graphs"

AZUL = "#1428A0"      # azul Samsung: serie principal / valores altos
CELESTE = "#00A9E0"   # acento
GRIS = "#9AA0A6"      # elementos de contexto
TEXTO = "#333333"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 200,
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#BBBBBB",
    "axes.labelcolor": TEXTO,
    "xtick.color": TEXTO,
    "ytick.color": TEXTO,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.titlelocation": "left",
})


def _guardar(fig, nombre):
    GRAFICOS.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(GRAFICOS / nombre, bbox_inches="tight", facecolor="white")
    return fig


def serie_trimestral_nacional(tabla_trimestral):
    total = tabla_trimestral.sum(axis=0)
    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(range(len(total)), total.values, color=AZUL, linewidth=2)
    ax.fill_between(range(len(total)), total.values, color=AZUL, alpha=0.08)
    etiquetas = [t if t.endswith("Q1") else "" for t in total.index]
    ax.set_xticks(range(len(total)), [e[:4] for e in etiquetas])
    pico = total.idxmax()
    ax.annotate(f"Máximo: {total.max():,} ({pico})", xy=(list(total.index).index(pico), total.max()),
                xytext=(-330, -60), textcoords="offset points", color=TEXTO,
                arrowprops=dict(arrowstyle="-", color=GRIS))
    ax.set_title("Homicidios intencionales por trimestre en Ecuador, 2014-2025")
    ax.set_ylabel("Víctimas por trimestre")
    ax.grid(axis="y", color="#EEEEEE")
    return _guardar(fig, "01_serie_trimestral_nacional.png")


def ranking_tasa_provincias(tasas, anio):
    sub = tasas[tasas["anio"] == anio].sort_values("tasa_homicidios")
    nacional = sub["homicidios"].sum() / sub["poblacion"].sum() * 100_000
    colores = [AZUL if v > nacional else GRIS for v in sub["tasa_homicidios"]]
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.barh(sub["provincia"], sub["tasa_homicidios"], color=colores, height=0.7)
    ax.axvline(nacional, color=CELESTE, linestyle="--", linewidth=1.5)
    ax.text(nacional + 2, 1, f"Promedio nacional: {nacional:.1f}", color=TEXTO, fontsize=9)
    for y, v in enumerate(sub["tasa_homicidios"]):
        ax.text(v + 1, y, f"{v:.1f}", va="center", fontsize=8, color=TEXTO)
    ax.set_title(f"Tasa de homicidios por 100 000 habitantes, {anio}")
    ax.set_xlabel("Homicidios por 100 000 habitantes (azul = sobre el promedio nacional)")
    ax.margins(y=0.01)
    return _guardar(fig, "02_tasa_homicidios_provincias.png")


def boxplot_trimestral(tabla_trimestral, n=10):
    orden = tabla_trimestral.mean(axis=1).sort_values(ascending=False).index[:n]
    datos = tabla_trimestral.loc[orden].T.melt(var_name="provincia", value_name="homicidios")
    fig, ax = plt.subplots(figsize=(11, 4.8))
    sns.boxplot(data=datos, x="provincia", y="homicidios", color="#C9D0F0",
                linecolor=AZUL, fliersize=3, ax=ax)
    ax.set_title(f"Dispersión de homicidios trimestrales: las {n} provincias con mayor media (2014-2025)")
    ax.set_xlabel("")
    ax.set_ylabel("Homicidios por trimestre")
    ax.tick_params(axis="x", rotation=30)
    for etiqueta in ax.get_xticklabels():
        etiqueta.set_ha("right")
    return _guardar(fig, "03_boxplot_trimestral.png")


def heatmap_horas(distribucion, desde, casos=None, minimo=300):
    """Si se pasan los casos por provincia, solo se grafican las que tienen al menos `minimo`
    homicidios: en provincias con pocos casos una sola víctima cambia mucho el porcentaje."""
    if casos is not None:
        distribucion = distribucion.loc[casos[casos >= minimo].index.intersection(distribucion.index)]
    orden = distribucion.idxmax(axis=1).sort_values().index
    fig, ax = plt.subplots(figsize=(13, 6))
    sns.heatmap(distribucion.loc[orden], cmap="Blues", ax=ax, linewidths=0.4, linecolor="white",
                cbar_kws={"label": "% de los homicidios de la provincia"})
    titulo = f"¿A qué hora ocurren los homicidios? % por hora del día ({desde}-2025)"
    if casos is not None:
        titulo += f"\nProvincias con {minimo} casos o más"
    ax.set_title(titulo)
    ax.set_xlabel("Hora del día")
    ax.set_ylabel("")
    return _guardar(fig, "04_heatmap_provincia_hora.png")


def franjas_nacional(df, desde):
    from src.analisis import FRANJAS, franja

    sub = df[(df["anio"] >= desde)].dropna(subset=["hora"])
    pct = sub["hora"].astype(int).map(franja).value_counts(normalize=True).reindex(list(FRANJAS)) * 100
    colores = [AZUL if v == pct.max() else (CELESTE if v == pct.min() else GRIS) for v in pct]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    barras = ax.bar(pct.index, pct.values, color=colores, width=0.6)
    ax.bar_label(barras, fmt="%.1f %%", color=TEXTO)
    ax.set_title(f"Homicidios por franja horaria, Ecuador {desde}-2025")
    ax.set_ylabel("% del total")
    ax.set_ylim(0, pct.max() * 1.18)
    return _guardar(fig, "05_franjas_horarias_nacional.png")


def tasa_robos_provincias(tasas_robos, anio):
    sub = tasas_robos["Total robos"].sort_values()
    mediana = sub.median()
    colores = [AZUL if v > mediana else GRIS for v in sub]
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.barh(sub.index, sub.values, color=colores, height=0.7)
    for y, v in enumerate(sub.values):
        ax.text(v + 3, y, f"{v:.0f}", va="center", fontsize=8, color=TEXTO)
    ax.set_title(f"Denuncias de robo por 100 000 habitantes, {anio}")
    ax.set_xlabel("Robos a personas, domicilios, unidades económicas, carros, motos y autopartes\n(azul = sobre la mediana de las provincias)")
    ax.margins(y=0.01)
    return _guardar(fig, "09_tasa_robos_provincias.png")


def indice_barras(indice):
    sub = indice.sort_values("IIP")
    paleta = {"Muy alta": AZUL, "Alta": "#4A63C9", "Moderada": "#9DB0E8", "Más segura": CELESTE}
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.barh(sub.index, sub["IIP"], color=[paleta[n] for n in sub["nivel"]], height=0.7)
    for y, (v, n) in enumerate(zip(sub["IIP"], sub["nivel"])):
        ax.text(v + 1, y, f"{v:.0f}  {n}", va="center", fontsize=8, color=TEXTO)
    ax.set_xlim(0, 110)
    ax.set_title("Índice de Inseguridad Provincial (0 = menor, 100 = mayor)")
    ax.set_xlabel("IIP: homicidios 40 %, robos 20 %, armas 15 %, desaparecidos por delito 15 %, microtráfico 10 %")
    ax.margins(y=0.01)
    return _guardar(fig, "06_indice_inseguridad_provincial.png")


def ranking_cantones_barras(ranking, anio, n=15):
    sub = ranking.head(n).iloc[::-1]
    etiquetas = sub["canton"] + " (" + sub["provincia"] + ")"
    fig, ax = plt.subplots(figsize=(9, 6.5))
    ax.barh(etiquetas, sub["tasa_homicidios"], color=AZUL, height=0.7)
    for y, v in enumerate(sub["tasa_homicidios"]):
        ax.text(v + 1, y, f"{v:.0f}", va="center", fontsize=8, color=TEXTO)
    ax.set_title(f"Los {n} cantones con mayor tasa de homicidios, {anio}")
    ax.set_xlabel("Homicidios por 100 000 habitantes (cantones con 50 000 habitantes o más)")
    ax.margins(y=0.01)
    return _guardar(fig, "07_ranking_cantones.png")


def mapa_indice(indice, franjas, ruta_geojson):
    """Mapa interactivo (HTML) con el índice y la franja horaria más segura de cada provincia."""
    with open(ruta_geojson, encoding="utf-8") as f:
        geo = json.load(f)
    for feat in geo["features"]:
        prov = feat["properties"]["provincia"]
        feat["properties"]["IIP"] = float(indice.loc[prov, "IIP"])
        feat["properties"]["nivel"] = str(indice.loc[prov, "nivel"])
        feat["properties"]["puesto"] = int(indice.loc[prov, "puesto"])
        segura = franjas["franja_mas_segura"].get(prov, "sin datos suficientes")
        riesgosa = franjas["franja_mas_riesgosa"].get(prov, "sin datos suficientes")
        feat["properties"]["franja_segura"] = segura
        feat["properties"]["franja_riesgosa"] = riesgosa

    # Fondo gris claro de Esri: funciona al abrir el HTML desde el disco (file://).
    # Los mosaicos de OpenStreetMap responden 403 sin cabecera Referer, y los de CARTO piden API key.
    mapa = folium.Map(
        location=[-1.6, -78.5], zoom_start=7,
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
    )
    datos = indice.reset_index()[["provincia", "IIP"]]
    folium.Choropleth(
        geo_data=geo, data=datos, columns=["provincia", "IIP"], key_on="feature.properties.provincia",
        fill_color="Blues", fill_opacity=0.8, line_opacity=0.5, line_color="white",
        legend_name="Índice de Inseguridad Provincial (0-100)",
    ).add_to(mapa)
    folium.GeoJson(
        geo, style_function=lambda _: {"fillOpacity": 0, "weight": 0},
        tooltip=folium.GeoJsonTooltip(
            fields=["provincia", "puesto", "IIP", "nivel", "franja_segura", "franja_riesgosa"],
            aliases=["Provincia", "Puesto (1 = más insegura)", "Índice", "Nivel",
                     "Franja más segura", "Franja más riesgosa"],
        ),
    ).add_to(mapa)
    GRAFICOS.mkdir(exist_ok=True)
    mapa.save(GRAFICOS / "mapa_indice_inseguridad.html")
    return mapa
