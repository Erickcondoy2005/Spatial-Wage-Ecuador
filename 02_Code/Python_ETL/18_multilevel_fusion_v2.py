# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 18_multilevel_fusion_v2.py
# Objetivo: FUSIÓN MULTINIVEL V2 (USANDO CÓDIGOS CIIU)
# ---------------------------------------------------------
import os
import pandas as pd
import numpy as np
import pyreadstat

# 1. Configuración
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")
STATA_PATH = os.path.join(BASE_DIR, "01_Data", "Processed", "Stata_Ready")

# Archivos
file_enemdu = os.path.join(RAW_PATH, "BDDenemdu_personas_2024_anual.sav")
file_oracle_sup = os.path.join(PROC_PATH, "supercias_master_2024.csv")
file_oracle_inec = os.path.join(PROC_PATH, "inec_reem_aggregated.csv")

print("--- INICIANDO FUSIÓN MULTINIVEL V2 (ESTRATEGIA CÓDIGO CIIU) ---")

# ---------------------------------------------------------
# PASO 1: RECONSTRUIR EL CONTEXTO (NIVEL 2)
# ---------------------------------------------------------
print("[1/4] Cargando Contexto Provincial...")
df_sup = pd.read_csv(file_oracle_sup, low_memory=False)
df_inec = pd.read_csv(file_oracle_inec, dtype={'cod_canton': str})

prov_map = {
    'AZUAY': '01', 'BOLIVAR': '02', 'CAÑAR': '03', 'CARCHI': '04', 
    'COTOPAXI': '05', 'CHIMBORAZO': '06', 'EL ORO': '07', 'ESMERALDAS': '08', 
    'GUAYAS': '09', 'IMBABURA': '10', 'LOJA': '11', 'LOS RIOS': '12', 
    'MANABI': '13', 'MORONA SANTIAGO': '14', 'NAPO': '15', 'PASTAZA': '16', 
    'PICHINCHA': '17', 'TUNGURAHUA': '18', 'ZAMORA CHINCHIPE': '19', 
    'GALAPAGOS': '20', 'SUCUMBIOS': '21', 'ORELLANA': '22', 
    'SANTO DOMINGO': '23', 'SANTA ELENA': '24'
}

# Preparar Supercias
df_sup['cod_geo'] = df_sup['provincia'].astype(str).str.upper().str.strip().map(prov_map)
df_sup['sector_letra'] = df_sup['ciiu_n1'].astype(str).str[0]

sup_agg = df_sup.groupby(['cod_geo', 'sector_letra']).agg(
    context_utilidad=('utilidad_neta', 'sum')
).reset_index()

# Preparar INEC
df_inec['cod_geo'] = df_inec['cod_canton'].str.slice(0, 2)
inec_agg = df_inec.groupby(['cod_geo', 'sector_letra']).agg(
    context_empleos=('total_empleos', 'sum'),
    context_masa_salarial=('masa_salarial', 'sum')
).reset_index()

# Base Contextual
df_context = pd.merge(sup_agg, inec_agg, on=['cod_geo', 'sector_letra'], how='outer').fillna(0)

# Score Contextual
def norm(x): return (x - x.min()) / (x.max() - x.min() + 1e-5)
df_context['context_score'] = (
    0.4 * norm(df_context['context_utilidad']) + 
    0.4 * norm(df_context['context_masa_salarial']) + 
    0.2 * norm(df_context['context_empleos'])
) * 100

print(f"      -> Matriz Contextual lista: {len(df_context)} combinaciones.")

# ---------------------------------------------------------
# PASO 2: PROCESAR INDIVIDUOS (DIAGNÓSTICO AUTOMÁTICO)
# ---------------------------------------------------------
print("[2/4] Leyendo ENEMDU...")

# Leemos un subset para identificar columnas rápido
try:
    df_personas, meta = pyreadstat.read_sav(file_enemdu)
    df_personas.columns = [c.lower() for c in df_personas.columns]
except Exception as e:
    print(f"❌ Error crítico leyendo SAV: {e}")
    exit()

# DIAGNÓSTICO DE VARIABLE RAMA DE ACTIVIDAD
# Usualmente es 'p41' (4 dígitos) o 'rama1'
col_rama = 'p41' if 'p41' in df_personas.columns else None
if not col_rama:
    col_rama = next((c for c in df_personas.columns if 'rama' in c), None)

print(f"      -> Variable de Actividad Económica detectada: '{col_rama}'")

# FILTROS BASE
# Mayores de 18 y con Ingreso > 0
df_work = df_personas[(df_personas['p03'] >= 18) & (df_personas['ingrl'] > 0)].copy()

# ---------------------------------------------------------
# PASO 3: MAPEO CIIU (LA CLAVE DEL ÉXITO)
# ---------------------------------------------------------
print("[3/4] Asignando Sectores vía Códigos CIIU...")

# Aseguramos que la rama sea string de 4 dígitos (ej: '6419')
df_work['rama_str'] = df_work[col_rama].astype(str).str.replace(r'\.0', '', regex=True).str.zfill(4)
# Extraemos los 2 primeros dígitos (División)
df_work['division'] = df_work['rama_str'].str.slice(0, 2)

# DICCIONARIO DE TRADUCCIÓN (CIIU Rev 4 -> Letra A, K, F...)
# Esto conecta al Trabajador con el Sector de la Supercias
def mapear_ciiu_a_letra(div_str):
    try:
        code = int(div_str)
        if 1 <= code <= 3: return 'A'    # Agricultura
        if 5 <= code <= 9: return 'B'    # Minas
        if 10 <= code <= 33: return 'C'  # Manufactura
        if 41 <= code <= 43: return 'F'  # Construcción (Civiles)
        if 45 <= code <= 47: return 'G'  # Comercio
        if 55 <= code <= 56: return 'I'  # Alojamiento (Turismo)
        if 64 <= code <= 66: return 'K'  # Financiero (Economistas)
        if 69 <= code <= 75: return 'M'  # Prof. Científicas (Consultores)
        if 86 <= code <= 88: return 'Q'  # Salud (Médicos)
        return 'OTHER'
    except:
        return 'OTHER'

df_work['sector_target'] = df_work['division'].apply(mapear_ciiu_a_letra)

# Filtramos solo los sectores que nos interesan
sectores_interes = ['A', 'F', 'I', 'K', 'M', 'Q']
df_final = df_work[df_work['sector_target'].isin(sectores_interes)].copy()

print(f"      -> Profesionales Clasificados: {len(df_final)}")
print(f"         Desglose: {df_final['sector_target'].value_counts().to_dict()}")

# ---------------------------------------------------------
# PASO 4: FUSIÓN Y EXPORTACIÓN
# ---------------------------------------------------------
print("[4/4] Fusionando Individuo + Contexto...")

# Llave geográfica persona
if 'prov' in df_final.columns:
    df_final['cod_geo'] = df_final['prov'].astype(str).str.replace(r'\.0', '', regex=True).str.zfill(2)
elif 'ciudad' in df_final.columns:
    df_final['cod_geo'] = df_final['ciudad'].astype(str).str.zfill(6).str.slice(0, 2)

# MERGE
df_multilevel = pd.merge(
    df_final,
    df_context,
    left_on=['cod_geo', 'sector_target'], 
    right_on=['cod_geo', 'sector_letra'],
    how='left'
)

# Exportación Stata
vars_export = {
    'cod_geo': 'region_id',
    'p02': 'sexo',
    'p03': 'edad',
    'p10a': 'nivel_edu', # Nivel educativo
    'ingrl': 'y_salario',
    'p06': 'estado_civil',
    'sector_target': 'sector_code',
    'context_score': 'm_score_oportunidad',
    'context_utilidad': 'm_utilidad_sector'
}

existing_cols = [c for c in vars_export.keys() if c in df_multilevel.columns]
df_stata = df_multilevel[existing_cols].rename(columns=vars_export)

# Llenar nulos del score con 0 (Si no cruzó, es que no hay empresas ahí)
df_stata['m_score_oportunidad'] = df_stata['m_score_oportunidad'].fillna(0)

out_dta = os.path.join(STATA_PATH, "BASE_ECONOMETRICA_MULTINIVEL_V2.dta")
df_stata.to_stata(out_dta, version=118, write_index=False)

print(f"\n✅ BASE FINAL GENERADA: {out_dta}")
print(f"    Filas totales: {len(df_stata)}")
print("    Ahora sí... ¡A STATA!")