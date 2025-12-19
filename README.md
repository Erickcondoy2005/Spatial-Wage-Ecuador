# 🇪🇨 Spatial Wage Inequality & Geomarketing in Ecuador (2025)

![Status](https://img.shields.io/badge/Status-Completed-success)
![Stata](https://img.shields.io/badge/Stata-18-blue)
![Python](https://img.shields.io/badge/Python-3.11-yellow)

**Autor:** Erick Condoy  
**Enfoque:** Econometría Espacial, Modelos Multinivel, Data Engineering.

## 📌 Resumen Ejecutivo
Este proyecto investiga la **"Paradoja de la Saturación"** en el mercado laboral ecuatoriano. Mediante la fusión de datos censales (INEC) y financieros (Supercias), se demuestra que la aglomeración en grandes metrópolis penaliza el salario real de los profesionales debido a la sobreoferta de capital humano.

## 🚀 Hallazgos Clave
1.  **Saturación de Mercado:** Vivir en zonas de alta densidad empresarial reduce el salario esperado en un **6.5%** (p<0.01).
2.  **Premio por Escasez:** Mercados secundarios (El Oro, Zamora) ofrecen primas salariales por desarraigo.
3.  **Capital Humano:** Un título de cuarto nivel (PhD/MSc) duplica el ingreso (+97%), superando cualquier efecto geográfico.

## 🛠️ Stack Tecnológico
El proyecto utiliza un pipeline híbrido:
* **Python (Pandas/GeoPandas):** Para ETL de Big Data (22k+ observaciones), limpieza de outliers y generación de Mapas de Calor (Geomarketing).
* **Stata (Mixed Models):** Para la estimación econométrica del modelo jerárquico (Nivel 1: Individuo, Nivel 2: Provincia).

## 🗺️ Visualización (Geomarketing)
Distribución de oportunidades para Ingenieros Agrónomos:
![Mapa Agronomos](04_Outputs/Map_V3_Agronomos.png)

## 📉 Metodología Econométrica
Se estimó un modelo **Lineal Jerárquico con Intercepto Aleatorio**:

$$\ln(W_{ij}) = \beta_{0j} + \beta_1 Educ_{i} + \beta_2 Sexo_{i} + \epsilon_{ij}$$

Donde el intercepto provincial $\beta_{0j}$ depende del **Score de Oportunidad** calculado vía Web Scraping y fusión de bases administrativas.

---
*Este repositorio contiene el código de replicación. Los datos crudos no se incluyen por privacidad.*