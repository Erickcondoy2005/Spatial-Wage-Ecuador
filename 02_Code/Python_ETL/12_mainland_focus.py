# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 12_mainland_focus_v2.py
# Objetivo: EXCLUSIÓN DE GALÁPAGOS (ROBUSTO)
# ---------------------------------------------------------
import os
import geopandas as gpd
import matplotlib.pyplot as plt

# 1. Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHP_PATH = os.path.join(BASE_DIR, "01_Data", "Shapefiles")
STATA_DIR = os.path.join(BASE_DIR, "01_Data", "Processed", "Stata_Ready")
OUT_PATH = os.path.join(BASE_DIR, "04_Outputs")

print("--- INICIANDO PROTOCOLO 'ECUADOR CONTINENTAL' (FIX) ---")

# 2. Carga y Filtrado
print("[1/3] Eliminando Provincia 20 (Galápagos)...")

# A. Datos del Modelo (Ya procesados, sabemos que tienen DPA_CODE)
gdf_data = gpd.read_file(os.path.join(STATA_DIR, "ecuador_multivar.shp"))
# Filtro: DPA_CODE no debe empezar con "20"
gdf_continental = gdf_data[~gdf_data['DPA_CODE'].str.startswith('20')].copy()
print(f"      -> Datos filtrados: {len(gdf_continental)} cantones.")

# B. Mapa de Fondo (El que dio error)
bg_path = os.path.join(SHP_PATH, "LIMITE_CANTONAL_CONALI_CNE_2022.shp")
gdf_bg = gpd.read_file(bg_path)

# --- BLOQUE DE DIAGNÓSTICO Y CORRECCIÓN ---
# Buscamos la columna que tenga el código del cantón (suele ser DPA_CANTON)
target_col = None
candidates = ['DPA_CANTON', 'DPA_CODIGO', 'COD_CANTON', 'dpa_canton', 'DPA_CODE']

for col in gdf_bg.columns:
    if col in candidates:
        target_col = col
        break

if target_col is None:
    # Si no coincide el nombre exacto, buscamos cualquiera que tenga datos tipo '2001', '0101'
    print(f"      [AVISO] Columnas disponibles en mapa fondo: {list(gdf_bg.columns)}")
    # Asumimos la primera columna que parezca código (usualmente la primera o segunda)
    # Estrategia de emergencia: Buscar la columna 'DPA_CANTON' manualmente si existe
    if 'DPA_CANTON' in gdf_bg.columns: target_col = 'DPA_CANTON'
    elif 'DPA_CODE' in gdf_bg.columns: target_col = 'DPA_CODE'
    else: 
        # Fallback agresivo: Usamos la geometría para filtrar (Bounding Box)
        # Galápagos está muy al oeste (Longitud < -85)
        print("      [!] Filtrando por coordenadas geográficas (Fallback)...")
        gdf_bg_cont = gdf_bg.cx[-81.5:, :] # Todo lo que esté al este de -81.5 (El continente)
        target_col = "GEO_FILTER" # Flag

if target_col != "GEO_FILTER":
    print(f"      -> Usando columna '{target_col}' para filtrar Galápagos...")
    # Aseguramos string
    gdf_bg['temp_code'] = gdf_bg[target_col].astype(str)
    gdf_bg_cont = gdf_bg[~gdf_bg['temp_code'].str.startswith('20')].copy()

# ------------------------------------------

print(f"      -> Geometría base lista.")

# 3. Exportación para Stata
out_shp = os.path.join(STATA_DIR, "ecuador_continental.shp")
gdf_continental.to_file(out_shp)
print(f"      -> Base Continental guardada en: {out_shp}")

# 4. Motor de Visualización (Reutilizando el Premium)
def plot_continental(variable, title, cmap, filename, format_str="${:,.0f}"):
    print(f"      -> Diseñando Mapa: {title}...")
    fig, ax = plt.subplots(figsize=(10, 12), dpi=300) 
    
    # Fondo y Datos
    gdf_bg_cont.plot(ax=ax, color='#f4f4f4', edgecolor='#e0e0e0', linewidth=0.5)
    gdf_continental.plot(column=variable, scheme='Quantiles', k=5, cmap=cmap, 
                         linewidth=0.3, edgecolor='black', ax=ax, legend=True,
                         legend_kwds={'loc': 'lower left', 'title': 'Quintiles', 'frameon': True})

    # Top 5 Continental (Etiquetas)
    top_5 = gdf_continental.sort_values(by=variable, ascending=False).head(5)
    offsets = [(2, 2), (-2, 2), (2, -2), (-2, -2), (0, 3)]
    
    for i, (idx, row) in enumerate(top_5.iterrows()):
        centroid = row.geometry.centroid
        ax.annotate(text=row['NAME_CLEAN'].title(), xy=(centroid.x, centroid.y), 
                    xytext=offsets[i % 5], textcoords='offset points', fontsize=8, fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="black", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=.2", color='black'))

    # Tabla Top 5
    text = "🏆 TOP 5 CONTINENTAL\n" + "-"*20 + "\n"
    for r, row in enumerate(top_5.itertuples(), 1):
        val = getattr(row, variable)
        # Manejo seguro del formato
        if "$" in format_str:
            val_fmt = format_str.format(val)
        else:
            val_fmt = f"{val*100:.1f}%"
            
        text += f"{r}. {row.NAME_CLEAN.title()}: {val_fmt}\n"

    ax.text(0.02, 0.98, text, transform=ax.transAxes, fontsize=9, fontfamily='monospace',
            verticalalignment='top', bbox=dict(boxstyle='round', facecolor='white', alpha=0.9))

    ax.set_axis_off()
    plt.title(title, fontsize=14, fontweight='bold', pad=15)
    plt.savefig(os.path.join(OUT_PATH, filename), bbox_inches='tight', dpi=300)
    plt.close()

# 5. Generar Mapas
try:
    plot_continental('y_ingreso', 'Ingresos (Solo Continente)', 'YlOrRd', 'Cont_01_Ingresos.png', "${:,.0f}")
    plot_continental('x_superior', 'Educación Superior (Continente)', 'Blues', 'Cont_02_Educacion.png', "{:.1%}")
    plot_continental('x_agri', 'Dependencia Agrícola (Continente)', 'Greens', 'Cont_03_Agricultura.png', "{:.1%}")
    print("✅ Mapas y Datos actualizados sin Galápagos.")
except Exception as e:
    print(f"[ERROR EN PLOTEO] {e}")