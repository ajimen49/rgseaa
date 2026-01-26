import pandas as pd
import requests
from io import BytesIO
import json
import hashlib

# ===========================
# 1️⃣ URL fija del Excel AESAN
# Actualiza esta URL cuando publiquen una nueva versión
# ===========================
url = "https://www.aesan.gob.es/AECOSAN/docs/documentos/seguridad_alimentaria/registro/251201_Industrias_RGSEAA.xlsx"

# ===========================
# 2️⃣ Descargar el Excel
# ===========================
print("Descargando Excel desde:", url)
resp = requests.get(url)
if resp.status_code != 200:
    raise Exception(f"No se pudo descargar el Excel. Código HTTP: {resp.status_code}")

excel_data = BytesIO(resp.content)

# Mostrar hash del Excel para depuración
hash_excel = hashlib.md5(resp.content).hexdigest()
print("Hash del Excel descargado:", hash_excel)

# ===========================
# 3️⃣ Leer solo las columnas necesarias
# header=1 → fila 2 como encabezado, fila 1 = imágenes o info extra
# ===========================
cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]

df = pd.read_excel(excel_data, header=1, usecols=cols)

# Renombrar columnas para JSON
df.columns = ["rgseaa", "razon_social", "domicilio", "provincia", "ccaa", "actividad"]

# ===========================
# 4️⃣ Convertir a dict y guardar JSON
# ===========================
data_json = df.set_index("rgseaa").to_dict(orient="index")

with open("docs/data.json", "w", encoding="utf-8") as f:
    json.dump(data_json, f, ensure_ascii=False, indent=2)

print(f"data.json generado correctamente! Filas procesadas: {len(df)}")
