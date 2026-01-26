import pandas as pd
import requests
from io import BytesIO
import json

# URL del Excel AESAN (última versión conocida)
url = "https://www.aesan.gob.es/AECOSAN/docs/documentos/seguridad_alimentaria/registro/251201_Industrias_RGSEAA.xlsx"

# Descargar el Excel
resp = requests.get(url)
excel_data = BytesIO(resp.content)

# Leer solo las columnas necesarias
cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]
df = pd.read_excel(excel_data, usecols=cols)

# Renombrar columnas para JSON
df.columns = ["rgseaa", "razon_social", "domicilio", "provincia", "ccaa", "actividad"]

# Convertir a dict con RGSEAA como clave
data_json = df.set_index("rgseaa").to_dict(orient="index")

# Guardar JSON en docs/data.json
with open("docs/data.json", "w", encoding="utf-8") as f:
    json.dump(data_json, f, ensure_ascii=False, indent=2)

print("data.json generado correctamente! Filas procesadas:", len(df))
