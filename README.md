
# Análisis de inseguridad por provincias en Ecuador

Análisis estadístico y visualización de datos delictivos mediante Python.

**Curso:** Samsung Innovation Campus – Módulo de Python (Ecuador 2026)  
**Sección:** EC-A

---

## 👥 Integrantes del Grupo

- Jean Carlos Párraga Cevallos
- Ayrton Jarrín
- Bryam George Martinez Alava

---

## 📝 Descripción del Proyecto

Herramienta en Python que **cuantifica qué provincias y cantones del Ecuador son más inseguros y a qué horas del día ocurre la violencia**, para apoyar decisiones de viaje de personas, turistas y empresas de logística.

**Problema.** La tasa de homicidios del Ecuador pasó de **6,8 por 100 000 habitantes en 2019 a 51,0 en 2025** (cálculo propio con datos del Ministerio del Interior y población del INEC). La violencia no es igual en todo el país ni a toda hora, pero esa información está dispersa en bases oficiales difíciles de leer.

**Solución.** Unimos bases oficiales, calculamos tasas comparables y un **Índice de Inseguridad Provincial (IIP)** de 0 a 100, e identificamos las **franjas horarias más seguras y más riesgosas** de cada provincia.

El proyecto se orienta al eje de **Dignidad y Bienestar**.

### 🎯 Objetivos

1. Ordenar las provincias y los cantones del más al menos peligroso con tasas por 100 000 habitantes.
2. Describir la evolución trimestral de los homicidios con media, mediana, moda, varianza y desviación estándar.
3. Identificar las horas y franjas del día con menos y más homicidios en cada provincia.
4. Combinar homicidios, robos, armas, desaparecidos y microtráfico en un índice compuesto y mostrarlo en un mapa interactivo.

---

## 📊 Datos utilizados

| Variable | Fuente | Periodo | Archivo en el repositorio |
|---|---|---|---|
| Homicidios intencionales (con fecha, hora y cantón) | Ministerio del Interior, [datosabiertos.gob.ec](https://www.datosabiertos.gob.ec/) | 2014-2025 | `data/raw/mdi_homicidiosintencionalse_pm_2014_2025.xlsx` |
| Armas de fuego aprehendidas o incautadas (con hora) | Observatorio Ecuatoriano de Crimen Organizado (OECO) | 2017-2025 | `data/processed/oeco_armas_provincia_*.csv` |
| Denuncias de robo: a personas, domicilios, unidades económicas, carros, motos y autopartes | Comisión Especial de Estadística de Seguridad (INEC, Ministerio del Interior, Fiscalía), [ecuadorencifras.gob.ec](https://www.ecuadorencifras.gob.ec/justicia-y-crimen/) | 2014 - feb. 2026 | `data/raw/inec_tabulados_seguridad_2014_feb2026.xlsx` |
| Personas desaparecidas (total y con motivo delictivo) | OECO | 2017-2025 | `data/processed/oeco_desaparecidos_provincia_anio.csv` |
| Casos de microtráfico (incautaciones para consumo interno) | OECO | 2019-2024 | `data/processed/oeco_microtrafico_provincia_anio.csv` |
| Población por provincia y cantón | INEC, proyecciones revisión 2024 | 2014-2026 | `data/processed/poblacion_*.csv` |
| Límites provinciales | INEC, clasificador geográfico | — | `data/processed/provincias_ecuador.geojson` |

Las bases originales de OECO pesan de 20 a 200 MB y se descargan después de llenar un formulario, por eso solo se suben **agregadas por provincia**. El script `src/fuentes_externas.py` documenta y repite esa agregación.

**Limitación:** la base de robos es mensual y **no trae la hora**, así que el análisis por franjas horarias usa solo homicidios.

---

## 📈 Resultados principales

| | Resultado |
|---|---|
| Provincias con mayor índice de inseguridad (2025) | **Los Ríos (80), El Oro (71), Guayas (68), Sucumbíos (62), Esmeraldas (58)** |
| Provincias con menor índice | **Loja (9), Azuay (9), Galápagos (10), Morona Santiago (12), Tungurahua (12)** |
| Provincias con más denuncias de robo (2025) | **Guayas (543), Pichincha (485), Santa Elena (453)** por 100 000 hab. |
| Cantón con mayor tasa de homicidios (2025, ≥ 50 000 hab.) | **Buena Fe, Los Ríos: 207 por 100 000** |
| Franja horaria más segura (2022-2025) | **Mañana, 06:00-11:59: 14,1 % de los homicidios** |
| Franja horaria más riesgosa (2022-2025) | **Noche, 18:00-23:59: 40,4 % de los homicidios** |

Las tablas completas están en `tablas/` (CSV y `tablas_resumen.xlsx`), los gráficos en `graphs/` y el mapa interactivo en `graphs/mapa_indice_inseguridad.html`.

**Cómo leer el índice.** Cada componente se normaliza de 0 a 100 y se pondera: homicidios 40 %, robos 20 %, armas 15 %, desaparecidos con motivo delictivo 15 % y microtráfico 10 %. Los pesos son una decisión del equipo; con pesos iguales el orden de las provincias casi no cambia (correlación de Spearman 0,96). El índice compara provincias entre sí: no es la probabilidad de ser víctima. Las armas y el microtráfico también reflejan cuántos operativos hace la policía.

---

## ⚙️ Instrucciones de Instalación y Ejecución

### Requisitos

- Python 3.13+
- Librerías incluidas en requirements.txt.
- Jupyter Notebook o VS Code con la extensión de Jupyter.
- Git.

---

### 🪜 Pasos de Ejecución

1. Clonar el repositorio o ubicarse en la carpeta del proyecto:

   ```bash
   git clone https://github.com/fundestpuente/SIC26-Analisis-de-inseguridad-por-provincias-en-Ecuador.git
   cd SIC26-Analisis-de-inseguridad-por-provincias-en-Ecuador
   ```

2. Crear un entorno virtual:

   ```bash
   python -m venv .venv
   ```

3. Activar el entorno virtual en Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Instalar las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

5. Abrir el notebook principal `main.ipynb` desde VS Code con la extensión de Jupyter y seleccionar el entorno virtual `.venv`.

6. Ejecutar las celdas del notebook de manera secuencial.

---

## 📂 Estructura del Código

```text
SIC26-Analisis-de-inseguridad-por-provincias-en-Ecuador/
│
├── data/
│   ├── raw/              # Bases originales: homicidios (Min. Interior) y robos (INEC)
│   └── processed/        # Tablas agregadas de OECO, población INEC y mapa
│
├── graphs/               # Gráficos PNG y mapa interactivo HTML
├── tablas/               # Tablas de resultados (CSV y Excel) para la presentación
│
├── src/
│   ├── provincias.py       # Catálogo de provincias y normalización de nombres
│   ├── analisis.py         # Limpieza, estadística, franjas horarias e índice
│   ├── graficos.py         # Gráficos y mapa
│   └── fuentes_externas.py # Agregación de las bases de OECO e INEC
│
├── main.ipynb            # Notebook principal (ejecutar de arriba hacia abajo)
├── requirements.txt      # Dependencias del entorno
├── .gitignore            # Archivos excluidos de Git
└── README.md             # Documentación del proyecto
```

---

## ✅ Herramientas Implementadas

- Lenguaje: Python 3.13+
- Pandas: procesamiento y análisis de datos.
- NumPy: operaciones numéricas y estadísticas.
- Matplotlib: generación de gráficos estadísticos.
- Seaborn: visualización estadística.
- Plotly: visualizaciones interactivas.
- Folium: generación de mapas interactivos.
- Openpyxl: lectura y procesamiento de archivos Excel.
- Scikit-learn: técnicas de análisis y agrupamiento previstas.
- Jupyter Notebook: desarrollo y ejecución del análisis.
- Visual Studio Code: entorno de desarrollo.
- Git y GitHub: control de versiones y trabajo colaborativo.

---

## 🌱 Impacto del Proyecto

El proyecto busca contribuir a la comprensión de la inseguridad en Ecuador mediante el uso de herramientas tecnológicas y el análisis de datos.

La identificación de patrones delictivos y diferencias territoriales permitirá generar información que facilite la comprensión de los problemas de seguridad ciudadana y apoye la toma de decisiones basada en evidencia.

Asimismo, se pretende promover el uso responsable de los datos abiertos, fortalecer las capacidades de programación y fomentar el desarrollo de soluciones tecnológicas orientadas al bienestar social.

El proyecto tiene un carácter académico y exploratorio, por lo que sus resultados no constituyen predicciones definitivas sobre la ocurrencia de delitos.
