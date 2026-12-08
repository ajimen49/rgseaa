import hashlib
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from io import BytesIO
from urllib.parse import urljoin

import numpy as np
import pandas as pd
import requests

# Página de datos abiertos de la AESAN donde se publican los listados
PAGE_URL = "https://www.aesan.gob.es/AECOSAN/web/seguridad_alimentaria/subseccion/Registro_general_sanitario.htm"
# Último enlace conocido, por si la página cambia y no se encuentra ninguno
FALLBACK_URL = "https://www.aesan.gob.es/AECOSAN/docs/documentos/seguridad_alimentaria/registro/251201_Industrias_RGSEAA.xlsx"
OUTPUT = "docs/data.json"
# Antes de cambiarlo, el script funcionaba sin cabeceras propias (User-Agent de requests).
# Se prueba primero así y, si falla, con un User-Agent de navegador.
HEADER_SETS = [None, {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}]
ATTEMPTS = 3


def request_with_retries(method, url, timeout, **kw):
    """GET/HEAD con reintentos y espera creciente; prueba con distintas cabeceras."""
    last = None
    for attempt in range(1, ATTEMPTS + 1):
        for headers in HEADER_SETS:
            try:
                r = requests.request(method, url, headers=headers, timeout=timeout, **kw)
                if r.status_code < 500:
                    return r
                last = f"HTTP {r.status_code}"
            except requests.RequestException as e:
                last = str(e)
            print(f"  intento {attempt}/{ATTEMPTS} fallido para {method} {url}: {last}")
        if attempt < ATTEMPTS:
            time.sleep(30 * attempt)
    raise Exception(f"No se pudo acceder a {url}: {last}")


def find_candidate_urls(html, base_url):
    """Devuelve las URLs de los Excel de industrias que aparecen en la página."""
    hrefs = re.findall(r'href=["\']([^"\']+\.xlsx)["\']', html, flags=re.I)
    urls = []
    for h in hrefs:
        if "industrias" in h.lower():
            u = urljoin(base_url, h.replace("&amp;", "&"))
            if u not in urls:
                urls.append(u)
    return urls


def date_from_name(url):
    """Fecha por el prefijo AAMMDD del nombre (p. ej. 260401_Industrias...)."""
    m = re.search(r"/(\d{2})(\d{2})(\d{2})_", url)
    if not m:
        return None
    try:
        return datetime(2000 + int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def last_modified(url):
    try:
        r = requests.head(url, headers=HEADER_SETS[0], allow_redirects=True, timeout=30)
        if r.ok and r.headers.get("Last-Modified"):
            return parsedate_to_datetime(r.headers["Last-Modified"]).replace(tzinfo=None)
    except Exception as e:
        print(f"  (sin Last-Modified para {url}: {e})")
    return None


def pick_latest(urls):
    """Elige el más reciente: por Last-Modified y, si no hay, por la fecha del nombre."""
    scored = []
    for u in urls:
        d = last_modified(u) or date_from_name(u) or datetime.min
        print(f"  candidato: {u}  ->  {d}")
        scored.append((d, u))
    scored.sort()
    return scored[-1][1]


def find_latest_url():
    try:
        r = request_with_retries("GET", PAGE_URL, timeout=45)
        r.raise_for_status()
        urls = find_candidate_urls(r.text, PAGE_URL)
        if urls:
            return pick_latest(urls)
        print("No se encontraron enlaces a Excel en la página; uso el enlace de respaldo.")
    except Exception as e:
        print(f"No se pudo leer la página de la AESAN ({e}); uso el enlace de respaldo.")
    return FALLBACK_URL


def json_safe(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v


def main():
    url = find_latest_url()
    print("Descargando Excel desde:", url)
    resp = request_with_retries("GET", url, timeout=300)
    if resp.status_code != 200:
        raise Exception(f"No se pudo descargar el Excel. Código HTTP: {resp.status_code}")

    print("Hash del Excel descargado:", hashlib.md5(resp.content).hexdigest())

    cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]
    df = pd.read_excel(BytesIO(resp.content), header=1, usecols=cols)
    df.columns = ["rgseaa", "razon_social", "domicilio", "provincia", "ccaa", "actividad"]

    df["rgseaa"] = df["rgseaa"].astype(str).str.strip().str.upper()
    df = df.replace({np.nan: None})
    for col in ["razon_social", "domicilio", "provincia", "ccaa", "actividad"]:
        df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    data_json = df.set_index("rgseaa").to_dict(orient="index")
    data_json = {
        k: {field: json_safe(value) for field, value in row.items()}
        for k, row in data_json.items()
    }

    # Seguridad: no sustituir los datos si el nuevo archivo parece incompleto
    if os.path.exists(OUTPUT):
        try:
            with open(OUTPUT, encoding="utf-8") as f:
                old_count = len(json.load(f))
        except Exception:
            old_count = 0
        if old_count and len(data_json) < old_count * 0.8:
            print(f"ERROR: el nuevo archivo tiene {len(data_json)} filas y el actual {old_count}. No se actualiza.")
            sys.exit(1)

    # JSON compacto (sin indentación) para que la web cargue mucho más rápido
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(data_json, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)

    print(f"data.json generado correctamente! Filas procesadas: {len(df)}")


if __name__ == "__main__":
    main()
