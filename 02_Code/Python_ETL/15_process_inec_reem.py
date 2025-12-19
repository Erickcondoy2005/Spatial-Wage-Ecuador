# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 15_process_inec_reem_v2.py
# Objetivo: MINERÍA DE EMPLEO Y SALARIOS (INEC REEM)
# ---------------------------------------------------------
import os
import pandas as pd
import pyreadstat
import numpy as np

# 1. Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")

target_file = "ESTABLECIMIENTOS_2023.sav"
full_path = os.path.join(RAW_PATH, target_file)

print("--- INICIANDO MINERÍA DE DATOS REEM (V2) ---")

# 2. Configuración de Variables (Nombres Confirmados)
# Usamos las columnas que nos mostró tu error anterior
col_canton = 'codigo_canton'
col_sector = 'codigo_seccion'  # A, B, C...
col_empleo = 'plazas_equiv'    # Personal ocupado
col_sueldos = 'remuneraciones_enesem' # Masa salarial

vars_target = [col_canton, col_sector, col_empleo, col_sueldos]

if os.path.exists(full_path):
    print(f"[1/3] Leyendo archivo maestro (extrayendo variables clave)...")
    
    # Leemos solo las columnas de interés
    df, meta = pyreadstat.read_sav(full_path, usecols=vars_target)
    
    # Estandarizamos nombres
    df.rename(columns={
        col_canton: 'cod_canton',
        col_sector: 'sector_letra',
        col_empleo: 'total_empleos',
        col_sueldos: 'masa_salarial'
    }, inplace=True)

    print(f"      -> Registros crudos: {len(df)}")

    # 3. Limpieza
    print("[2/3] Limpiando datos geográficos y numéricos...")
    
    # Cantón: Asegurar formato '0101'
    # A veces viene como float (101.0), lo pasamos a int y luego str con relleno
    df['cod_canton'] = pd.to_numeric(df['cod_canton'], errors='coerce').fillna(0).astype(int)
    df['cod_canton'] = df['cod_canton'].astype(str).str.zfill(4)
    
    # Limpiar nulos en empleos y sueldos (NaN -> 0)
    df['total_empleos'] = df['total_empleos'].fillna(0)
    df['masa_salarial'] = df['masa_salarial'].fillna(0)

    # 4. Agregación (La Magia)
    print("[3/3] Calculando Densidad Laboral por Cantón y Sector...")
    
    # Agrupamos por Cantón y Sector Económico
    df_agg = df.groupby(['cod_canton', 'sector_letra']).agg(
        num_establecimientos=('cod_canton', 'count'), # Cuántos locales hay
        total_empleos=('total_empleos', 'sum'),       # Cuánta gente trabaja
        masa_salarial=('masa_salarial', 'sum')        # Cuánto dinero se paga
    ).reset_index()

    # Cálculo de Salario Promedio Implícito (Proxy de calidad del empleo)
    # Evitamos división por cero
    df_agg['salario_promedio_est'] = np.where(
        df_agg['total_empleos'] > 0, 
        df_agg['masa_salarial'] / df_agg['total_empleos'], 
        0
    )

    # 5. Exportación
    out_file = os.path.join(PROC_PATH, "inec_reem_aggregated.csv")
    df_agg.to_csv(out_file, index=False)
    
    print(f"\n✅ ÉXITO. Base de Demanda Laboral generada en:\n    {out_file}")
    print(f"    Filas consolidadas: {len(df_agg)}")
    print("    Variables generadas: Establecimientos, Empleos, Masa Salarial, Salario Promedio.")

else:
    print(f"❌ ERROR CRÍTICO: No encuentro {full_path}")