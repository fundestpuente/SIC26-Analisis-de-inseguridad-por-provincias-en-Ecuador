"""Funciones de limpieza, estadística descriptiva e índice de inseguridad.

Todas las funciones reciben y devuelven DataFrames de pandas para que el
notebook principal (main.ipynb) quede corto y legible.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from src.provincias import PROVINCIAS, codigo_provincia

RAIZ = Path(__file__).resolve().parents[1]
PROCESADOS = RAIZ / "data" / "processed"

FRANJAS = {
    "Madrugada (00-05)": range(0, 6),
    "Mañana (06-11)": range(6, 12),
    "Tarde (12-17)": range(12, 18),
    "Noche (18-23)": range(18, 24),
}

# Pesos del Índice de Inseguridad Provincial (IIP). Son una decisión del equipo,
# no un resultado estadístico: los homicidios pesan más porque son el delito más
# grave y el mejor registrado. La función indice_inseguridad() permite cambiarlos.
PESOS_IIP = {
    "tasa_homicidios": 0.40,
    "tasa_robos": 0.20,
    "tasa_armas": 0.15,
    "tasa_desap_violencia": 0.15,
    "tasa_microtrafico": 0.10,
}

RUTA_ROBOS = RAIZ / "data" / "raw" / "inec_tabulados_seguridad_2014_feb2026.xlsx"


# ----------------------------------------------------------------------------
# Limpieza
# ----------------------------------------------------------------------------

def _hora_a_entero(serie):
    """'14:35:00' -> 14. Los valores 'SIN_DATO' quedan como NaN."""
    return pd.to_numeric(serie.astype(str).str[:2], errors="coerce").astype("Int64")


def _coordenada(serie):
    """'-80,44389' (coma decimal) -> -80.44389."""
    return pd.to_numeric(serie.astype(str).str.replace(",", ".", regex=False), errors="coerce")


def limpiar_homicidios(df):
    """Limpia la base de homicidios intencionales del Ministerio del Interior.

    Devuelve la base limpia y un diccionario con lo que se cambió.
    """
    registro = {"registros_originales": len(df)}

    limpio = df.drop_duplicates().copy()
    registro["duplicados_eliminados"] = registro["registros_originales"] - len(limpio)

    limpio["codigo_provincia"] = limpio["codigo_provincia"].astype(int).astype(str).str.zfill(2)
    limpio["codigo_canton"] = limpio["codigo_canton"].astype(int).astype(str).str.zfill(4)
    limpio["provincia"] = limpio["codigo_provincia"].map(PROVINCIAS)
    limpio["canton"] = limpio["canton"].str.title()

    limpio["fecha_infraccion"] = pd.to_datetime(limpio["fecha_infraccion"])
    limpio["anio"] = limpio["fecha_infraccion"].dt.year
    limpio["mes"] = limpio["fecha_infraccion"].dt.month
    limpio["trimestre"] = limpio["fecha_infraccion"].dt.to_period("Q").astype(str)
    limpio["hora"] = _hora_a_entero(limpio["hora_infraccion"])
    registro["sin_hora"] = int(limpio["hora"].isna().sum())

    limpio["latitud"] = _coordenada(limpio["coordenada_y"])
    limpio["longitud"] = _coordenada(limpio["coordenada_x"])

    # "PUBLICO" y "PÚBLICO" son la misma categoría
    limpio["tipo_lugar"] = limpio["tipo_lugar"].replace({"PUBLICO": "PÚBLICO"})

    registro["registros_finales"] = len(limpio)
    return limpio, registro


# ----------------------------------------------------------------------------
# Estadística descriptiva trimestral
# ----------------------------------------------------------------------------

def serie_trimestral(df):
    """Tabla provincia x trimestre con el número de homicidios (0 si no hubo)."""
    tabla = pd.crosstab(df["provincia"], df["trimestre"])
    return tabla.reindex(sorted(PROVINCIAS.values()), fill_value=0)


def estadisticas_trimestrales(tabla):
    """Media, mediana, moda, varianza, desviación estándar y coeficiente de variación
    de los homicidios trimestrales de cada provincia."""
    estad = pd.DataFrame({
        "media": tabla.mean(axis=1),
        "mediana": tabla.median(axis=1),
        "moda": tabla.mode(axis=1)[0],
        "varianza": tabla.var(axis=1),
        "desv_estandar": tabla.std(axis=1),
        "minimo": tabla.min(axis=1),
        "maximo": tabla.max(axis=1),
    })
    estad["coef_variacion_%"] = estad["desv_estandar"] / estad["media"] * 100
    return estad.sort_values("media", ascending=False).round(2)


# ----------------------------------------------------------------------------
# Tasas por 100 000 habitantes
# ----------------------------------------------------------------------------

def cargar_poblacion():
    pob_prov = pd.read_csv(PROCESADOS / "poblacion_provincia_anio.csv", dtype={"codigo_provincia": str})
    pob_canton = pd.read_csv(PROCESADOS / "poblacion_canton_anio.csv", dtype={"codigo_canton": str})
    return pob_prov, pob_canton


def tasas_provincia_anio(df, pob_prov):
    """Homicidios y tasa por 100 000 habitantes por provincia y año."""
    conteo = df.groupby(["codigo_provincia", "anio"]).size().rename("homicidios").reset_index()
    base = pob_prov.merge(conteo, on=["codigo_provincia", "anio"], how="left").fillna({"homicidios": 0})
    base = base[base["anio"].isin(df["anio"].unique())]
    base["provincia"] = base["codigo_provincia"].map(PROVINCIAS)
    base["tasa_homicidios"] = base["homicidios"] / base["poblacion"] * 100_000
    return base


def ranking_cantones(df, pob_canton, anio, poblacion_minima=50_000):
    """Cantones ordenados por tasa de homicidios en un año.

    Se excluyen los cantones pequeños porque un solo caso dispara su tasa.
    """
    sub = df[df["anio"] == anio]
    conteo = sub.groupby(["codigo_canton", "canton", "provincia"]).size().rename("homicidios").reset_index()
    pob = pob_canton[pob_canton["anio"] == anio]
    tabla = conteo.merge(pob, on="codigo_canton")
    tabla = tabla[tabla["poblacion"] >= poblacion_minima]
    tabla["tasa_homicidios"] = (tabla["homicidios"] / tabla["poblacion"] * 100_000).round(1)
    return tabla.sort_values("tasa_homicidios", ascending=False).reset_index(drop=True)


# ----------------------------------------------------------------------------
# Horas del día
# ----------------------------------------------------------------------------

def franja(hora):
    for nombre, horas in FRANJAS.items():
        if hora in horas:
            return nombre
    return np.nan


def distribucion_horaria(df, desde=None):
    """Porcentaje de homicidios de cada provincia en cada hora (filas suman 100)."""
    sub = df.dropna(subset=["hora"])
    if desde is not None:
        sub = sub[sub["anio"] >= desde]
    tabla = pd.crosstab(sub["provincia"], sub["hora"].astype(int), normalize="index") * 100
    return tabla.round(2)


def franjas_por_provincia(df, desde=None):
    """Porcentaje de homicidios por franja horaria, con la franja más y menos riesgosa."""
    sub = df.dropna(subset=["hora"]).copy()
    if desde is not None:
        sub = sub[sub["anio"] >= desde]
    sub["franja"] = sub["hora"].astype(int).map(franja)
    tabla = pd.crosstab(sub["provincia"], sub["franja"], normalize="index") * 100
    tabla = tabla[list(FRANJAS)].round(1)
    tabla["franja_mas_riesgosa"] = tabla[list(FRANJAS)].idxmax(axis=1)
    tabla["franja_mas_segura"] = tabla[list(FRANJAS)].idxmin(axis=1)
    tabla["casos"] = sub["provincia"].value_counts()
    return tabla


def horas_mas_seguras(df, desde=None, n=3):
    """Las n horas con menos homicidios y las n con más, por provincia."""
    dist = distribucion_horaria(df, desde)
    filas = []
    for provincia, fila in dist.iterrows():
        orden = fila.sort_values()
        filas.append({
            "provincia": provincia,
            "horas_mas_seguras": ", ".join(f"{h:02d}h" for h in orden.index[:n]),
            "horas_mas_peligrosas": ", ".join(f"{h:02d}h" for h in orden.index[::-1][:n]),
        })
    return pd.DataFrame(filas).set_index("provincia")


# ----------------------------------------------------------------------------
# Robos (denuncias de delitos de mayor incidencia)
# ----------------------------------------------------------------------------

def cargar_robos(ruta=RUTA_ROBOS):
    """Denuncias mensuales de robo por provincia y tipo (2014 - feb. 2026).

    Fuente: Comisión Especial de Estadística de Seguridad, Justicia, Crimen y
    Transparencia (INEC, Ministerio del Interior, Fiscalía), hoja 5.denuncias_prov.
    """
    crudo = pd.read_excel(ruta, sheet_name="5.denuncias_prov", header=None)
    fila = crudo.index[crudo[1] == "Provincia"][0]
    fechas = [f for f in crudo.iloc[fila, 3:] if pd.notna(f)]
    cuerpo = crudo.iloc[fila + 1:, 1:3 + len(fechas)].copy()
    cuerpo.columns = ["provincia_origen", "tipo_robo"] + list(pd.to_datetime(fechas))
    cuerpo["provincia_origen"] = cuerpo["provincia_origen"].ffill()  # la provincia solo aparece en la 1.ª fila
    cuerpo = cuerpo.dropna(subset=["tipo_robo"])
    cuerpo = cuerpo[cuerpo["provincia_origen"] != "Nacional"]

    largo = cuerpo.melt(id_vars=["provincia_origen", "tipo_robo"], var_name="fecha", value_name="denuncias")
    largo["denuncias"] = pd.to_numeric(largo["denuncias"], errors="coerce").fillna(0).astype(int)
    largo["fecha"] = pd.to_datetime(largo["fecha"])
    largo["anio"] = largo["fecha"].dt.year
    largo["codigo_provincia"] = largo["provincia_origen"].map(codigo_provincia)
    largo["provincia"] = largo["codigo_provincia"].map(PROVINCIAS)
    largo["tipo_robo"] = largo["tipo_robo"].str.strip()
    return largo[["codigo_provincia", "provincia", "tipo_robo", "fecha", "anio", "denuncias"]]


def tasas_robos(robos, pob_prov, anio):
    """Denuncias de robo por 100 000 habitantes en un año, por provincia y tipo."""
    sub = robos[robos["anio"] == anio]
    tabla = sub.pivot_table(index="codigo_provincia", columns="tipo_robo", values="denuncias", aggfunc="sum")
    tabla["Total robos"] = tabla.sum(axis=1)
    pob = pob_prov[pob_prov["anio"] == anio].set_index("codigo_provincia")["poblacion"]
    tasas = tabla.div(pob, axis=0) * 100_000
    tasas.index = tasas.index.map(PROVINCIAS)
    tasas.index.name = "provincia"
    return tasas.sort_values("Total robos", ascending=False).round(1)


# ----------------------------------------------------------------------------
# Índice de Inseguridad Provincial (IIP)
# ----------------------------------------------------------------------------

def _ultimo_anio(tabla, columna):
    anio = int(tabla.dropna(subset=[columna])["anio"].max())
    return tabla[tabla["anio"] == anio], anio


def componentes_indice(tasas_hom, pob_prov, robos=None):
    """Tasa por 100 000 habitantes de cada componente, en el último año disponible de cada fuente."""
    leer = lambda nombre: pd.read_csv(PROCESADOS / nombre, dtype={"codigo_provincia": str})
    armas = leer("oeco_armas_provincia_anio.csv")
    desap = leer("oeco_desaparecidos_provincia_anio.csv")
    micro = leer("oeco_microtrafico_provincia_anio.csv")
    if robos is None:
        robos = cargar_robos()
    robos_anio = robos.groupby(["codigo_provincia", "anio"], as_index=False)["denuncias"].sum()

    anios = {}
    hom, anios["homicidios"] = _ultimo_anio(tasas_hom, "homicidios")
    piezas = [hom.set_index("codigo_provincia")[["tasa_homicidios"]]]
    for nombre, tabla, columna in [
        ("robos", robos_anio, "denuncias"),
        ("armas", armas, "armas_fuego"),
        ("desap_violencia", desap, "desap_violencia"),
        ("microtrafico", micro, "casos_microtrafico"),
    ]:
        # Solo años completos: 2026 todavía no termina
        tabla = tabla.assign(**{columna: pd.to_numeric(tabla[columna], errors="coerce")})
        tabla = tabla[tabla["anio"] <= anios["homicidios"]]
        ult, anios[nombre] = _ultimo_anio(tabla, columna)
        ult = ult.merge(pob_prov, on=["codigo_provincia", "anio"])
        ult[f"tasa_{nombre}"] = ult[columna] / ult["poblacion"] * 100_000
        piezas.append(ult.set_index("codigo_provincia")[[f"tasa_{nombre}"]])

    comp = pd.concat(piezas, axis=1).fillna(0)
    comp.index = comp.index.map(PROVINCIAS)
    comp.index.name = "provincia"
    return comp.round(2), anios


def indice_inseguridad(componentes, pesos=PESOS_IIP):
    """Normaliza cada tasa a 0-100 (mín-máx) y calcula el promedio ponderado.

    0 = la provincia con el valor más bajo, 100 = la más alta. El resultado es un
    ranking relativo entre provincias, no una probabilidad de ser víctima.
    """
    norm = (componentes - componentes.min()) / (componentes.max() - componentes.min()) * 100
    iip = sum(norm[col] * peso for col, peso in pesos.items()) / sum(pesos.values())
    tabla = norm.add_prefix("norm_").round(1)
    tabla["IIP"] = iip.round(1)
    tabla["nivel"] = pd.cut(
        tabla["IIP"], bins=[-0.1, 15, 30, 50, 100.1],
        labels=["Más segura", "Moderada", "Alta", "Muy alta"],
    )
    tabla = tabla.sort_values("IIP", ascending=False)
    tabla.insert(0, "puesto", range(1, len(tabla) + 1))
    return tabla


def sensibilidad_pesos(componentes):
    """Compara el ranking con pesos del equipo vs. pesos iguales (correlación de Spearman)."""
    con_pesos = indice_inseguridad(componentes)["IIP"]
    iguales = indice_inseguridad(componentes, {c: 1 for c in PESOS_IIP})["IIP"]
    solo_hom = componentes["tasa_homicidios"]
    return pd.Series({
        "pesos_equipo_vs_pesos_iguales": con_pesos.corr(iguales.reindex(con_pesos.index), method="spearman"),
        "pesos_equipo_vs_solo_homicidios": con_pesos.corr(solo_hom.reindex(con_pesos.index), method="spearman"),
    }).round(3)
