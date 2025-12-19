# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 16_oracle_geomarketing_v3.py
# Objetivo: ORÁCULO ROBUSTO (NIVEL PROVINCIAL)
# ---------------------------------------------------------
import os
import pandas as pd
import geopandas as gpd
import numpy as np

# 1. Configuración
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")

file_supercias = os.path.join(PROC_PATH, "supercias_master_2024.csv")
file_inec = os.path.join(PROC_PATH, "inec_reem_aggregated.csv")
file_mapa = os.path.join(PROC_PATH, "ecuador_final_master.gpkg")

print("--- INICIANDO SISTEMA ORÁCULO V3 (MODO PROVINCIAL) ---")

# 2. Carga
print("[1/5] Cargando bases de datos...")
df_sup = pd.read_csv(file_supercias, low_memory=False)
df_inec = pd.read_csv(file_inec, dtype={'cod_canton': str}) 
gdf_map = gpd.read_file(file_mapa)

# 3. Detección de Nivel Geográfico
print("[2/5] Configurando resolución geográfica...")
if 'canton' in df_sup.columns or 'ciudad' in df_sup.columns:
    NIVEL = 'CANTON'
    print("      -> Resolución detectada: CANTONAL (Óptima)")
else:
    NIVEL = 'PROVINCIA'
    print("      -> Resolución detectada: PROVINCIAL (Contingencia activada)")
    print("         (La base Supercias no tiene ciudad, usaremos Provincia)")

# 4. Homologación Geográfica (El Puente)
print(f"[3/5] Unificando geografías a nivel {NIVEL}...")

# Diccionario Maestro de Provincias (Nombre -> Código 01-24)
# Lo construimos a mano para asegurar precisión, ya que los mapas varían
prov_map = {
    'AZUAY': '01', 'BOLIVAR': '02', 'CAÑAR': '03', 'CARCHI': '04', 
    'COTOPAXI': '05', 'CHIMBORAZO': '06', 'EL ORO': '07', 'ESMERALDAS': '08', 
    'GUAYAS': '09', 'IMBABURA': '10', 'LOJA': '11', 'LOS RIOS': '12', 
    'MANABI': '13', 'MORONA SANTIAGO': '14', 'NAPO': '15', 'PASTAZA': '16', 
    'PICHINCHA': '17', 'TUNGURAHUA': '18', 'ZAMORA CHINCHIPE': '19', 'GALAPAGOS': '20', 
    'SUCUMBIOS': '21', 'ORELLANA': '22', 'SANTO DOMINGO': '23', 'SANTA ELENA': '24'
}

# A. Preparar SUPERCIAS
if NIVEL == 'PROVINCIA':
    # Estandarizamos nombre provincia
    col_prov = 'provincia' # Confirmado en tu lista
    df_sup['geo_key'] = df_sup[col_prov].astype(str).str.upper().str.strip()
    # Mapeamos a código '01', '09'...
    df_sup['cod_geo'] = df_sup['geo_key'].map(prov_map)
    
    # Reporte de cobertura
    found = df_sup['cod_geo'].notna().sum()
    print(f"      -> Empresas Supercias ubicadas: {found} de {len(df_sup)}")

# B. Preparar INEC (Agrupar Cantones -> Provincias)
# El INEC tiene '0101', '0901'. Extraemos los 2 primeros dígitos.
df_inec['cod_prov'] = df_inec['cod_canton'].str.slice(0, 2)

if NIVEL == 'PROVINCIA':
    # Agrupamos INEC para subir el nivel
    df_inec_agg = df_inec.groupby(['cod_prov', 'sector_letra']).agg(
        num_establecimientos=('num_establecimientos', 'sum'),
        total_empleos=('total_empleos', 'sum'),
        masa_salarial=('masa_salarial', 'sum')
    ).reset_index()
    
    # Renombramos para el merge
    df_inec_agg.rename(columns={'cod_prov': 'cod_geo'}, inplace=True)
else:
    df_inec_agg = df_inec.rename(columns={'cod_canton': 'cod_geo'})

# 5. Agregación de Capital (Supercias)
print("[4/5] Sumando capital empresarial...")
col_ciiu_sup = 'ciiu_n1' # Confirmado
df_sup['sector_letra'] = df_sup[col_ciiu_sup].astype(str).str[0]

# Variables financieras
col_util = 'utilidad_neta' # Confirmado
col_activo = 'activos'     # Confirmado ('activos' en tu lista, no activo_total)

df_sup_agg = df_sup.groupby(['cod_geo', 'sector_letra']).agg(
    utilidad_neta=(col_util, 'sum'), 
    activos_totales=(col_activo, 'sum')
).reset_index()

# 6. FUSIÓN FINAL (EL ORÁCULO)
print("[5/5] Encendiendo Motor de Consultas...")
df_oracle = pd.merge(
    df_sup_agg, df_inec_agg, 
    on=['cod_geo', 'sector_letra'], 
    how='outer'
)

# Limpieza y Nombres
cols_num = ['utilidad_neta', 'activos_totales', 'num_establecimientos', 'total_empleos', 'masa_salarial']
df_oracle[cols_num] = df_oracle[cols_num].fillna(0)

# Invertimos el mapa para poner nombres bonitos (01 -> AZUAY)
code_to_name = {v: k for k, v in prov_map.items()}
df_oracle['nombre_geo'] = df_oracle['cod_geo'].map(code_to_name)

# ---------------------------------------------------------
# MOTOR DE CONSULTA
# ---------------------------------------------------------
def consultar(profesion, sectores, top_n=5):
    print(f"\n🔮 CONSULTA: ¿Dónde debe ir un {profesion.upper()}?")
    
    # Filtro Sectorial
    data = df_oracle[df_oracle['sector_letra'].isin(sectores)].copy()
    
    if len(data) == 0: return

    # Agrupar (por si hay múltiples letras de sector)
    resumen = data.groupby(['cod_geo', 'nombre_geo']).agg({
        'utilidad_neta': 'sum',
        'total_empleos': 'sum',
        'masa_salarial': 'sum'
    }).reset_index()
    
    # Cálculo de Salario Promedio Implícito
    resumen['salario_promedio'] = np.where(
        resumen['total_empleos'] > 0,
        resumen['masa_salarial'] / resumen['total_empleos'], 0
    )

    # ALGORITMO DE SCORE (Oportunidad)
    # 40% Utilidades (Solidez) + 40% Masa Salarial (Dinero) + 20% Volumen
    def norm(x): return (x - x.min()) / (x.max() - x.min() + 1e-5)
    
    resumen['SCORE'] = (
        0.4 * norm(resumen['utilidad_neta']) + 
        0.4 * norm(resumen['masa_salarial']) + 
        0.2 * norm(resumen['total_empleos'])
    ) * 100
    
    top = resumen.sort_values('SCORE', ascending=False).head(top_n)
    
    # Impresión
    print(f"{'RANK':<5} {'PROVINCIA':<15} {'SCORE':<6} {'UTILIDAD ($M)':<15} {'EMPLEOS':<10} {'SUELDO PROM'}")
    print("-" * 75)
    for i, row in enumerate(top.itertuples(), 1):
        util = f"${row.utilidad_neta/1_000_000:.1f}M"
        sueldo = f"${row.salario_promedio:.0f}"
        print(f"{i:<5} {str(row.nombre_geo).title():<15} {row.SCORE:.0f}     {util:<15} {int(row.total_empleos):<10} {sueldo}")

# ---------------------------------------------------------
# ESCENARIOS ESTRATÉGICOS
# ---------------------------------------------------------
consultar("Economista / Financiero", ['K', 'M'])
consultar("Ing. Agrónomo", ['A'])
consultar("Ing. Civil / Arquitecto", ['F'])
consultar("Médico", ['Q'])
consultar("Turismo / Hotelería", ['I'])

print("\n--- PROCESO FINALIZADO ---")