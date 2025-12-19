# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 14_clean_supercias_final.py
# Objetivo: FUSIÓN MAESTRA (ESTRATEGIA DICCIONARIO)
# ---------------------------------------------------------
import os
import pandas as pd

# 1. Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")

f1_identidad = "01_Identidad_Empresa.csv"
f2_financiero = "02_Indicadores_Financieros.csv"
f3_ciiu = "03_Clasificación_Económica.csv"

print("--- INICIANDO PROTOCOLO DE FUSIÓN FINAL ---")

def smart_read(filename):
    path = os.path.join(RAW_PATH, filename)
    print(f"[>] Leyendo: {filename}...")
    try:
        # Engine python para auto-detectar separadores
        df = pd.read_csv(path, sep=None, engine='python', encoding='latin-1', on_bad_lines='skip')
        df.columns = df.columns.str.strip().str.lower()
        return df
    except Exception as e:
        print(f"    ❌ Error: {e}")
        return None

# 2. Carga
df_id = smart_read(f1_identidad)
df_fin = smart_read(f2_financiero)
df_diccionario = smart_read(f3_ciiu) # Este es el diccionario

if (df_id is not None) and (df_fin is not None):
    
    # 3. FUSIÓN PRINCIPAL (Empresas + Finanzas)
    print("\n[>] Uniendo Identidad + Financiero (Llave: expediente)...")
    df_master = pd.merge(df_id, df_fin, on='expediente', how='inner', suffixes=('', '_drop'))
    
    # Limpieza de columnas duplicadas
    df_master.drop(columns=[c for c in df_master.columns if '_drop' in c], inplace=True)
    print(f"    -> Base Base consolidada: {len(df_master)} registros.")

    # 4. BUSCANDO LA LLAVE CIIU
    # Necesitamos saber cómo se llama la columna del código CIIU en la base maestra
    print("\n[>] Buscando columna CIIU en la base maestra...")
    cols = list(df_master.columns)
    
    # Candidatos comunes
    target_col = None
    candidates = ['ciiu', 'ciiu_n4', 'actividad', 'actividad_economica', 'cod_ciiu']
    
    for c in cols:
        if c in candidates:
            target_col = c
            break
    
    # Si no coincide exacto, buscamos parcial
    if target_col is None:
        for c in cols:
            if 'ciiu' in c:
                target_col = c
                break
    
    if target_col:
        print(f"    🔑 Columna de actividad detectada: '{target_col}'")
        
        # 5. ENRIQUECIMIENTO (Pegar la descripción del Archivo 3)
        if df_diccionario is not None:
            print(f"[>] Pegando descripciones del Diccionario (Archivo 3)...")
            # Asumimos que el diccionario tiene columna 'ciiu' y 'descripcion' (según tu log anterior)
            # Renombramos para asegurar el match
            df_diccionario.rename(columns={'ciiu': target_col}, inplace=True)
            
            # Merge Left (Para no perder empresas si el código no está en el diccionario)
            df_master = pd.merge(df_master, df_diccionario, on=target_col, how='left')
    else:
        print("    ⚠️ ALERTA: No encontré la columna CIIU en la base maestra.")
        print(f"       Columnas disponibles: {cols[:10]}...")

    # 6. FILTRO DE CALIDAD (Último paso crítico)
    # Filtrar solo el año más reciente (el archivo financiero suele traer historial)
    if 'anio' in df_master.columns:
        max_anio = df_master['anio'].max()
        print(f"\n[>] Filtrando solo año más reciente: {max_anio}")
        df_master = df_master[df_master['anio'] == max_anio]
    
    # 7. EXPORTACIÓN
    out_file = os.path.join(PROC_PATH, "supercias_master_2024.csv")
    df_master.to_csv(out_file, index=False, encoding='utf-8-sig')
    
    print(f"\n✅ MISIÓN CUMPLIDA. Base lista en:\n    {out_file}")

else:
    print("❌ Error crítico en la carga de archivos.")