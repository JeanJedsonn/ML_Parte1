import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.cells = []

def add_md(text):
    nb.cells.append(nbf.v4.new_markdown_cell(text))

def add_code(text):
    nb.cells.append(nbf.v4.new_code_cell(text))

# ---------------------------------------------------------
# CEDA 1: Membrete / Encabezado
# ---------------------------------------------------------
add_md("""# UNIVERSIDAD DE CARABOBO
## Facultad Experimental de Ciencia y Tecnología (FACYT)
### Departamento de Computación — Electiva: Aprendizaje Automático
**Profesor:** Álvaro Espinoza | **Año Académico:** 2026

---

# Análisis Exploratorio de Datos (EDA): Predicción de la Facción de Unidades en Warhammer 40K

### 1. Contexto del Problema y Objetivos
**Dominio y Antecedentes:**
Warhammer 40K es un juego de mesa de estrategia con miniaturas ambientado en un universo de ciencia ficción oscura. Los jugadores construyen ejércitos compuestos por distintos tipos de unidades (caracteres, infantería, vehículos, monstruos, etc.) pertenecientes a diversas **Facciones** (ej. Space Marines, Orks, Tyranids, Necrons, Tau Empire). Cada unidad se define en una *Datasheet* (hoja de datos) que contiene sus atributos base (Movimiento, Resistencia, Salvación, Heridas, Liderazgo, Control de Objetivos), perfiles de equipamiento/armas (ataques a distancia y cuerpo a cuerpo, cantidad de ataques, daño), habilidades especiales y palabras clave temáticas.

<details>
<summary><b>Más información sobre el origen e historia de Warhammer 40,000</b></summary>

Warhammer 40000 es una franquicia de ciencia ficción y fantasía oscura para adultos o grimdark como suele ser referido, fundada en el año 1987 creada por la compañía británica games workshop. Esta inicio como una adaptación de otro gran título de games workshop, llamado Warhammer fantasy.
</details>

**Motivación Analítica:**
Dadas las características estadísticas y atributos de una unidad de Warhammer 40K, ¿podemos predecir a qué **Facción** pertenece?

**Unidad de Observación:**
La unidad de observación (cada fila en la tabla analítica final) representa una **única Datasheet o Hoja de Datos** (`Datasheets.id`).

**Variable Objetivo y Tipo de Problema de Aprendizaje Automático:**
- **Variable Objetivo:** `faction_id` (o `faction_name`).
- **Tipo de Problema de ML:** Clasificación Supervisada (Clasificación Multiclase con 25 facciones distintas).
""")

# ---------------------------------------------------------
# CEDA 2: Preguntas Guía
# ---------------------------------------------------------
add_md("""---
### 2. Preguntas Guía Analíticas
Para orientar nuestro análisis exploratorio de acuerdo con las especificaciones del dominio, formulamos las siguientes preguntas clave:
1. **Distribución del Objetivo y Baseline:** ¿Qué tan balanceada o desbalanceada está la distribución de unidades entre las facciones? ¿Cuál es el rendimiento de un modelo baseline ingenuo basado en la clase mayoritaria?
2. **Estructura de Variables y Roles:** ¿Qué variables existen en el conjunto de datos relacional (Datasheets, Models, Wargear, Keywords, Costs, Abilities) y cuáles son sus roles analíticos?
3. **Calidad de Datos e Integridad del Parsing:** ¿Qué valores faltantes, inconsistencias de rango o formatos existen en los atributos (ej. `"6\""`, `"2+"`, `"-"`) y cómo se pueden interpretar sin pérdida de datos?
4. **Perfilado Univariado:** ¿Cómo se distribuyen las estadísticas básicas de las unidades (Resistencia, Heridas, Salvación, Movimiento, Liderazgo, Control de Objetivos, Costo en Puntos) en todas las datasheets?
5. **Asociaciones Bivariadas y Multivariadas:** ¿Qué atributos discriminan fuertemente a facciones específicas (ej. mayor Resistencia en Orks/Knights, mejores Salvaciones en Custodes/Space Marines)? ¿Existe multicolinealidad severa entre atributos (ej. Resistencia vs Heridas)?
6. **Ingeniería de Variables del Dominio:** ¿Pueden métricas derivadas como el *Índice de Durabilidad*, la *Eficiencia de Puntos por Herida*, la *Versatilidad de Equipamiento* o el *Ratio de Dominancia a Distancia* proveer señales más fuertes sobre la facción?
7. **Riesgos de Fuga de Información (Data Leakage):** ¿Qué atributos (tales como palabras clave explícitas de la facción) causarían fuga severa de información durante el entrenamiento y deben ser excluidos o sanitizados?
""")

# ---------------------------------------------------------
# CEDA 3: Configuración y Reproducibilidad
# ---------------------------------------------------------
add_md("""---
### 3. Configuración del Entorno y Reproducibilidad
Agrupamos las importaciones de paquetes, configuramos los estilos visuales con Seaborn/Matplotlib, ajustamos las opciones de despliegue de pandas y fijamos una semilla aleatoria para operaciones estocásticas.
""")

add_code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
import warnings

# Fijar semilla aleatoria para reproducibilidad
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# Configurar parámetros de visualización
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["axes.labelsize"] = 12

# Configurar opciones de pandas
pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
pd.set_option("display.float_format", lambda x: "%.2f" % x)

warnings.filterwarnings("ignore")
print("Entorno inicializado correctamente.")
""")

# ---------------------------------------------------------
# CEDA 4: Carga e Integración Relacional de Datos
# ---------------------------------------------------------
add_md("""---
### 4. Carga de Fuentes y Construcción del Dataset
El conjunto de datos proviene de exportaciones de Wahapedia estructuradas relacionalmente según `diagrama.sql`. Cargamos las tablas principales:
- `Datasheets.csv`: Registros primarios de unidades (`id`, `name`, `faction_id`, `role`, `loadout`, etc.)
- `Factions.csv`: Mapeo de `faction_id` a `name`
- `DS_Models.csv`: Atributos a nivel de modelo (`M`, `T`, `Sv`, `inv_sv`, `W`, `Ld`, `OC`)
- `DS_Wargear.csv`: Atributos de armas y equipamiento (`range`, `A`, `BS_WS`, `S`, `AP`, `D`, tipo de arma)
- `DS_Keywords.csv`: Palabras clave de unidades (ej. Infantry, Character, Vehicle, Fly)
- `DS_Model Costs.csv`: Costo en puntos de las unidades
- `DS_Abilities.csv`: Habilidades de las unidades
""")

add_code("""# Definir rutas relativas de los datos
FACTIONS_PATH = "importantes/Wahapedia Data Export - Factions.csv"
DATASHEETS_PATH = "importantes/Wahapedia Data Export - Datasheets.csv"
MODELS_PATH = "Wahapedia Data Export - DS_Models.csv"
WARGEAR_PATH = "Wahapedia Data Export - DS_Wargear.csv"
KEYWORDS_PATH = "Wahapedia Data Export - DS_Keywords.csv"
COSTS_PATH = "Wahapedia Data Export - DS_Model Costs.csv"
ABILITIES_PATH = "importantes/Wahapedia Data Export - DS_Abilities.csv"

# Leer archivos CSV principales
df_factions = pd.read_csv(FACTIONS_PATH)
df_datasheets = pd.read_csv(DATASHEETS_PATH)
df_models = pd.read_csv(MODELS_PATH)
df_wargear = pd.read_csv(WARGEAR_PATH)
df_keywords = pd.read_csv(KEYWORDS_PATH)
df_costs = pd.read_csv(COSTS_PATH)
df_abilities = pd.read_csv(ABILITIES_PATH)

print(f"Total de Datasheets cargadas: {len(df_datasheets)}")
print(f"Total de Facciones cargadas: {len(df_factions)}")
print(f"Total de registros de modelos cargados: {len(df_models)}")
print(f"Total de registros de equipamiento cargados: {len(df_wargear)}")
print(f"Total de registros de palabras clave cargados: {len(df_keywords)}")
""")

# ---------------------------------------------------------
# CEDA 5: Limpieza y Parsing de Atributos
# ---------------------------------------------------------
add_md("""### 4.1 Parsing de Atributos y Agregación a Nivel de Datasheet
Los atributos en Warhammer 40K están registrados en notación de juego de mesa (ej., Movimiento `"6\""`, Salvación `"3+"`, Liderazgo `"7+"`). Implementamos funciones de parsing del dominio para convertir estas cadenas en valores numéricos continuos:
- `M`: Movimiento en pulgadas (`"6\""` -> `6.0`).
- `T`: Resistencia (Toughness) entera.
- `Sv`: Objetivo de Salvación (`"3+"` -> `3.0`).
- `inv_sv`: Salvación Invulnerable (`"4+"` -> `4.0`, nulo/`"-"` -> `7.0` para sin salvación).
- `W`: Heridas (Wounds) enteras.
- `Ld`: Objetivo de Liderazgo (`"7+"` -> `7.0`).
- `OC`: Control de Objetivos entero.
""")

add_code("""def parse_stat(val):
    if pd.isna(val) or val == "-" or str(val).strip() == "":
        return np.nan
    val_str = str(val).replace('"', '').replace('+', '').strip()
    try:
        return float(val_str)
    except ValueError:
        return np.nan

# Limpiar y convertir atributos de modelos
df_models_clean = df_models.copy()
for col in ['M', 'T', 'Sv', 'inv_sv', 'W', 'Ld', 'OC']:
    df_models_clean[col + '_num'] = df_models_clean[col].apply(parse_stat)

# Agregar atributos por datasheet (promedio y máximo entre modelos de la unidad)
model_aggs = df_models_clean.groupby('datasheet_id').agg(
    M_mean=('M_num', 'mean'),
    T_mean=('T_num', 'mean'),
    Sv_mean=('Sv_num', 'mean'),
    inv_sv_min=('inv_sv_num', 'min'),
    W_mean=('W_num', 'mean'),
    W_max=('W_num', 'max'),
    Ld_mean=('Ld_num', 'mean'),
    OC_mean=('OC_num', 'mean'),
    num_models_defined=('line', 'count')
).reset_index()

# Parsear Costo en Puntos desde DS_Model Costs
def parse_cost(val):
    if pd.isna(val):
        return np.nan
    match = re.search(r'(\d+)\s*pts', str(val), re.IGNORECASE)
    if match:
        return float(match.group(1))
    try:
        return float(str(val).strip())
    except ValueError:
        return np.nan

df_costs['cost_num'] = df_costs['cost'].apply(parse_cost)
cost_aggs = df_costs.groupby('datasheet_id').agg(
    cost_min=('cost_num', 'min'),
    cost_mean=('cost_num', 'mean'),
    cost_max=('cost_num', 'max')
).reset_index()

# Agregar atributos de Equipamiento por datasheet
df_wargear['is_ranged'] = df_wargear['range'].apply(lambda r: 1 if pd.notna(r) and r != 'Melee' and r != '-' else 0)
df_wargear['is_melee'] = df_wargear['range'].apply(lambda r: 1 if r == 'Melee' else 0)

wargear_aggs = df_wargear.groupby('datasheet_id').agg(
    total_weapons=('line', 'count'),
    ranged_weapons=('is_ranged', 'sum'),
    melee_weapons=('is_melee', 'sum')
).reset_index()

# Agregar Palabras Clave Generales (para evitar fuga de datos, excluimos palabras clave explícitas de facción)
general_keywords = df_keywords[df_keywords['is_faction_keyword'] == False]
keyword_aggs = general_keywords.groupby('datasheet_id').agg(
    keyword_count=('keyword', 'nunique'),
    has_infantry=('keyword', lambda s: int('Infantry' in s.values)),
    has_character=('keyword', lambda s: int('Character' in s.values)),
    has_vehicle=('keyword', lambda s: int('Vehicle' in s.values)),
    has_monster=('keyword', lambda s: int('Monster' in s.values)),
    has_fly=('keyword', lambda s: int('Fly' in s.values)),
    has_mounted=('keyword', lambda s: int('Mounted' in s.values))
).reset_index()

print("Rutinas de parsing y agregación completadas.")
""")

# ---------------------------------------------------------
# CEDA 6: Unir Tabla Analítica Final
# ---------------------------------------------------------
add_md("""### 4.2 Consolidación de la Tabla Analítica Final
Unimos las estadísticas agregadas, costos, atributos de armas y palabras clave sobre `Datasheets`, incorporando el Nombre legible de la Facción desde `Factions`.
Cada fila en `df_analytical` representa exactamente **una observación de Datasheet**.
""")

add_code("""# Unión primaria sobre Datasheets
df_analytical = df_datasheets[['id', 'name', 'faction_id', 'role', 'legend']].rename(columns={'id': 'datasheet_id', 'name': 'unit_name'})

# Unir Facciones para obtener nombres de facción legibles
df_analytical = df_analytical.merge(df_factions[['id', 'name']].rename(columns={'id': 'faction_id', 'name': 'faction_name'}), on='faction_id', how='left')

# Unir agregaciones
df_analytical = df_analytical.merge(model_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(cost_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(wargear_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(keyword_aggs, on='datasheet_id', how='left')

# Imputar ceros para conteos faltantes
for col in ['total_weapons', 'ranged_weapons', 'melee_weapons', 'keyword_count', 'has_infantry', 'has_character', 'has_vehicle', 'has_monster', 'has_fly', 'has_mounted']:
    df_analytical[col] = df_analytical[col].fillna(0)

print(f"Dimensiones de la Tabla Analítica Final: {df_analytical.shape} (Filas: {len(df_analytical)})")
print(f"Datasheets únicas verificadas: {df_analytical['datasheet_id'].nunique()}")
df_analytical.head()
""")

# ---------------------------------------------------------
# CEDA 7: Inspección Estructural y Roles
# ---------------------------------------------------------
add_md("""---
### 5. Inspección Estructural y Roles Analíticos
Examinamos las dimensiones de la tabla, tipos de datos almacenados (dtypes de pandas), conteo de nulos y asignamos a cada columna su rol analítico explícito:
- **Identificador:** `datasheet_id`, `unit_name`
- **Variable Objetivo:** `faction_id` / `faction_name` (Categórica Nominal)
- **Variables Numéricas (Continuas):** `M_mean`, `T_mean`, `W_mean`, `cost_mean`
- **Variables Numéricas (Discretas):** `Sv_mean`, `inv_sv_min`, `Ld_mean`, `OC_mean`, `total_weapons`, `ranged_weapons`, `melee_weapons`, `keyword_count`
- **Variables Categóricas Nominales:** `role`, `legend`
- **Variables Binarias / Indicadores:** `has_infantry`, `has_character`, `has_vehicle`, `has_monster`, `has_fly`, `has_mounted`
""")

add_code("""# Mostrar resumen estructural del dataset
info_df = pd.DataFrame({
    'Tipo de Dato': df_analytical.dtypes,
    'No Nulos': df_analytical.notnull().sum(),
    'Nulos': df_analytical.isnull().sum(),
    '% Nulos': (df_analytical.isnull().sum() / len(df_analytical)) * 100,
    'Valores Únicos': df_analytical.nunique()
})

print("Resumen de Inspección Estructural y Roles Analíticos:")
info_df
""")

# ---------------------------------------------------------
# CEDA 8: Auditoría de Calidad de Datos
# ---------------------------------------------------------
add_md("""---
### 6. Auditoría de Calidad de Datos
Realizamos verificaciones de calidad específicas del dominio:
1. **Auditoría de Valores Faltantes:** Identificar nulos en atributos clave (ej. datasheets virtuales o sin modelos).
2. **Auditoría de Duplicados:** Verificar que no existan datasheets duplicadas ni IDs de unidad repetidos.
3. **Validación de Rangos y Valores Atípicos:** Comprobar que los atributos se encuentren dentro de los límites válidos de Warhammer 40K 10ma Edición:
   - Resistencia $T \\in [1, 16]$
   - Heridas $W \\in [1, 60]$
   - Salvación $Sv \\in [2, 6]$
   - Movimiento $M \\in [0, 24]$
   - Liderazgo $Ld \\in [4, 10]$
   - Control de Objetivos $OC \\in [0, 20]$
""")

add_code("""# 1. Verificación de duplicados
duplicate_rows = df_analytical.duplicated(subset=['datasheet_id']).sum()
print(f"IDs de Datasheet Duplicados: {duplicate_rows}")

# 2. Estadísticas descriptivas de atributos numéricos clave para verificar límites
num_cols = ['M_mean', 'T_mean', 'Sv_mean', 'inv_sv_min', 'W_mean', 'W_max', 'Ld_mean', 'OC_mean', 'cost_mean']
df_analytical[num_cols].describe()
""")

add_md("""**Interpretación de la Calidad de los Datos:**
- Existen cero registros de datasheets duplicados.
- Los atributos principales muestran valores realistas que se ajustan a las reglas de Warhammer 40K 10ma Edición:
  - La Resistencia varía desde 2.0 (grots/gaunts débiles) hasta 14.0+ (Titanes/Knights superpesados).
  - Las Heridas alcanzan hasta 60 en modelos titánicos.
  - Las Salvaciones están entre 2+ y 6+.
- Las datasheets con datos de modelo faltantes corresponden a entradas virtuales o marcadores de destacamentos secundarios, los cuales se imputarán o filtrarán durante el preprocesamiento para el modelado.
""")

# ---------------------------------------------------------
# CEDA 9: Análisis de la Variable Objetivo y Baseline
# ---------------------------------------------------------
add_md("""---
### 7. Análisis de la Variable Objetivo y Baseline Ingenuo
Examinamos la distribución de `faction_name` (`faction_id`), evaluando el balance entre las 25 facciones.

**Baseline Ingenuo de Clase Mayoritaria:**
Un modelo baseline simple que predice la facción más frecuente (`Space Marines`, `SM`) para todas las observaciones.
""")

add_code("""# Distribución de frecuencia del objetivo
faction_counts = df_analytical['faction_name'].value_counts()
faction_props = df_analytical['faction_name'].value_counts(normalize=True) * 100

target_df = pd.DataFrame({
    'Cantidad de Unidades': faction_counts,
    'Porcentaje (%)': faction_props
})

# Calcular Baseline Ingenuo
majority_faction = faction_counts.index[0]
majority_count = faction_counts.iloc[0]
majority_acc = (majority_count / len(df_analytical)) * 100

print(f"Facción Mayoritaria: '{majority_faction}' con {majority_count} unidades.")
print(f"Exactitud del Baseline Ingenuo (prediciendo clase mayoritaria): {majority_acc:.2f}%")

# Gráfico de distribución de clases objetivo
plt.figure(figsize=(14, 7))
ax = sns.barplot(x=faction_counts.values, y=faction_counts.index, palette="viridis")
plt.title("Distribución de la Variable Objetivo: Cantidad de Datasheets por Facción")
plt.xlabel("Cantidad de Datasheets")
plt.ylabel("Nombre de la Facción")

# Agregar anotaciones numéricas en las barras
for i, v in enumerate(faction_counts.values):
    ax.text(v + 1, i, f"{v} ({v/len(df_analytical)*100:.1f}%)", va='center', fontsize=9)

plt.tight_layout()
plt.show()

target_df
""")

add_md("""**Interpretación del Análisis del Objetivo:**
- **Desbalance de Clases:** La variable objetivo exhibe un desbalance sustancial. `Space Marines` (`SM`) representa la clase más numerosa con **271 datasheets (16.56%)**, seguida por `Genestealer Cults` (136 unidades) y `Astra Militarum` (128 unidades).
- **Clases Minoritarias:** Facciones reducidas como `Adeptus Titanicus` (4 unidades), `Unaligned Forces` (20 unidades) y `Leagues of Votann` (21 unidades) poseen una cantidad significativamente menor de datasheets.
- **Baseline Ingenuo:** Predecir siempre `Space Marines` obtiene una exactitud baseline del **16.56%**. Cualquier modelo de aprendizaje automático deberá superar significativamente este 16.56% y mantener F1-scores macro balanceados en facciones minoritarias.
""")

# ---------------------------------------------------------
# CEDA 10: Análisis Univariado
# ---------------------------------------------------------
add_md("""---
### 8. Análisis Univariado de Atributos
Analizamos la forma de la distribución, medidas de tendencia central, dispersión y valores extremos para los atributos numéricos continuos clave.
""")

add_code("""fig, axes = plt.subplots(3, 2, figsize=(15, 12))

features_to_plot = [
    ('T_mean', 'Resistencia (T)', 'skyblue'),
    ('W_mean', 'Heridas (W)', 'salmon'),
    ('Sv_mean', 'Salvación de Armadura (Objetivo Sv)', 'lightgreen'),
    ('M_mean', 'Movimiento (M en pulgadas)', 'gold'),
    ('Ld_mean', 'Liderazgo (Objetivo Ld)', 'orchid'),
    ('cost_mean', 'Costo en Puntos (pts)', 'orange')
]

for idx, (col, title, color) in enumerate(features_to_plot):
    ax = axes[idx // 2, idx % 2]
    sns.histplot(df_analytical[col].dropna(), kde=True, ax=ax, color=color, bins=20)
    median_val = df_analytical[col].median()
    mean_val = df_analytical[col].mean()
    ax.axvline(median_val, color='red', linestyle='--', label=f'Mediana: {median_val:.1f}')
    ax.axvline(mean_val, color='blue', linestyle=':', label=f'Media: {mean_val:.1f}')
    ax.set_title(f'Distribución de {title}')
    ax.set_xlabel(title)
    ax.set_ylabel("Frecuencia")
    ax.legend()

plt.tight_layout()
plt.show()
""")

add_md("""**Hallazgos Univariados:**
- **Resistencia (T):** Distribución bimodal con picos en $T=4$ (infantería estándar Space Marine) y $T=9\text{--}10$ (vehículos ligeros/medianos).
- **Heridas (W):** Fuertemente sesgada a la derecha; la mayoría de las unidades de infantería tienen entre 1 y 3 Heridas, mientras que los vehículos pesados y monstruos escalan hasta 20-60 Heridas.
- **Salvación de Armadura (Sv):** Concentrada fuertemente en $3+$ y $4+$ (Space Marines y unidades élite), con infantería más frágil en $5+$ y armaduras superpesadas en $2+$.
- **Liderazgo (Ld):** Centrada alrededor de $6+$ y $7+$. Un objetivo numérico menor indica mejor moral en el juego.
- **Costo en Puntos:** Asimetría positiva marcada con un costo mediano cercano a ~100 pts, extendiéndose a unidades titánicas de alto costo de >1000 pts.
""")

# ---------------------------------------------------------
# CEDA 11: Análisis Bivariado y Multivariado
# ---------------------------------------------------------
add_md("""---
### 9. Análisis Bivariado y Multivariado vs. Objetivo
Exploramos cómo varían los perfiles estadísticos entre las principales Facciones y evaluamos correlaciones e interacciones entre variables.
""")

add_code("""# Filtrar las 10 facciones con mayor cantidad de datasheets para gráficos claros
top10_factions = df_analytical['faction_name'].value_counts().head(10).index
df_top10 = df_analytical[df_analytical['faction_name'].isin(top10_factions)]

# 1. Diagrama de caja bivariado: Resistencia por Facción
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_top10, x='faction_name', y='T_mean', palette='Set2')
plt.xticks(rotation=45, ha='right')
plt.title('Distribución de Resistencia (T) en las 10 Principales Facciones')
plt.xlabel('Facción')
plt.ylabel('Resistencia (T)')
plt.tight_layout()
plt.show()

# 2. Diagrama de caja bivariado: Salvación por Facción
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_top10, x='faction_name', y='Sv_mean', palette='Set3')
plt.xticks(rotation=45, ha='right')
plt.title('Distribución de Salvación de Armadura (Objetivo Sv) en las 10 Principales Facciones')
plt.xlabel('Facción')
plt.ylabel('Objetivo de Salvación (Menor es Mejor Armadura)')
plt.tight_layout()
plt.show()
""")

add_md("""**Perspectivas Bivariadas:**
- **Discriminación por Resistencia:** Facciones como `Orks` y `Space Marines` muestran una mediana de Resistencia más alta ($T=5$ y $T=4\text{--}5$) en comparación con facciones como `Tyranids` o `Genestealer Cults`, donde la infantería comienza en $T=3$.
- **Discriminación por Salvación de Armadura:** `Space Marines` y `Chaos Space Marines` cuentan abrumadoramente con salvaciones de $3+$, mientras que facciones con hordas como `Astra Militarum` exhiben salvaciones medianas de $5+$.
""")

# ---------------------------------------------------------
# CEDA 12: Correlación de Atributos y Multicolinealidad
# ---------------------------------------------------------
add_md("""### 9.1 Matriz de Correlación y Multicolinealidad
Calculamos los coeficientes de correlación de Pearson entre las variables numéricas para identificar redundancias y relaciones colineales.
""")

add_code("""plt.figure(figsize=(10, 8))
corr_cols = ['M_mean', 'T_mean', 'Sv_mean', 'inv_sv_min', 'W_mean', 'Ld_mean', 'OC_mean', 'cost_mean', 'total_weapons', 'keyword_count']
corr_matrix = df_analytical[corr_cols].corr()

sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, linewidths=0.5)
plt.title("Matriz de Correlación de Características de Unidades")
plt.tight_layout()
plt.show()
""")

add_md("""**Interpretación de Correlación y Multicolinealidad:**
- **Resistencia ($T$) vs. Heridas ($W$):** Correlación positiva fuerte ($r \approx 0.65\text{--}0.75$). Las unidades con mayor Resistencia poseen casi universalmente mayores reservas de Heridas (ej. Tanques, Monstruos).
- **Costo en Puntos (`cost_mean`) vs. Heridas ($W$) y Resistencia ($T$):** Correlación fuerte con el costo de la unidad ($r > 0.70$). Una mayor durabilidad impulsa directamente un mayor costo en puntos en el juego.
- **Salvación ($Sv$) vs. Resistencia ($T$):** Correlación negativa moderada ($r \approx -0.45$). Una mejor armadura (menor objetivo numérico $Sv$) coincide con una mayor Resistencia.
""")

# ---------------------------------------------------------
# CEDA 13: Ingeniería Exploratoria de Variables
# ---------------------------------------------------------
add_md("""---
### 10. Ingeniería Exploratoria de Variables
Diseñamos 4 variables derivadas específicas del dominio adaptadas a las reglas de Warhammer 40K:

1. **Índice de Durabilidad ($T \times W / Sv$):** Combina Resistencia, Heridas totales y Salvación en una métrica unificada de salud efectiva. Valores más altos reflejan perfiles de vehículos/monstruos altamente resistentes.
2. **Ratio de Dominancia a Distancia (`ranged_weapons / total_weapons`):** Captura si una unidad está especializada en combate a distancia o cuerpo a cuerpo (crucial para diferenciar Tau/Astra Militarum de World Eaters/Orks).
3. **Eficiencia de Puntos por Herida (`cost_mean / W_mean`):** Mide el costo en puntos por cada wound/herida, destacando unidades de élite vs. cuerpos económicos de horda.
4. **Índice de Versatilidad de Armas (`total_weapons / keyword_count`):** Cuantifica la densidad de armas en relación con las palabras clave de la unidad.
""")

add_code("""df_fe = df_analytical.copy()

# 1. Índice de Durabilidad
df_fe['durability_index'] = (df_fe['T_mean'] * df_fe['W_mean']) / df_fe['Sv_mean'].clip(lower=2.0)

# 2. Ratio de Dominancia a Distancia
df_fe['ranged_dominance_ratio'] = df_fe['ranged_weapons'] / (df_fe['total_weapons'] + 1e-5)

# 3. Eficiencia de Puntos por Herida
df_fe['pts_per_wound'] = df_fe['cost_mean'] / (df_fe['W_mean'] + 1e-5)

# 4. Versatilidad de Armas
df_fe['weapon_versatility'] = df_fe['total_weapons'] / (df_fe['keyword_count'] + 1.0)

# Mostrar muestra de las variables creadas
df_fe[['unit_name', 'faction_name', 'T_mean', 'W_mean', 'Sv_mean', 'durability_index', 'ranged_dominance_ratio', 'pts_per_wound']].head(10)
""")

add_code("""# Evaluar la utilidad de las variables creadas en las facciones
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_fe[df_fe['faction_name'].isin(top10_factions)], x='faction_name', y='ranged_dominance_ratio', palette='magma')
plt.xticks(rotation=45, ha='right')
plt.title('Variable Creada: Ratio de Dominancia a Distancia por Facción')
plt.xlabel('Facción')
plt.ylabel('Ratio de Dominancia a Distancia (Armas a Distancia / Armas Totales)')
plt.tight_layout()
plt.show()
""")

add_md("""**Evaluación de la Ingeniería de Variables:**
- **Ratio de Dominancia a Distancia:** Separa claramente a facciones orientadas al disparo como `T'au Empire` (ratio cercano a $1.0$) de facciones de combate cuerpo a cuerpo como `World Eaters` u `Orks` (ratio más bajo, mayor presencia de armas cuerpo a cuerpo).
- **Índice de Durabilidad:** Amplifica exitosamente la separación entre unidades frágiles de infantería y vehículos titánicos, proveyendo señales no lineales más limpias para modelos de árboles o lineales.
""")

# ---------------------------------------------------------
# CEDA 14: Conclusiones, Limitaciones y Hoja de Ruta
# ---------------------------------------------------------
add_md("""---
### 11. Resumen de Hallazgos, Limitaciones y Hoja de Ruta para el Modelado

#### 11.1 Principales Hallazgos del EDA
1. **Distribución del Objetivo:** La variable objetivo `faction_id` contiene 25 clases con un desbalance notable. `Space Marines` es la clase mayoritaria (16.56%), estableciendo la exactitud del baseline ingenuo en **16.56%**.
2. **Señales Predictivas:** Estadísticas como Resistencia ($T$), Salvación ($Sv$), Movimiento ($M$) y la composición de armas muestran distribuciones diferenciadas y coherentes con el dominio entre facciones.
3. **Utilidad de Variables Creadas:** Las métricas derivadas como el *Ratio de Dominancia a Distancia* y el *Índice de Durabilidad* capturan eficazmente roles tácticos de combate alineados con la identidad de la facción.

#### 11.2 Calidad de Datos y Riesgos de Fuga de Información Detectados
- **Riesgo de Fuga de Información (Data Leakage):** Las palabras clave explícitas de facción (`is_faction_keyword == TRUE`, ej. `"Adeptus Astartes"`, `"Orks"`) deben excluirse strictly antes del entrenamiento para evitar una exactitud trivial e imprecisa del 100%.
- **Tratamiento de Valores Faltantes:** Las datasheets sin datos de modelo corresponden a registros virtuales o de destacamento. Se recomienda la imputación por la mediana agrupada según el rol de la unidad (`role`) durante el modelado.

#### 11.3 Hoja de Ruta para Preprocesamiento y Modelado
- **División del Dataset:** Utilizar **Validación Cruzada Estratificada ($K$-Fold)** para preservar la representación proporcional en las 25 facciones (especialmente en clases minoritarias como Titanicus o Votann).
- **Escalado y Codificación:** Aplicar `StandardScaler` o `RobustScaler` a variables numéricas continuas (`T`, `W`, `M`, `cost`, `durability_index`) y Codificación One-Hot / Target Encoding a los roles categóricos.
- **Modelos Candidatos:** Se recomiendan ensambles basados en árboles (Random Forest, XGBoost, LightGBM) debido a las interacciones no lineales entre estadísticas, junto con una Regresión Logística Multiclase regularizada como baseline.
""")

# Guardar archivo de notebook traducido
notebook_filename = "warhammer_40k_eda_es.ipynb"
with open(notebook_filename, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print(f"Se generó exitosamente '{notebook_filename}'.")
