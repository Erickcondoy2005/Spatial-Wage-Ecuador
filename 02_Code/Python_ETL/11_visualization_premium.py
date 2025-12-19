# ---------------------------------------------------------
# Socio Estratégico: Erick Condoy
# Script: 11_visualization_premium.py
# Objetivo: MAPAS PREMIUM CON RANKING Y ETIQUETAS
# ---------------------------------------------------------
import os
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

# 1. Configuración de Rutas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHP_PATH = os.path.join(BASE_DIR, "01_Data", "Shapefiles")
STATA_DIR = os.path.join(BASE_DIR, "01_Data", "Processed", "Stata_Ready")
OUT_PATH = os.path.join(BASE_DIR, "04_Outputs")

print("--- GENERANDO MAPAS PREMIUM (RANKING + LABELS) ---")

# 2. Carga de Capas
print("[1/3] Cargando datos...")
map_bg_name = "LIMITE_CANTONAL_CONALI_CNE_2022.shp"
gdf_bg = gpd.read_file(os.path.join(SHP_PATH, map_bg_name)) # Fondo

map_data_name = "ecuador_multivar.shp"
gdf_data = gpd.read_file(os.path.join(STATA_DIR, map_data_name)) # Datos

# 3. Motor de Visualización Avanzada
def plot_premium(variable, title, cmap, filename, format_str="${:,.0f}", top_n=5):
    print(f"      -> Diseñando: {title}...")
    
    # A. Lienzo de Alta Resolución
    fig, ax = plt.subplots(figsize=(14, 12), dpi=300)
    
    # B. Capas Base
    gdf_bg.plot(ax=ax, color='#f4f4f4', edgecolor='#d9d9d9', linewidth=0.5) # Fondo suave
    gdf_data.plot(column=variable, 
                  scheme='Quantiles', 
                  k=5, 
                  cmap=cmap, 
                  linewidth=0.3, 
                  edgecolor='black', 
                  ax=ax, 
                  legend=True,
                  legend_kwds={'loc': 'lower left', 
                               'title': 'Quintiles',
                               'frameon': True,
                               'facecolor': 'white',
                               'framealpha': 0.9})

    # C. LÓGICA TOP 5 (Extracción de la Élite)
    # Ordenamos de mayor a menor y sacamos los 5 primeros
    top_cantones = gdf_data.sort_values(by=variable, ascending=False).head(top_n)
    
    # D. ETIQUETADO EN EL MAPA (Labels con Flechas)
    # Iteramos sobre los ganadores para ponerles nombre en el mapa
    # Usamos un desplazamiento dinámico para que las flechas se vean profesionales
    offsets = [(2, 2), (-2, 2), (2, -2), (-2, -2), (0, 3)] # Variamos la posición para evitar superposición
    
    print("         -> Colocando etiquetas a los líderes...")
    for i, (idx, row) in enumerate(top_cantones.iterrows()):
        # Calculamos el centro del cantón (Centroide)
        centroid = row.geometry.centroid
        x, y = centroid.x, centroid.y
        name = row['NAME_CLEAN'].title() # Capitalizamos (QUITO -> Quito)
        
        # Estilo de la anotación
        ax.annotate(text=name, 
                    xy=(x, y), 
                    xytext=offsets[i % len(offsets)], # Posición del texto (offset)
                    textcoords='offset points',
                    fontsize=8, 
                    fontweight='bold',
                    color='black',
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=.2", color='black'))

    # E. CUADRANTE DE RANKING (LA TABLA INTEGRADA)
    # Construimos el texto del Top 5
    ranking_text = f"🏆 TOP {top_n} LÍDERES\n" + "-"*25 + "\n"
    rank = 1
    for idx, row in top_cantones.iterrows():
        val = row[variable]
        # Formateo condicional (Dinero o Porcentaje)
        if "$" in format_str:
            val_fmt = format_str.format(val)
        else:
            val_fmt = f"{val*100:.1f}%" # Asumimos porcentaje si no hay signo $
            
        ranking_text += f"{rank}. {row['NAME_CLEAN'].title()}: {val_fmt}\n"
        rank += 1
    
    # Dibujamos la caja en la esquina superior izquierda (Galápagos suele dejar espacio ahí)
    # transform=ax.transAxes usa coordenadas relativas (0,0 es esq inf izq, 1,1 es esq sup der)
    ax.text(0.02, 0.98, ranking_text, 
            transform=ax.transAxes, 
            fontsize=10, 
            verticalalignment='top', 
            fontfamily='monospace',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='black', linewidth=1))

    # F. Acabados Finales
    ax.set_axis_off()
    plt.title(title, fontsize=16, fontfamily='serif', fontweight='bold', pad=20)
    
    save_path = os.path.join(OUT_PATH, filename)
    plt.savefig(save_path, bbox_inches='tight', dpi=300)
    print(f"         [OK] Mapa Premium guardado en: {filename}")
    plt.close()

# 4. EJECUCIÓN (Generando los 3 Mapas Estratégicos)

# Mapa 1: Ingresos (Formato Dinero)
plot_premium('y_ingreso', 
             'Ranking de Ingreso Laboral Promedio (2024)', 
             'YlOrRd', 
             'Premium_01_Ingresos.png', 
             format_str="${:,.0f}")

# Mapa 2: Educación Superior (Formato Porcentaje)
plot_premium('x_superior', 
             'Polos de Capital Humano (Educación Superior)', 
             'Blues', 
             'Premium_02_Educacion.png', 
             format_str="{:.1%}")

# Mapa 3: Agricultura (Formato Porcentaje)
plot_premium('x_agri', 
             'Dependencia Agrícola (% Ocupación)', 
             'Greens', 
             'Premium_03_Agricultura.png', 
             format_str="{:.1%}")

print("\n--- VISUALIZACIÓN ESTRATÉGICA FINALIZADA ---")