# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 10_visualization_publish.py
# Objetivo: MAPAS DE ALTA DEFINICIÓN (300 DPI)
# ---------------------------------------------------------
import os
import geopandas as gpd
import matplotlib.pyplot as plt
import mapclassify

# 1. Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHP_PATH = os.path.join(BASE_DIR, "01_Data", "Shapefiles")
STATA_DIR = os.path.join(BASE_DIR, "01_Data", "Processed", "Stata_Ready")
OUT_PATH = os.path.join(BASE_DIR, "04_Outputs")

print("--- GENERANDO MAPAS 'FINE ART' ---")

# 2. Cargar Capas
# A. Fondo (El lienzo completo de Ecuador para dar contexto)
print("[1/3] Cargando geometría base...")
map_bg_name = "LIMITE_CANTONAL_CONALI_CNE_2022.shp"
gdf_bg = gpd.read_file(os.path.join(SHP_PATH, map_bg_name))

# B. Datos (Los 104 cantones del modelo)
map_data_name = "ecuador_multivar.shp"
gdf_data = gpd.read_file(os.path.join(STATA_DIR, map_data_name))

# 3. Función de Ploteo Profesional
def plot_variable(variable, title, cmap, filename):
    print(f"      -> Renderizando: {title}...")
    
    # Configuración de Figura (Alta Resolución)
    fig, ax = plt.subplots(figsize=(12, 10), dpi=300) # 300 DPI es estándar imprenta
    
    # CAPA 1: Ecuador Completo (Fondo Gris)
    # Esto soluciona el problema de que el mapa se vea "roto"
    gdf_bg.plot(ax=ax, color='#f0f0f0', edgecolor='#d0d0d0', linewidth=0.2)
    
    # CAPA 2: Datos (Choropleth)
    # scheme='Quantiles': Divide en grupos iguales (Quintiles)
    gdf_data.plot(column=variable, 
                  scheme='Quantiles', 
                  k=5, 
                  cmap=cmap, 
                  linewidth=0.3, 
                  edgecolor='black', # Borde fino negro para definición
                  ax=ax, 
                  legend=True,
                  legend_kwds={'loc': 'lower left', 
                               'fmt': '{:.1f}',
                               'title': title,
                               'frameon': False}) # Sin cuadro feo alrededor de la leyenda

    # Limpieza Final
    ax.set_axis_off() # Quitar ejes lat/long
    plt.title(title, fontsize=14, fontfamily='serif', fontweight='bold', pad=20)
    
    # Guardado
    save_path = os.path.join(OUT_PATH, filename)
    plt.savefig(save_path, bbox_inches='tight', dpi=300)
    print(f"         [OK] Guardado en: {filename}")
    plt.close()

# 4. Generación de los 3 Mapas Clave

# A. Ingreso (Variable Dependiente) -> Paleta Roja-Amarilla (Clásica Económica)
plot_variable('y_ingreso', 
              'Ingreso Laboral Promedio (USD)', 
              'YlOrRd', 
              'Map_01_Ingresos.png')

# B. Educación Superior (Variable Explicativa Clave) -> Paleta Azules (Positiva)
plot_variable('x_superior', 
              'Tasa de Educación Superior', 
              'Blues', 
              'Map_02_Educacion.png')

# C. Agricultura (Variable Penalizadora) -> Paleta Verdes (Natural)
plot_variable('x_agri', 
              'Dependencia Agrícola (% Ocupados)', 
              'Greens', 
              'Map_03_Agricultura.png')

print("\n--- PROCESO VISUAL COMPLETO ---")
print("Revisa la carpeta 04_Outputs. Los mapas deben verse nítidos y sin superposiciones.")