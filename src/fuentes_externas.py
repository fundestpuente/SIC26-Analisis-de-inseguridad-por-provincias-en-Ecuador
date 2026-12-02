"""Construye las tablas agregadas de fuentes complementarias (OECO, INEC, límites).

Las bases originales de OECO pesan entre 20 y 200 MB y la plataforma pide un
formulario antes de descargarlas, así que no se suben al repositorio. Este script
las agrega por provincia y año (y por hora, en el caso de armas) y guarda tablas
pequeñas en data/processed/, que son las que usa el notebook.

Uso (desde la raíz del repositorio):
    python -m src.fuentes_externas --origen "/ruta/a/carpeta/con/datos/crudos"

La carpeta de origen debe tener esta estructura:
    raw/oeco/manual_2026-11-27/armas_oeco.csv
    raw/oeco/manual_2026-11-27/desaparecidos_oeco.csv
    raw/oeco/manual_2026-11-27/incautaciones_oeco.csv
    interim/population_canton_year.csv   (INEC, proyecciones rev. 2024, por cantón)
    interim/cantons.gpkg                  (límites cantonales INEC, solo para el mapa)
"""
import argparse
from pathlib import Path

import pandas as pd

from src.provincias import PROVINCIAS, codigo_provincia

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "data" / "processed"


def _agregar_codigo(df, columna_nombre):
    df = df.copy()
    df["codigo_provincia"] = df[columna_nombre].map(codigo_provincia)
    sin_codigo = df.loc[df["codigo_provincia"].isna(), columna_nombre].value_counts()
    if len(sin_codigo):
        print(f"  registros sin provincia válida (se descartan): {sin_codigo.to_dict()}")
    return df.dropna(subset=["codigo_provincia"])


def armas(origen):
    """Armas de fuego aprehendidas, retenidas o incautadas por la Policía (OECO)."""
    df = pd.read_csv(
        origen / "raw/oeco/manual_2026-11-27/armas_oeco.csv",
        usecols=["subtipo_objeto_robado", "cantidad", "hora_evento", "nombre_provincia", "año"],
        low_memory=False,
    )
    df = df[df["subtipo_objeto_robado"] == "Arma de Fuego"]
    df = _agregar_codigo(df, "nombre_provincia")
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(1)
    df["hora"] = pd.to_numeric(df["hora_evento"].astype(str).str[:2], errors="coerce")

    por_anio = (
        df.groupby(["codigo_provincia", "año"], as_index=False)["cantidad"].sum()
        .rename(columns={"año": "anio", "cantidad": "armas_fuego"})
    )
    por_hora = (
        df.dropna(subset=["hora"]).astype({"hora": int})
        .groupby(["codigo_provincia", "hora"], as_index=False)["cantidad"].sum()
        .rename(columns={"cantidad": "armas_fuego"})
    )
    return por_anio, por_hora


def desaparecidos(origen):
    """Denuncias de personas desaparecidas por provincia del hecho (OECO)."""
    df = pd.read_csv(
        origen / "raw/oeco/manual_2026-11-27/desaparecidos_oeco.csv",
        usecols=["año_desaparición", "provincia", "motivacion_desaparicion_observada", "cantidad"],
        low_memory=False,
    )
    df = _agregar_codigo(df, "provincia")
    # "Relacionada con delito": la motivación observada menciona un delito violento
    # (delincuencia, asesinato, secuestro, robo con escopolamina, extorsión, bandas...).
    patron = ("Delincuencia|Asesinato|Homicidio|Femicidio|Sicariato|Secuestro|Robo|Extorsi"
              "|Grupos Delictivos|Pandillas|Trata De Personas|Tráfico Ilícito|Violencia Física"
              "|Violencia Sexual|Abuso Sexual|Violación")
    df["relacionada_violencia"] = df["motivacion_desaparicion_observada"].astype(str).str.contains(patron)
    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce").fillna(1)
    df["desap_violencia"] = df["cantidad"] * df["relacionada_violencia"]
    return (
        df.groupby(["codigo_provincia", "año_desaparición"], as_index=False)[["cantidad", "desap_violencia"]].sum()
        .rename(columns={"año_desaparición": "anio", "cantidad": "desaparecidos"})
    )


def microtrafico(origen):
    """Casos de incautación de droga para consumo interno (microtráfico), OECO 2019-2024."""
    df = pd.read_csv(origen / "raw/oeco/manual_2026-11-27/incautaciones_oeco.csv")
    df = df[df["ubicación"] == "Nacional"]
    df = _agregar_codigo(df, "territorio")
    return df.rename(columns={
        "año_incautación": "anio",
        "casos consumo interno": "casos_microtrafico",
    })[["codigo_provincia", "anio", "casos_microtrafico"]]


def poblacion(origen):
    """Población a mitad de año por cantón y provincia (INEC, proyecciones rev. 2024)."""
    df = pd.read_csv(origen / "interim/population_canton_year.csv", dtype={"dpa_canton": str})
    df = df.rename(columns={"dpa_canton": "codigo_canton", "year": "anio", "population": "poblacion"})
    df = df[df["anio"].between(2014, 2026)]
    df["codigo_provincia"] = df["codigo_canton"].str[:2]
    por_provincia = df.groupby(["codigo_provincia", "anio"], as_index=False)["poblacion"].sum()
    return df[["codigo_canton", "anio", "poblacion"]], por_provincia


def mapa_provincias(origen):
    """Une los cantones en provincias y simplifica la geometría para el mapa (~1 MB)."""
    import geopandas as gpd

    cantones = gpd.read_file(origen / "interim/cantons.gpkg")
    # El buffer de ida y vuelta (50 m) cierra las rendijas entre cantones vecinos al unirlos
    cantones["geometry"] = cantones.geometry.buffer(50)
    prov = cantones.dissolve(by="dpa_province", as_index=False)[["dpa_province", "geometry"]]
    prov["geometry"] = prov.geometry.buffer(-50)
    prov = prov.rename(columns={"dpa_province": "codigo_provincia"})
    prov["provincia"] = prov["codigo_provincia"].map(PROVINCIAS)
    prov["geometry"] = prov.geometry.simplify(1500)  # metros (EPSG:32717)
    prov.to_crs(4326).to_file(SALIDA / "provincias_ecuador.geojson", driver="GeoJSON", COORDINATE_PRECISION=4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", type=Path, required=True)
    parser.add_argument("--sin-mapa", action="store_true", help="no regenerar el GeoJSON (requiere geopandas)")
    args = parser.parse_args()
    SALIDA.mkdir(parents=True, exist_ok=True)

    print("Armas de fuego...")
    armas_anio, armas_hora = armas(args.origen)
    print("Personas desaparecidas...")
    desap = desaparecidos(args.origen)
    print("Microtráfico...")
    micro = microtrafico(args.origen)
    print("Población...")
    pob_canton, pob_prov = poblacion(args.origen)

    armas_anio.to_csv(SALIDA / "oeco_armas_provincia_anio.csv", index=False)
    armas_hora.to_csv(SALIDA / "oeco_armas_provincia_hora.csv", index=False)
    desap.to_csv(SALIDA / "oeco_desaparecidos_provincia_anio.csv", index=False)
    micro.to_csv(SALIDA / "oeco_microtrafico_provincia_anio.csv", index=False)
    pob_canton.to_csv(SALIDA / "poblacion_canton_anio.csv", index=False)
    pob_prov.to_csv(SALIDA / "poblacion_provincia_anio.csv", index=False)

    if not args.sin_mapa:
        print("Mapa de provincias...")
        mapa_provincias(args.origen)
    print(f"Listo: tablas guardadas en {SALIDA}")


if __name__ == "__main__":
    main()
