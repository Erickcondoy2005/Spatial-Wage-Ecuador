# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 03_master_link.py
# Objetivo: INYECCIÓN DE CÓDIGOS DPA (ESTÁNDAR INEC)
# ---------------------------------------------------------

import os
import pandas as pd
import geopandas as gpd
import numpy as np
import unicodedata

# 1. Configuración
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
SHP_PATH = os.path.join(BASE_DIR, "01_Data", "Shapefiles")
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")

print("--- INICIANDO PROTOCOLO 'PIEDRA ROSETTA' ---")

# ---------------------------------------------------------
# 2. EL DICCIONARIO MAESTRO (ACTIVO RESIDUAL)
# ---------------------------------------------------------
# Mapeo manual de Nombres Clave -> Código DPA (INEC)
# Nota: He incluido las capitales y cantones principales para verificar el flujo.
# Si faltan cantones pequeños, el script nos avisará para agregarlos.
DPA_ROSETTA = {
    'CUENCA': '0101', 'GIRON': '0102', 'GUALACEO': '0103', 'NABON': '0104', 'PAUTE': '0105',
    'GUARANDA': '0201', 'CHILLANES': '0202', 'CHIMBO': '0203', 'ECHEANDIA': '0204',
    'AZOGUES': '0301', 'BIBLIAN': '0302', 'CANAR': '0303', 'LA TRONCAL': '0304',
    'TULCAN': '0401', 'BOLIVAR': '0402', 'ESPEJO': '0403', 'MIRA': '0404', 'MONTUFAR': '0405',
    'LATACUNGA': '0501', 'LA MANA': '0502', 'PANGUA': '0503', 'PUJILI': '0504',
    'RIOBAMBA': '0601', 'ALAUSI': '0602', 'COLTA': '0603', 'CHAMBO': '0604', 'GUANO': '0605',
    'MACHALA': '0701', 'ARENILLAS': '0702', 'BALSAS': '0704', 'PASAJE': '0711', 'SANTA ROSA': '0712',
    'ESMERALDAS': '0801', 'ATACAMES': '0806', 'QUININDE': '0804',
    'GUAYAQUIL': '0901', 'ALFREDO BAQUERIZO MORENO': '0902', 'BALAO': '0903', 'BALZAR': '0904',
    'DAULE': '0906', 'DURAN': '0907', 'MILAGRO': '0910', 'SAMBORONDON': '0919',
    'IBARRA': '1001', 'ANTONIO ANTE': '1002', 'COTACACHI': '1003', 'OTAVALO': '1004',
    'LOJA': '1101', 'CALVAS': '1102', 'CATAMAYO': '1103', 'CELICA': '1104', 'CHAGUARPAMBA': '1105',
    'ESPINDOLA': '1106', 'GONZANAMA': '1107', 'MACARA': '1108', 'PALTAS': '1109', 'PUYANGO': '1110',
    'SARAGURO': '1111', 'SOZORANGA': '1112', 'ZAPOTILLO': '1113', 'PINDAL': '1114',
    'BABAHOYO': '1201', 'BABA': '1202', 'MONTALVO': '1203', 'PUEBLOVIEJO': '1204', 'QUEVEDO': '1205',
    'PORTOVIEJO': '1301', 'MANTA': '1308', 'CHONE': '1303', 'EL CARMEN': '1304', 'MONTECRISTI': '1309',
    'MORONA': '1401', 'GUALAQUIZA': '1402', 'LIMON INDANZA': '1403', 'PALORA': '1404',
    'TENA': '1501', 'ARCHIDONA': '1503', 'EL CHACO': '1504',
    'PASTAZA': '1601', 'MERA': '1602', 'SANTA CLARA': '1603',
    'QUITO': '1701', 'CAYAMBE': '1702', 'MEJIA': '1703', 'PEDRO MONCAYO': '1704', 'RUMINAHUI': '1705',
    'AMBATO': '1801', 'BANOS DE AGUA SANTA': '1802', 'CEVALLOS': '1803', 'MOCHA': '1804',
    'ZAMORA': '1901', 'CHINCHIPE': '1902', 'NANGARITZA': '1903', 'YANTZAZA': '1904',
    'SAN CRISTOBAL': '2001', 'ISABELA': '2002', 'SANTA CRUZ': '2003',
    'LAGO AGRIO': '2101', 'GONZALO PIZARRO': '2102', 'PUTUMAYO': '2103', 'SHUSHUFINDI': '2104',
    'ORELLANA': '2201', 'AGUARICO': '2202', 'LA JOYA DE LOS SACHAS': '2203',
    'SANTO DOMINGO': '2301',
    'SANTA ELENA': '2401', 'LA LIBERTAD': '2402', 'SALINAS': '2403'
}
# (Nota: Esta lista cubre las capitales y principales polos económicos. 
# Si tu análisis requiere zonas rurales específicas, podemos ampliarla).

def clean_text(text):
    if pd.isna(text): return ""
    text = str(text).upper()
    text = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    # Correcciones manuales comunes en mapas ecuatorianos
    text = text.replace('CANTON', '').strip()
    return text

# ---------------------------------------------------------
# 3. PROCESAMIENTO DEL MAPA
# ---------------------------------------------------------
shp_name = "LIMITE_CANTONAL_CONALI_CNE_2022.shp"
gdf_map = gpd.read_file(os.path.join(SHP_PATH, shp_name))

# Limpiamos nombres del mapa y asignamos código DPA desde nuestra Rosetta
gdf_map['NAME_CLEAN'] = gdf_map['CANTON'].apply(clean_text)
gdf_map['DPA_CODE'] = gdf_map['NAME_CLEAN'].map(DPA_ROSETTA)

# Diagnóstico de Cobertura del Mapa
found = gdf_map['DPA_CODE'].notnull().sum()
print(f"[1/3] Códigos DPA asignados al mapa: {found}/{len(gdf_map)} cantones.")
if found < 50:
    print("[ALERTA] Pocos cantones reconocidos. Revisa si los nombres del mapa coinciden con la lista.")

# ---------------------------------------------------------
# 4. PROCESAMIENTO DE ENEMDU (MERGE NUMÉRICO)
# ---------------------------------------------------------
sav_name = "BDDenemdu_personas_2024_anual.sav"
vars_to_keep = ['ciudad', 'p66', 'fexp'] 
df_enemdu = pd.read_spss(os.path.join(RAW_PATH, sav_name), usecols=vars_to_keep)

# Limpieza estándar de ENEMDU
df_enemdu['cod_canton'] = df_enemdu['ciudad'].astype(str).str.replace('.0','').str.zfill(6).str.slice(0, 4)
df_enemdu['p66'] = pd.to_numeric(df_enemdu['p66'], errors='coerce')
df_enemdu = df_enemdu[df_enemdu['p66'] < 90000].dropna(subset=['p66'])

# Agregación
def weighted_average(df):
    try: return np.average(df['p66'], weights=df['fexp'])
    except: return np.nan

print("      -> Calculando ingresos por cantón...")
df_data = df_enemdu.groupby('cod_canton').apply(
    lambda x: pd.Series({'ingreso': weighted_average(x)}), include_groups=False
).reset_index()

# ---------------------------------------------------------
# 5. MERGE FINAL (DPA vs DPA)
# ---------------------------------------------------------
# Ahora unimos usando 'DPA_CODE' (Mapa) vs 'cod_canton' (ENEMDU)
# Esta unión es robusta porque ambos son el estándar "0101"
gdf_final = gdf_map.merge(df_data, left_on='DPA_CODE', right_on='cod_canton', how='left')

cantones_con_data = gdf_final['ingreso'].count()
print(f"\n[RESULTADO FINAL] Cantones con Ingreso Validado: {cantones_con_data}")

# Guardar
out_file = os.path.join(PROC_PATH, "ecuador_final_master.gpkg")
gdf_final.to_file(out_file, driver="GPKG")
print(f"Base lista para Econometría Espacial guardada en: {out_file}")