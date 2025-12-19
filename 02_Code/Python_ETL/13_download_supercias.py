# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 13_download_supercias.py
# Objetivo: DESCARGA AUTOMATIZADA DE DATOS SUPERCIAS
# ---------------------------------------------------------
import os
import requests
import time

# 1. Configuración de Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")

# Aseguramos que la carpeta exista
os.makedirs(RAW_PATH, exist_ok=True)

print(f"--- INICIANDO PROTOCOLO DE DESCARGA SUPERCIAS ---")
print(f"    Destino: {RAW_PATH}")

# 2. Diccionario de URLs (El mapa del tesoro)
# Clave: Nombre del archivo final | Valor: URL de origen
files_to_download = {
    "supercias_compania.csv": "https://appscvsmovil.supercias.gob.ec/ranking/recursos/bi_compania.csv",
    "supercias_ranking.csv":  "https://appscvsmovil.supercias.gob.ec/ranking/recursos/bi_ranking.csv",
    "supercias_ciiu.csv":     "https://appscvsmovil.supercias.gob.ec/ranking/recursos/bi_ciiu.csv"
}

# 3. Motor de Descarga (Con manejo de chunks para archivos grandes)
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

for filename, url in files_to_download.items():
    save_path = os.path.join(RAW_PATH, filename)
    
    print(f"\n[>] Descargando: {filename}...")
    print(f"    URL: {url}")
    
    try:
        # Stream=True permite bajar archivos gigantes sin saturar la RAM
        start_time = time.time()
        response = requests.get(url, headers=headers, stream=True)
        
        if response.status_code == 200:
            total_size = 0
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        total_size += len(chunk)
            
            duration = time.time() - start_time
            size_mb = total_size / (1024 * 1024)
            print(f"    ✅ ÉXITO. Guardado ({size_mb:.2f} MB) en {duration:.2f} segundos.")
        else:
            print(f"    ❌ ERROR HTTP: {response.status_code}")
            
    except Exception as e:
        print(f"    ❌ FALLO CRÍTICO: {e}")

print("\n--- OPERACIÓN COMPLETADA ---")
print("Verifica tu carpeta 01_Data/Raw.")