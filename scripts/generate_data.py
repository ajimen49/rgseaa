import pandas as pd
import requests
from io import BytesIO
import json
from bs4 import BeautifulSoup

# URL de la página donde siempre se publica el Excel
pagina = "https://www.aesan.gob.es/AECOSAN/registro/industrias.aspx"

# Descargar página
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

# Asegurarnos que la URL es absoluta
if not excel_url.startswith("http"):
    excel_url = "https://www.aesan.gob.es" + excel_url

print("Descargando Excel:", excel_url)

# Descargar Excel
resp = requests.get(excel_url)
excel_data = BytesIO(resp.content)

# Columnas que necesitamos
cols = ["N_RGSEAA", "Razon_Social", "Domicilio_industrial", "Provincia", "CCAA", "Clave_Descripcion"]
df = pd.read_excel(excel_data, usecols=cols)

# Renombrar columnas
df.columns = ["rgseaa", "razon_social", "domicilio", "provincia", "ccaa", "actividad"]

# Convertir a dict
data_json = df.set_index("rgseaa").to_dict(orient="index")

# Guardar JSON
with open("docs/data.json", "w", encoding="utf-8") as f:
    json.dump(data_json, f, ensure_ascii=False, indent=2)

print("data.json generado correctamente! Filas procesadas:", len(df))
