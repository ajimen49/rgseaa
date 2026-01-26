import pandas as pd
import requests
from io import BytesIO
import json
import hashlib
import numpy as np

url = "https://www.aesan.gob.es/AECOSAN/docs/documentos/seguridad_alimentaria/registro/251201_Industrias_RGSEAA.xlsx"

print("Descargando Excel desde:", url)
resp = requests.get(url)
if resp.status_code != 200:
    raise Exception(f"No se pudo descargar el Excel. Código HTTP: {resp.status_code}")

excel_data = BytesIO(resp.content)

hash_excel = hashlib.md5(resp.content).hexdigest()
print("Hash del Excel descargado:", hash_excel)

cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]
df = pd.read_excel(excel_data, header=1, usecols=cols)

df.columns = ["rgseaa", "razon_social", "domicilio", "provincia", "ccaa", "actividad"]

# ✅ Normalize rgseaa as string keys
df["rgseaa"] = df["rgseaa"].astype(str).str.strip().str.upper()

# ✅ Replace ALL NaN (numpy NaN) with None (valid JSON null)
df = df.replace({np.nan: None})

# ✅ Optional: strip spaces in string fields
for col in ["razon_social", "domicilio", "provincia", "ccaa", "actividad"]:
    df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

import math

data_json = df.set_index("rgseaa").to_dict(orient="index")

# ✅ Remove any float NaN/Inf that slipped through
def json_safe(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v

data_json = {
    k: {field: json_safe(value) for field, value in row.items()}
    for k, row in data_json.items()
}

with open("docs/data.json", "w", encoding="utf-8") as f:
    json.dump(data_json, f, ensure_ascii=False, indent=2, allow_nan=False)

print(f"data.json generado correctamente! Filas procesadas: {len(df)}")
