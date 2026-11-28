import gzip
import os
import re

import pandas as pd

COLUMNAS = [
    "sexo", "tipo_de_emprendimiento", "idea_negocio", "barrio", "estrato",
    "comuna_ciudadano", "fecha_de_beneficio", "monto_del_credito",
    "línea_credito",
]
TEXTO = ["sexo", "tipo_de_emprendimiento", "idea_negocio", "barrio", "línea_credito"]
FALTANTES = {"", "nan", "n/a", "na", "none", "null", "-", "--", "s/d", "sin dato"}


def _leer(ruta):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with gzip.open(ruta, "rt", encoding=enc) as f:
                cabecera = f.readline()
            sep = ";" if cabecera.count(";") >= cabecera.count(",") else ","
            return pd.read_csv(
                ruta, sep=sep, encoding=enc, dtype=str, keep_default_na=False
            )
        except UnicodeDecodeError:
            continue
    raise ValueError("No se pudo leer el archivo")


def _a_entero(serie):
    # quita símbolos, la parte decimal (.00 / ,00) y los separadores de miles
    s = serie.str.replace(r"[^\d.,]", "", regex=True)
    s = s.str.replace(r"[.,]\d{1,2}$", "", regex=True)
    s = s.str.replace(r"[.,]", "", regex=True)
    return pd.to_numeric(s.replace("", pd.NA), errors="coerce").astype("Int64")


def _a_fecha(valor):
    if pd.isna(valor):
        return pd.NA
    v = valor.strip()
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", v)
    if m:
        a, mes, d = m.groups()
    else:
        m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", v)
        if m:
            d, mes, a = m.groups()
        else:
            f = pd.to_datetime(v, dayfirst=True, errors="coerce")
            return pd.NA if pd.isna(f) else f.strftime("%Y-%m-%d")
    f = pd.to_datetime(f"{a}-{mes}-{d}", errors="coerce")
    return pd.NA if pd.isna(f) else f.strftime("%Y-%m-%d")


def pregunta_01():
    """
    (aquí va el docstring original del enunciado)
    """
    df = _leer("data/solicitudes_de_credito.csv.gz")

    # encabezados: quita BOM/espacios, minúsculas, "_" interno
    df.columns = [
        c.replace("\ufeff", "").strip().lower().replace(" ", "_")
        for c in df.columns
    ]
    df = df.rename(columns={"linea_credito": "línea_credito"})

    # descarta el índice y deja solo las 9 columnas, en orden
    df = df[COLUMNAS].copy()

    # faltantes: celdas vacías y marcadores equivalentes -> NA
    for c in COLUMNAS:
        df[c] = df[c].str.strip()
        df[c] = df[c].mask(df[c].str.lower().isin(FALTANTES))

    # texto: minúsculas, "_" y "-" como espacio, espacios colapsados
    for c in TEXTO:
        df[c] = (
            df[c]
            .str.lower()
            .str.replace(r"[_\-]+", " ", regex=True)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

    # numéricos enteros
    df["estrato"] = _a_entero(df["estrato"])
    df["monto_del_credito"] = _a_entero(df["monto_del_credito"])

    # comuna: se conservan los faltantes; solo se quita un ".0" final
    df["comuna_ciudadano"] = df["comuna_ciudadano"].str.replace(
        r"\.0+$", "", regex=True
    )

    # fechas en AAAA-MM-DD
    df["fecha_de_beneficio"] = df["fecha_de_beneficio"].map(_a_fecha)

    # sin registros incompletos (excepto comuna) ni duplicados
    obligatorias = [c for c in COLUMNAS if c != "comuna_ciudadano"]
    df = df.dropna(subset=obligatorias)
    df = df.drop_duplicates()

    os.makedirs("submission", exist_ok=True)
    df.to_csv("submission/solicitudes_de_credito.csv", sep=";", index=False)