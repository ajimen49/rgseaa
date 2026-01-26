import pandas as pd
import requests
from io import BytesIO
import json
from bs4 import BeautifulSoup
import hashlib

# ===========================
# 1️⃣ Detectar la última versión del Excel AESAN
# ===========================

pagina = "https://www.aesan.gob.es/AECOSAN/registro/industrias.aspx"

# Descargar la página
resp = requests.get(pagina)
soup = BeautifulSoup(resp.text, "html.parser")

# Buscar el primer enlace que contenga "Industrias_RGSEAA" y termine en .xlsx
excel_url = None
for link in soup.find_all("a", href=True):
    href = link['href']
    if "Industrias_RGSEAA" in href and href.endswith(".xlsx"):
        excel_url = href
        break

if excel_url is None:
    raise Exception("No se encontró el Excel RGSEAA en la página AESAN.")

# Asegurarnos de que la URL sea absoluta
if not excel_url.startswith("http"):
    excel_url = "https://www.aesan.gob.es" + excel_url

print("Excel detectado:", excel_url)

# ===========================
# 2️⃣ Descargar el Excel
# ===========================

resp = requests.get(excel_url)
excel_data = BytesIO(resp.content)

# Mostrar hash del Excel para depuración
hash_excel = hashlib.md5(resp.content).hexdigest()
print("Hash Excel descargado:", hash_excel)

# ===========================
# 3️⃣ Leer solo las columnas necesarias
# ===========================

cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]

# header=1 → pandas usa la fila 2 como encabezado (fila 1 = index 0)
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
