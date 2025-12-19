# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 17_oracle_maps_premium.py
# Objetivo: MAPAS "PUBLICATION-READY" (BASE COMPLETA + TABLA)
# ---------------------------------------------------------
import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.table import Table

# 1. Rutas y Configuración
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROC_PATH = os.path.join(BASE_DIR, "01_Data", "Processed")
OUT_PATH = os.path.join(BASE_DIR, "04_Outputs")

# Archivos
file_mapa = os.path.join(PROC_PATH, "ecuador_final_master.gpkg")
file_supercias = os.path.join(PROC_PATH, "supercias_master_2024.csv")
file_inec = os.path.join(PROC_PATH, "inec_reem_aggregated.csv")

print("--- INICIANDO MOTOR GRÁFICO PREMIUM ---")

# 2. Preparar la Geometría BASE (El "Lienzo")
print("[1/4] Generando Geometría Base...")
gdf_cantones = gpd.read_file(file_mapa)

# Dissolve: De Cantones a Provincias
gdf_cantones['cod_prov'] = gdf_cantones['DPA_CODE'].str.slice(0, 2)
gdf_provincias = gdf_cantones.dissolve(by='cod_prov', aggfunc='first').reset_index()

# EXCLUIR GALÁPAGOS (20) y Zonas No Delimitadas (90) para mantener el zoom en el continente
gdf_base_ecuador = gdf_provincias[~gdf_provincias['cod_prov'].isin(['20', '90'])].copy()

# 3. Preparar los Datos (El "Contenido")
print("[2/4] Calculando Scores Económicos...")
df_sup = pd.read_csv(file_supercias, low_memory=False)
df_inec = pd.read_csv(file_inec, dtype={'cod_canton': str})

# Mapeo de Códigos
prov_map = {
    'AZUAY': '01', 'BOLIVAR': '02', 'CAÑAR': '03', 'CARCHI': '04', 
    'COTOPAXI': '05', 'CHIMBORAZO': '06', 'EL ORO': '07', 'ESMERALDAS': '08', 
    'GUAYAS': '09', 'IMBABURA': '10', 'LOJA': '11', 'LOS RIOS': '12', 
    'MANABI': '13', 'MORONA SANTIAGO': '14', 'NAPO': '15', 'PASTAZA': '16', 
    'PICHINCHA': '17', 'TUNGURAHUA': '18', 'ZAMORA CHINCHIPE': '19', 
    'SUCUMBIOS': '21', 'ORELLANA': '22', 'SANTO DOMINGO': '23', 'SANTA ELENA': '24'
}

# Procesar Supercias
df_sup['cod_geo'] = df_sup['provincia'].astype(str).str.upper().str.strip().map(prov_map)
df_sup['sector_letra'] = df_sup['ciiu_n1'].astype(str).str[0]
sup_agg = df_sup.groupby(['cod_geo', 'sector_letra']).agg(utilidad=('utilidad_neta', 'sum')).reset_index()

# Procesar INEC
df_inec['cod_geo'] = df_inec['cod_canton'].str.slice(0, 2)
inec_agg = df_inec.groupby(['cod_geo', 'sector_letra']).agg(
    empleos=('total_empleos', 'sum'),
    salarios=('masa_salarial', 'sum')
).reset_index()

# Fusión
df_oracle = pd.merge(sup_agg, inec_agg, on=['cod_geo', 'sector_letra'], how='outer').fillna(0)

# ---------------------------------------------------------
# 4. FUNCIÓN DE PLOTEO ELEGANTE
# ---------------------------------------------------------
def plot_elegant(profesion, sectores, filename, color_scheme='YlOrRd'):
    print(f"      -> Diseñando mapa para: {profesion}...")
    
    # A. Filtrar y Calcular Score
    data = df_oracle[df_oracle['sector_letra'].isin(sectores)].copy()
    if len(data) == 0: return

    resumen = data.groupby('cod_geo').agg({'utilidad':'sum', 'salarios':'sum', 'empleos':'sum'}).reset_index()
    
    # Normalización (0-100)
    def norm(x): return (x - x.min()) / (x.max() - x.min() + 1e-5)
    resumen['SCORE'] = (0.4*norm(resumen['utilidad']) + 0.4*norm(resumen['salarios']) + 0.2*norm(resumen['empleos'])) * 100
    
    # Merge con solo las provincias que tienen datos (para colorear)
    gdf_calor = gdf_base_ecuador.merge(resumen, left_on='cod_prov', right_on='cod_geo', how='inner')

    # B. CONFIGURACIÓN VISUAL (ESTILO VINTAGE / ACADÉMICO)
    fig, ax = plt.subplots(figsize=(12, 12), dpi=300)
    fig.patch.set_facecolor('#FDFCF0') # Color "Papel Viejo" de fondo (muy elegante)
    ax.set_facecolor('#FDFCF0')

    # --- CAPA 1: BASE (EL PAÍS ENTERO) ---
    # Dibujamos TODAS las provincias en gris suave para dar contexto
    gdf_base_ecuador.plot(ax=ax, color='#E0E0E0', edgecolor='#666666', linewidth=0.8, zorder=1)

    # --- CAPA 2: DATOS (EL CALOR) ---
    # Dibujamos encima solo las provincias con score
    gdf_calor.plot(column='SCORE', cmap=color_scheme, linewidth=0.8, ax=ax, edgecolor='#333333', 
                   alpha=0.9, zorder=2) # zorder=2 asegura que vaya encima

    # --- CAPA 3: ETIQUETAS RANKING (#1, #2...) ---
    top_5 = gdf_calor.sort_values('SCORE', ascending=False).head(5)
    for i, (idx, row) in enumerate(top_5.iterrows(), 1):
        # Centroide visual
        x, y = row.geometry.centroid.x, row.geometry.centroid.y
        # Círculo blanco detrás del número para contraste
        ax.annotate(f"#{i}", xy=(x, y), fontsize=9, fontweight='bold', ha='center', va='center',
                    bbox=dict(boxstyle="circle,pad=0.3", fc="white", ec="black", alpha=1.0), zorder=3)

    # --- CAPA 4: LA TABLA DE RANKING (INFERIOR DERECHA) ---
    # Preparamos los datos para la tabla
    tabla_data = top_5[['NAME_CLEAN', 'SCORE']].copy()
    tabla_data['NAME_CLEAN'] = tabla_data['NAME_CLEAN'].str.title() if 'NAME_CLEAN' in tabla_data else tabla_data['DPA_DESPRO'].str.title()
    tabla_data['SCORE'] = tabla_data['SCORE'].round(1)
    tabla_data['RANK'] = range(1, len(tabla_data) + 1)
    
    # Texto de la tabla (Lista de listas)
    cell_text = []
    for _, row in tabla_data.iterrows():
        cell_text.append([f"{int(row['RANK'])}", row['NAME_CLEAN'], f"{row['SCORE']}"])

    # Dibujar tabla
    col_labels = ["RANK", "PROVINCIA", "SCORE"]
    # Ubicación: bbox=[x, y, width, height]. (0.55, 0.05) es esquina inferior derecha aprox.
    the_table = ax.table(cellText=cell_text, colLabels=col_labels, loc='lower right', 
                         bbox=[0.60, 0.08, 0.35, 0.2]) # Ajusta estos números si se mueve
    
    # Estilizar la tabla
    the_table.auto_set_font_size(False)
    the_table.set_fontsize(10)
    the_table.scale(1, 1.5)
    # Poner fondo a la cabecera
    for (row, col), cell in the_table.get_celld().items():
        if row == 0:
            cell.set_text_props(weight='bold')
            cell.set_facecolor('#E6E6CA') # Color arena cabecera
        else:
            cell.set_facecolor('#FAFAFA') # Color blanco filas
            
    # Títulos y Ajustes
    ax.set_title(f"MAPA DE OPORTUNIDAD: {profesion.upper()}", fontsize=18, fontweight='bold', color='#222222', pad=20)
    ax.axis('off') # Quitar ejes lat/long

    # Barra de Color
    sm = plt.cm.ScalarMappable(cmap=color_scheme, norm=plt.Normalize(vmin=0, vmax=100))
    cbar = fig.colorbar(sm, ax=ax, shrink=0.5, location='right', pad=0.02)
    cbar.set_label('Índice Sintético (0-100)', fontsize=10)

    # Guardar
    out_file = os.path.join(OUT_PATH, filename)
    plt.savefig(out_file, bbox_inches='tight', facecolor=fig.get_facecolor()) # Guardar con el color de fondo
    plt.close()

# 5. EJECUCIÓN
print("[3/4] Renderizando Mapas Premium...")
plot_elegant("Economista / Financiero", ['K', 'M'], "Map_V3_Economistas.png", 'YlGn') # Verdes Dinero
plot_elegant("Ing. Agrónomo", ['A'], "Map_V3_Agronomos.png", 'Greens') # Verdes Naturaleza
plot_elegant("Salud / Médico", ['Q'], "Map_V3_Medicos.png", 'RdPu') # Rojos/Morados Salud
plot_elegant("Ing. Civil", ['F'], "Map_V3_Civil.png", 'Oranges') # Naranja Construcción

print(f"\n✅ PROCESO FINALIZADO. Imágenes guardadas en: {OUT_PATH}")