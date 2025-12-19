# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 09_etl_production.py
# Objetivo: GENERACIÓN FINAL DE BASE STATA (104 CANTONES)
# ---------------------------------------------------------
import os
import pandas as pd
import geopandas as gpd
import numpy as np

# 1. Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")
STATA_DIR = os.path.join(PROC_PATH, "Stata_Ready")

sav_name = "BDDenemdu_personas_2024_anual.sav"
map_name = "ecuador_final_master.gpkg"

print("--- INICIANDO PRODUCCIÓN DE DATOS (FASE FINAL) ---")

# ---------------------------------------------------------
# 2. LECTURA DUAL (LA TÉCNICA QUE FUNCIONÓ)
# ---------------------------------------------------------
target_file = os.path.join(RAW_PATH, sav_name)

print("[1/4] Leyendo Microdatos...")
# A. Leemos Códigos (Para la llave geográfica)
df_codes = pd.read_spss(target_file, usecols=['ciudad'], convert_categoricals=False)

# B. Leemos Etiquetas (Para las variables sociales)
vars_social = ['fexp', 'p66', 'p03', 'p02', 'p10a', 'rama1', 'condact']
df_labels = pd.read_spss(target_file, usecols=vars_social, convert_categoricals=True)

# C. Fusión Segura
df = pd.concat([df_codes, df_labels], axis=1)

# ---------------------------------------------------------
# 3. INGENIERÍA DE VARIABLES
# ---------------------------------------------------------
print("[2/4] Calculando Indicadores...")

# LLAVE GEOGRÁFICA (Estandarizada)
df['cod_canton'] = df['ciudad'].fillna(0).astype(int).astype(str).str.zfill(6).str.slice(0, 4)

# Y: INGRESO (Limpieza de ceros y outliers)
df['p66'] = pd.to_numeric(df['p66'], errors='coerce')
df['y_ingreso'] = np.where(df['p66'] > 10000, np.nan, df['p66'])

# X1: EDAD
df['x_edad'] = pd.to_numeric(df['p03'], errors='coerce')

# X2: MUJER (Dummy)
df['d_mujer'] = df['p02'].astype(str).str.contains('Mujer|2', case=False, regex=True).astype(int)

# X3: EDUCACIÓN SUPERIOR (Dummy)
# Usamos un regex amplio para capturar todo lo post-secundaria
df['d_superior'] = df['p10a'].astype(str).str.contains('Superior|Univers|Post|Maestr|Doctor|Tecnolog', case=False, regex=True).astype(int)

# X4: AGRICULTURA (Dummy)
df['d_agri'] = df['rama1'].astype(str).str.contains('Agri|Cultivo|Ganad', case=False, regex=True).astype(int)

# X5: DESEMPLEO (Dummy)
df['d_desemp'] = df['condact'].astype(str).str.contains('Desemp', case=False, regex=True).astype(int)

# ---------------------------------------------------------
# 4. AGREGACIÓN CANTONAL
# ---------------------------------------------------------
print("      -> Colapsando a nivel cantonal...")

def w_avg(df, values, weights):
    d = df[values]
    w = df[weights]
    mask = ~np.isnan(d) & ~np.isnan(w) # Máscara de seguridad
    if mask.sum() == 0: return 0 # Si no hay datos, devolvemos 0 en lugar de NaN para no perder el cantón
    try:
        return np.average(d[mask], weights=w[mask])
    except:
        return 0

df_canton = df.groupby('cod_canton').apply(
    lambda x: pd.Series({
        'y_ingreso': w_avg(x, 'y_ingreso', 'fexp'),
        'x_edad': w_avg(x, 'x_edad', 'fexp'),
        'x_mujer': w_avg(x, 'd_mujer', 'fexp'),
        'x_superior': w_avg(x, 'd_superior', 'fexp'),
        'x_agri': w_avg(x, 'd_agri', 'fexp'),
        'x_desemp': w_avg(x, 'd_desemp', 'fexp')
    }), include_groups=False
).reset_index()

# ---------------------------------------------------------
# 5. MERGE Y EXPORTACIÓN
# ---------------------------------------------------------
print("[3/4] Uniendo con Mapa Maestro...")
gdf_map = gpd.read_file(os.path.join(PROC_PATH, map_name))

# Usamos INNER JOIN para quedarnos solo con los 104 que SÍ tienen datos
# Esto elimina automáticamente los vacíos del mapa
gdf_final = gdf_map.merge(df_canton, left_on='DPA_CODE', right_on='cod_canton', how='inner')

print(f"[RESULTADO] Cantones Finales: {len(gdf_final)} (Esperamos ~104)")

# Exportación a Stata
print("[4/4] Generando archivos SHP + DTA...")
os.makedirs(STATA_DIR, exist_ok=True)

# Selección de variables
vars_export = ['y_ingreso', 'x_edad', 'x_mujer', 'x_superior', 'x_agri', 'x_desemp']
gdf_stata = gdf_final[['DPA_CODE', 'NAME_CLEAN', 'geometry'] + vars_export].copy()

# Crear ID Stata
gdf_stata['ID_STATA'] = range(1, len(gdf_stata)+1)

out_shp = os.path.join(STATA_DIR, "ecuador_multivar.shp")
gdf_stata.to_file(out_shp)

print(f"✅ LISTO. Archivo guardado en: {out_shp}")
print("   -> Ahora corre el script de Stata '02_spatial_model_full.do'")