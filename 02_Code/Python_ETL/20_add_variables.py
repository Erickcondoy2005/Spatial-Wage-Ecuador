import os
import pandas as pd
import pyreadstat

# Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_PATH = os.path.join(BASE_DIR, "01_Data", "Raw")
STATA_PATH = os.path.join(BASE_DIR, "01_Data", "Processed", "Stata_Ready")

# 1. Cargar Base Actual Multinivel
df_base = pd.read_stata(os.path.join(STATA_PATH, "BASE_ECONOMETRICA_MULTINIVEL_V2.dta"))

# 2. Cargar ENEMDU Original (Solo columnas nuevas)
file_enemdu = os.path.join(RAW_PATH, "BDDenemdu_personas_2024_anual.sav")
# p15 = Etnia, p42 = Categoria Ocupacional (Publico/Privado), p06 = Estado Civil
cols_new = ['area', 'ciudad', 'prov', 'p41', 'p15', 'p42', 'p06'] 

try:
    df_new, meta = pyreadstat.read_sav(file_enemdu, usecols=cols_new)
    df_new.columns = [c.lower() for c in df_new.columns]
except:
    print("Error leyendo SAV")
    exit()

# 3. Crear Variables Dummy
# Etnia: 1=Indigena, 2=Afro, 3=Negro, 4=Mulato, 5=Montubio, 6=Mestizo, 7=Blanco
# Hacemos dummy: Blanco_Mestizo (6,7) vs Minorias (1-5)
df_new['etnia_minoria'] = df_new['p15'].apply(lambda x: 1 if x <= 5 else 0)

# Sector Publico: p42. 1=Gobierno/Publico
df_new['sector_publico'] = df_new['p42'].apply(lambda x: 1 if x == 1 else 0)

# Estado Civil: 1=Casado, 2=Unido -> Comprometido
df_new['casado'] = df_new['p06'].apply(lambda x: 1 if x <= 2 else 0)

# 4. Fusión (Match exacto por índice es arriesgado, mejor recrear lógica o mergear por llaves)
# Para hacerlo simple y rápido, asumiremos que el orden se mantuvo o usaremos las llaves geográficas+sector
# (Nota: Como filtramos la base original, lo mejor es repetir el proceso del script 18 agregando estas columnas.
#  PERO, para este ejercicio rápido, te daré la instrucción de STATA directa si ya tienes la base cargada)

print("Erick, para agregar estas variables robustamente, lo mejor es editar el Script 18.")
print("Agrega 'p15', 'p42', 'p06' a la lista 'vars_export' y al 'cols_wanted'.")