"""Catálogo de provincias del Ecuador (códigos DPA del INEC) y normalización de nombres.

Cada fuente escribe las provincias de forma distinta ("STO DGO DE LOS TSÁCHILAS",
"Santo Domingo De Los Tsáchilas", "Sto Dgo De Los Tsáchilas"...). Para unir las
fuentes usamos siempre el código de provincia de dos dígitos.
"""
import unicodedata

PROVINCIAS = {
    "01": "Azuay",
    "02": "Bolívar",
    "03": "Cañar",
    "04": "Carchi",
    "05": "Cotopaxi",
    "06": "Chimborazo",
    "07": "El Oro",
    "08": "Esmeraldas",
    "09": "Guayas",
    "10": "Imbabura",
    "11": "Loja",
    "12": "Los Ríos",
    "13": "Manabí",
    "14": "Morona Santiago",
    "15": "Napo",
    "16": "Pastaza",
    "17": "Pichincha",
    "18": "Tungurahua",
    "19": "Zamora Chinchipe",
    "20": "Galápagos",
    "21": "Sucumbíos",
    "22": "Orellana",
    "23": "Santo Domingo de los Tsáchilas",
    "24": "Santa Elena",
}

# Variantes abreviadas que aparecen en las bases del Ministerio del Interior y OECO
_ALIAS = {
    "STO DGO DE LOS TSACHILAS": "23",
    "SANTO DOMINGO": "23",
}


def _normalizar(texto):
    """Mayúsculas, sin tildes y sin espacios repetidos."""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.upper().split())


_POR_NOMBRE = {_normalizar(nombre): codigo for codigo, nombre in PROVINCIAS.items()}
_POR_NOMBRE.update(_ALIAS)


def codigo_provincia(nombre):
    """Devuelve el código de dos dígitos de una provincia, o None si no se reconoce."""
    return _POR_NOMBRE.get(_normalizar(nombre))
