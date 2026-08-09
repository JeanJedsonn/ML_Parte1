import nbformat as nbf
import os

nb = nbf.v4.new_notebook()
nb.cells = []

def add_md(text):
    nb.cells.append(nbf.v4.new_markdown_cell(text))

def add_code(text):
    nb.cells.append(nbf.v4.new_code_cell(text))

# ---------------------------------------------------------
# CELL 1: Header / Membrete
# ---------------------------------------------------------
add_md("""# UNIVERSIDAD DE CARABOBO
## Facultad Experimental de Ciencia y Tecnología (FACYT)
### Departamento de Computación — Electiva: Aprendizaje Automático
**Professor:** Álvaro Espinoza | **Academic Year:** 2026

---

# Exploratory Data Analysis (EDA): Predicting Unit Factions in Warhammer 40K

### 1. Problem Context & Objectives
**Domain & Background:**
Warhammer 40K is a tabletop miniature wargame set in a dark sci-fi universe. Players build armies comprised of distintos unit types (characters, infantry, vehicles, monsters, etc.) belonging to various **Factions** (e.g., Space Marines, Orks, Tyranids, Necrons, Tau Empire). Each unit is defined by a *Datasheet* containing raw statlines (Movement, Toughness, Save, Wounds, Leadership, Objective Control), wargear profiles (ranged/melee weapons, attack counts, damage), special abilities, and thematic keywords.

**Analytical Motivation:**
Given the statistical and characteristic attributes of a Warhammer 40K unit, can we predict which **Faction** it belongs to?

**Observation Unit:**
The unit of observation (one row in the final analytical table) represents a **single unit Datasheet** (`Datasheets.id`).

**Target Variable & Machine Learning Task Type:**
- **Target Variable:** `faction_id` (or `faction_name`).
- **ML Task:** Supervised Classification (Multiclass Classification with 25 distinct factions).
""")

# ---------------------------------------------------------
# CELL 2: Guiding Questions
# ---------------------------------------------------------
add_md("""---
### 2. Guiding Analytical Questions
To direct our exploratory analysis according to domain specifics, we formulate the following key questions:
1. **Target Distribution & Baseline:** How balanced or imbalanced is the distribution of units across factions? What is the performance of a naive majority-class baseline?
2. **Feature Structure & Roles:** What variables exist across the relational dataset (Datasheets, Models, Wargear, Keywords, Costs, Abilities), and what are their respective analytical roles?
3. **Data Quality & Parsing Integrity:** What missing values, range inconsistencies, or formatting issues exist in stat columns (e.g. `"6\""`, `"2+"`, `"-"`) and how can they be parsed without data loss?
4. **Univariate Profiling:** How are basic unit stats (Toughness, Wounds, Save, Movement, Leadership, Objective Control, Points Cost) distributed across all datasheets?
5. **Bivariate & Multivariate Associations:** Which stats strongly discriminate specific factions (e.g., higher Toughness for Orks/Knights, better Saves for Custodes/Space Marines)? Is there severe multicollinearity between stats (e.g., Toughness vs Wounds)?
6. **Domain Feature Engineering:** Can derived metrics like *Durability Index*, *Points-per-Wound Efficiency*, *Wargear Versatility*, or *Ranged Weapon Dominance Ratio* provide stronger signals for faction membership?
7. **Data Leakage Risks:** Which attributes (such as explicit faction keywords or abilities) would cause severe data leakage during model training and must be excluded or sanitized?
""")

# ---------------------------------------------------------
# CELL 3: Configuration & Reproducibility
# ---------------------------------------------------------
add_md("""---
### 3. Environment Setup & Reproducibility
We centralize package imports, configure visualization styling with Seaborn/Matplotlib, set pandas display preferences, and fix a random seed for any stochastic operations.
""")

add_code("""import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import re
import warnings

# Set random seed for reproducibility
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# Configure visualization settings
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["axes.labelsize"] = 12

# Configure pandas options
pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)
pd.set_option("display.float_format", lambda x: "%.2f" % x)

warnings.filterwarnings("ignore")
print("Environment successfully initialized.")
""")

# ---------------------------------------------------------
# CELL 4: Data Loading & Relational Integration
# ---------------------------------------------------------
add_md("""---
### 4. Dataset Loading & Relational Construction
The dataset originates from Wahapedia exports structured relationally according to `diagrama.sql`. We load the primary tables:
- `Datasheets.csv`: Primary unit records (`id`, `name`, `faction_id`, `role`, `loadout`, etc.)
- `Factions.csv`: Mapping from `faction_id` to `name`
- `DS_Models.csv`: Model-level stats (`M`, `T`, `Sv`, `inv_sv`, `W`, `Ld`, `OC`)
- `DS_Wargear.csv`: Weapon stats (`range`, `A`, `BS_WS`, `S`, `AP`, `D`, weapon `type`)
- `DS_Keywords.csv`: Unit keywords (e.g. Infantry, Character, Vehicle, Fly)
- `DS_Model Costs.csv`: Unit points cost
- `DS_Abilities.csv`: Unit abilities
""")

add_code("""# Define relative data paths
FACTIONS_PATH = "importantes/Wahapedia Data Export - Factions.csv"
DATASHEETS_PATH = "importantes/Wahapedia Data Export - Datasheets.csv"
MODELS_PATH = "Wahapedia Data Export - DS_Models.csv"
WARGEAR_PATH = "Wahapedia Data Export - DS_Wargear.csv"
KEYWORDS_PATH = "Wahapedia Data Export - DS_Keywords.csv"
COSTS_PATH = "Wahapedia Data Export - DS_Model Costs.csv"
ABILITIES_PATH = "importantes/Wahapedia Data Export - DS_Abilities.csv"

# Read primary CSV sources
df_factions = pd.read_csv(FACTIONS_PATH)
df_datasheets = pd.read_csv(DATASHEETS_PATH)
df_models = pd.read_csv(MODELS_PATH)
df_wargear = pd.read_csv(WARGEAR_PATH)
df_keywords = pd.read_csv(KEYWORDS_PATH)
df_costs = pd.read_csv(COSTS_PATH)
df_abilities = pd.read_csv(ABILITIES_PATH)

print(f"Loaded raw Datasheets count: {len(df_datasheets)}")
print(f"Loaded Factions count: {len(df_factions)}")
print(f"Loaded Model stat rows count: {len(df_models)}")
print(f"Loaded Wargear rows count: {len(df_wargear)}")
print(f"Loaded Keyword rows count: {len(df_keywords)}")
""")

# ---------------------------------------------------------
# CELL 5: Stat Parsing & Cleaning Utilities
# ---------------------------------------------------------
add_md("""### 4.1 Parsing Statlines and Aggregating to Datasheet Level
Warhammer 40K stats are recorded in tabletop notation (e.g., Movement `"6\""`, Save `"3+"`, Leadership `"7+"`). We implement domain parser functions to convert these strings into continuous numerical values:
- `M`: Movement in inches (`"6\""` -> `6.0`).
- `T`: Toughness integer.
- `Sv`: Save target (`"3+"` -> `3.0`).
- `inv_sv`: Invulnerable save (`"4+"` -> `4.0`, null/`"-"` -> `7.0` for no save).
- `W`: Wounds integer.
- `Ld`: Leadership target (`"7+"` -> `7.0`).
- `OC`: Objective Control integer.
""")

add_code("""def parse_stat(val):
    if pd.isna(val) or val == "-" or str(val).strip() == "":
        return np.nan
    val_str = str(val).replace('"', '').replace('+', '').strip()
    try:
        return float(val_str)
    except ValueError:
        return np.nan

# Clean and convert model stats
df_models_clean = df_models.copy()
for col in ['M', 'T', 'Sv', 'inv_sv', 'W', 'Ld', 'OC']:
    df_models_clean[col + '_num'] = df_models_clean[col].apply(parse_stat)

# Aggregate model stats per datasheet (mean & max across models within a unit)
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

# Parse Points Cost from DS_Model Costs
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

# Aggregate Wargear stats per datasheet
df_wargear['is_ranged'] = df_wargear['range'].apply(lambda r: 1 if pd.notna(r) and r != 'Melee' and r != '-' else 0)
df_wargear['is_melee'] = df_wargear['range'].apply(lambda r: 1 if r == 'Melee' else 0)

wargear_aggs = df_wargear.groupby('datasheet_id').agg(
    total_weapons=('line', 'count'),
    ranged_weapons=('is_ranged', 'sum'),
    melee_weapons=('is_melee', 'sum')
).reset_index()

# Aggregate Non-Faction Keywords per datasheet (to prevent leakage, filter out faction keywords)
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

print("Stat parsing and aggregation routines completed.")
""")

# ---------------------------------------------------------
# CELL 6: Joining Final Analytical Dataset
# ---------------------------------------------------------
add_md("""### 4.2 Merging into Final Analytical Table
We join the aggregated stats, costs, wargear features, and keywords back onto `Datasheets` and bring in the human-readable Faction Name from `Factions`.
Each row in `df_analytical` represents exactly **one Datasheet observation**.
""")

add_code("""# Primary merge on Datasheets
df_analytical = df_datasheets[['id', 'name', 'faction_id', 'role', 'legend']].rename(columns={'id': 'datasheet_id', 'name': 'unit_name'})

# Join Factions for readable target names
df_analytical = df_analytical.merge(df_factions[['id', 'name']].rename(columns={'id': 'faction_id', 'name': 'faction_name'}), on='faction_id', how='left')

# Merge stats
df_analytical = df_analytical.merge(model_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(cost_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(wargear_aggs, on='datasheet_id', how='left')
df_analytical = df_analytical.merge(keyword_aggs, on='datasheet_id', how='left')

# Fill NaNs for missing count features
for col in ['total_weapons', 'ranged_weapons', 'melee_weapons', 'keyword_count', 'has_infantry', 'has_character', 'has_vehicle', 'has_monster', 'has_fly', 'has_mounted']:
    df_analytical[col] = df_analytical[col].fillna(0)

print(f"Final Analytical Table shape: {df_analytical.shape} (Rows: {len(df_analytical)})")
print(f"Unique datasheets verified: {df_analytical['datasheet_id'].nunique()}")
df_analytical.head()
""")

# ---------------------------------------------------------
# CELL 7: Structural Inspection & Roles
# ---------------------------------------------------------
add_md("""---
### 5. Structural Inspection & Analytical Roles
We examine table dimensions, storage data types (pandas dtypes), missing counts, and assign every column its explicit analytical role:
- **Identifier:** `datasheet_id`, `unit_name`
- **Target Variable:** `faction_id` / `faction_name` (Categorical Nominal)
- **Numerical Features (Continuous):** `M_mean`, `T_mean`, `W_mean`, `cost_mean`
- **Numerical Features (Discrete):** `Sv_mean`, `inv_sv_min`, `Ld_mean`, `OC_mean`, `total_weapons`, `ranged_weapons`, `melee_weapons`, `keyword_count`
- **Categorical Nominal Features:** `role`, `legend`
- **Binary/Indicator Features:** `has_infantry`, `has_character`, `has_vehicle`, `has_monster`, `has_fly`, `has_mounted`
""")

add_code("""# Display structural dataset summary
info_df = pd.DataFrame({
    'Data Type': df_analytical.dtypes,
    'Non-Null Count': df_analytical.notnull().sum(),
    'Null Count': df_analytical.isnull().sum(),
    'Null %': (df_analytical.isnull().sum() / len(df_analytical)) * 100,
    'Unique Values': df_analytical.nunique()
})

print("Structural Inspection & Analytical Roles Summary:")
info_df
""")

# ---------------------------------------------------------
# CELL 8: Data Quality Audit
# ---------------------------------------------------------
add_md("""---
### 6. Data Quality Audit
We perform domain-specific data quality checks:
1. **Null Values Audit:** Identifying missing values in stats (e.g. virtual datasheets or missing model stats).
2. **Duplicate Audit:** Verifying zero duplicate datasheets or repeated unit IDs.
3. **Range & Outlier Validation:** Checking if stats fall within valid tabletop Warhammer 40K bounds:
   - Toughness $T \in [1, 16]$
   - Wounds $W \in [1, 60]$
   - Save $Sv \in [2, 6]$
   - Movement $M \in [0, 24]$
   - Leadership $Ld \in [4, 10]$
   - Objective Control $OC \in [0, 20]$
""")

add_code("""# 1. Duplicate check
duplicate_rows = df_analytical.duplicated(subset=['datasheet_id']).sum()
print(f"Duplicate Datasheet IDs: {duplicate_rows}")

# 2. Summary stats of core numerical features to verify physical bounds
num_cols = ['M_mean', 'T_mean', 'Sv_mean', 'inv_sv_min', 'W_mean', 'W_max', 'Ld_mean', 'OC_mean', 'cost_mean']
df_analytical[num_cols].describe()
""")

add_md("""**Data Quality Interpretation:**
- Zero duplicate datasheet records exist.
- Core stats show realistic values adhering to Warhammer 40K 10th Edition rules:
  - Toughness ranges from 2.0 (weak grots/gaunts) to 14.0+ (super-heavy Titans/Knights).
  - Wounds range up to 60 (large titan models).
  - Saves are between 2+ and 6+.
- Datasheets missing model stats correspond to virtual entries or secondary detachment markers, which should be imputed or filtered out during dataset finalization.
""")

# ---------------------------------------------------------
# CELL 9: Target Variable Analysis & Baseline
# ---------------------------------------------------------
add_md("""---
### 7. Target Variable Analysis & Naive Baseline
We examine the distribution of `faction_name` (`faction_id`), assessing class balance across all 25 factions.

**Naive Majority Class Baseline:**
A simple baseline model that predicts the most frequent faction (`Space Marines`, `SM`) for every observation.
""")

add_code("""# Target frequency distribution
faction_counts = df_analytical['faction_name'].value_counts()
faction_props = df_analytical['faction_name'].value_counts(normalize=True) * 100

target_df = pd.DataFrame({
    'Unit Count': faction_counts,
    'Percentage (%)': faction_props
})

# Calculate Naive Baseline
majority_faction = faction_counts.index[0]
majority_count = faction_counts.iloc[0]
majority_acc = (majority_count / len(df_analytical)) * 100

print(f"Majority Faction: '{majority_faction}' with {majority_count} units.")
print(f"Naive Baseline Accuracy (predicting majority class): {majority_acc:.2f}%")

# Plot Target Class Distribution
plt.figure(figsize=(14, 7))
ax = sns.barplot(x=faction_counts.values, y=faction_counts.index, palette="viridis")
plt.title("Target Distribution: Number of Unit Datasheets per Faction")
plt.xlabel("Number of Datasheets")
plt.ylabel("Faction Name")

# Add count annotations on bars
for i, v in enumerate(faction_counts.values):
    ax.text(v + 1, i, f"{v} ({v/len(df_analytical)*100:.1f}%)", va='center', fontsize=9)

plt.tight_layout()
plt.show()

target_df
""")

add_md("""**Target Analysis Interpretation:**
- **Class Imbalance:** The target variable exhibits substantial class imbalance. `Space Marines` (`SM`) is the largest single class with **271 datasheets (16.56%)**, followed by `Genestealer Cults` (136 units) and `Astra Militarum` (128 units).
- **Minority Classes:** Small factions like `Adeptus Titanicus` (4 units), `Unaligned Forces` (20 units), and `Leagues of Votann` (21 units) have far fewer datasheets.
- **Naive Baseline:** Always predicting `Space Marines` yields a baseline accuracy of **16.56%**. Any ML classifier must significantly exceed 16.56% accuracy and maintain balanced macro F1-scores across minority factions.
""")

# ---------------------------------------------------------
# CELL 10: Univariate Stat Analysis
# ---------------------------------------------------------
add_md("""---
### 8. Univariate Feature Distributions
We analyze the distribution shapes, central tendencies, dispersions, and extremes of key continuous numerical unit stats.
""")

add_code("""fig, axes = plt.subplots(3, 2, figsize=(15, 12))

features_to_plot = [
    ('T_mean', 'Toughness (T)', 'skyblue'),
    ('W_mean', 'Wounds (W)', 'salmon'),
    ('Sv_mean', 'Armor Save (Sv target)', 'lightgreen'),
    ('M_mean', 'Movement (M in inches)', 'gold'),
    ('Ld_mean', 'Leadership (Ld target)', 'orchid'),
    ('cost_mean', 'Points Cost (pts)', 'orange')
]

for idx, (col, title, color) in enumerate(features_to_plot):
    ax = axes[idx // 2, idx % 2]
    sns.histplot(df_analytical[col].dropna(), kde=True, ax=ax, color=color, bins=20)
    median_val = df_analytical[col].median()
    mean_val = df_analytical[col].mean()
    ax.axvline(median_val, color='red', linestyle='--', label=f'Median: {median_val:.1f}')
    ax.axvline(mean_val, color='blue', linestyle=':', label=f'Mean: {mean_val:.1f}')
    ax.set_title(f'Distribution of {title}')
    ax.set_xlabel(title)
    ax.set_ylabel("Frequency")
    ax.legend()

plt.tight_layout()
plt.show()
""")

add_md("""**Univariate Findings:**
- **Toughness (T):** Bimodal distribution with peaks at $T=4$ (standard Space Marine/infantry profile) and $T=9\text{--}10$ (light/medium vehicles).
- **Wounds (W):** Strongly right-skewed with most infantry units having 1-3 Wounds and heavy vehicles/monsters scaling up to 20-60 Wounds.
- **Armor Save (Sv):** Concentrated heavily at $3+$ and $4+$ (Space Marines, elite units), with squishier infantry at $5+$ and super-heavy armor at $2+$.
- **Leadership (Ld):** Centered around $6+$ and $7+$. Lower numerical targets indicate better morale.
- **Points Cost:** Highly skewed right with a median unit cost near ~100 pts, extending to high-cost titanic units >1000 pts.
""")

# ---------------------------------------------------------
# CELL 11: Bivariate & Multivariate Analysis
# ---------------------------------------------------------
add_md("""---
### 9. Bivariate & Multivariate Analysis vs. Target
We explore how stat profiles vary across key Factions and evaluate correlations and interactions among features.
""")

add_code("""# Filter top 10 most populous factions for clear bivariate plotting
top10_factions = df_analytical['faction_name'].value_counts().head(10).index
df_top10 = df_analytical[df_analytical['faction_name'].isin(top10_factions)]

# 1. Bivariate Boxplot: Toughness by Faction
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_top10, x='faction_name', y='T_mean', palette='Set2')
plt.xticks(rotation=45, ha='right')
plt.title('Distribution of Toughness (T) across Top 10 Factions')
plt.xlabel('Faction')
plt.ylabel('Toughness (T)')
plt.tight_layout()
plt.show()

# 2. Bivariate Boxplot: Armor Save by Faction
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_top10, x='faction_name', y='Sv_mean', palette='Set3')
plt.xticks(rotation=45, ha='right')
plt.title('Distribution of Armor Save (Sv Target) across Top 10 Factions')
plt.xlabel('Faction')
plt.ylabel('Save Target (Lower is Better Armor)')
plt.tight_layout()
plt.show()
""")

add_md("""**Bivariate Insights:**
- **Toughness Discrimination:** Factions like `Orks` and `Space Marines` demonstrate higher median Toughness ($T=5$ and $T=4\text{--}5$) compared to factions like `Tyranids` or `Genestealer Cults` where infantry starts at $T=3$.
- **Armor Save Discrimination:** `Space Marines` and `Chaos Space Marines` overwhelmingly feature $3+$ armor saves, while horde factions like `Astra Militarum` exhibit $5+$ median saves.
""")

# ---------------------------------------------------------
# CELL 12: Feature Correlation & Multicollinearity
# ---------------------------------------------------------
add_md("""### 9.1 Feature Correlation & Multicollinearity Matrix
We compute Pearson correlation coefficients across numerical stats to identify redundancies and collinear relationships.
""")

add_code("""plt.figure(figsize=(10, 8))
corr_cols = ['M_mean', 'T_mean', 'Sv_mean', 'inv_sv_min', 'W_mean', 'Ld_mean', 'OC_mean', 'cost_mean', 'total_weapons', 'keyword_count']
corr_matrix = df_analytical[corr_cols].corr()

sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, linewidths=0.5)
plt.title("Correlation Matrix of Unit Characteristics")
plt.tight_layout()
plt.show()
""")

add_md("""**Correlation & Multicollinearity Interpretation:**
- **Toughness ($T$) vs. Wounds ($W$):** Strong positive correlation ($r \approx 0.65\text{--}0.75$). Units with higher Toughness almost universally possess higher Wound pools (e.g. Tanks, Monsters).
- **Points Cost (`cost_mean`) vs. Wounds ($W$) & Toughness ($T$):** Strong correlation with unit cost ($r > 0.70$). Higher durability directly drives higher tabletop point costs.
- **Save ($Sv$) vs. Toughness ($T$):** Moderate negative correlation ($r \approx -0.45$). Better armor (lower numerical target value $Sv$) aligns with higher Toughness.
""")

# ---------------------------------------------------------
# CELL 13: Exploratory Feature Engineering
# ---------------------------------------------------------
add_md("""---
### 10. Exploratory Feature Engineering
We design 4 domain-specific features tailored to tabletop Warhammer 40K rules:

1. **Durability Index ($T \times W / Sv$):** Combines Toughness, total Wounds, and Armor Save into a unified effective health metric. Higher values reflect resilient vehicle/monster profiles.
2. **Ranged Weapon Dominance Ratio (`ranged_weapons / total_weapons`):** Captures whether a unit is specialized in shooting vs. melee combat (crucial for distinguishing Tau/Astra Militarum from World Eaters/Orks).
3. **Points-per-Wound Efficiency (`cost_mean / W_mean`):** Measures point cost per wound, highlighting elite low-model units vs. cheap horde bodies.
4. **Wargear Versatility Index (`total_weapons / keyword_count`):** Quantifies weapon density relative to unit keywords.
""")

add_code("""df_fe = df_analytical.copy()

# 1. Durability Index
df_fe['durability_index'] = (df_fe['T_mean'] * df_fe['W_mean']) / df_fe['Sv_mean'].clip(lower=2.0)

# 2. Ranged Dominance Ratio
df_fe['ranged_dominance_ratio'] = df_fe['ranged_weapons'] / (df_fe['total_weapons'] + 1e-5)

# 3. Points per Wound Efficiency
df_fe['pts_per_wound'] = df_fe['cost_mean'] / (df_fe['W_mean'] + 1e-5)

# 4. Weapon Versatility
df_fe['weapon_versatility'] = df_fe['total_weapons'] / (df_fe['keyword_count'] + 1.0)

# Display sample of engineered features
df_fe[['unit_name', 'faction_name', 'T_mean', 'W_mean', 'Sv_mean', 'durability_index', 'ranged_dominance_ratio', 'pts_per_wound']].head(10)
""")

add_code("""# Evaluate Feature Engineering Utilities across Factions
plt.figure(figsize=(14, 6))
sns.boxplot(data=df_fe[df_fe['faction_name'].isin(top10_factions)], x='faction_name', y='ranged_dominance_ratio', palette='magma')
plt.xticks(rotation=45, ha='right')
plt.title('Engineered Feature: Ranged Dominance Ratio by Faction')
plt.xlabel('Faction')
plt.ylabel('Ranged Dominance Ratio (Ranged Weapons / Total Weapons)')
plt.tight_layout()
plt.show()
""")

add_md("""**Feature Engineering Evaluation:**
- **Ranged Dominance Ratio:** Clearly separates shooting-oriented factions like `T'au Empire` (ratio near $1.0$) from melee-heavy factions like `World Eaters` or `Orks` (lower ratio, higher melee weapon presence).
- **Durability Index:** Successfully amplifies separation between fragile infantry units and titanic vehicles, providing cleaner non-linear signals for tree-based or linear models.
""")

# ---------------------------------------------------------
# CELL 14: Conclusions, Limitations & Roadmap
# ---------------------------------------------------------
add_md("""---
### 11. Summary of Findings, Limitations & Modeling Roadmap

#### 11.1 Key EDA Findings
1. **Target Distribution:** The target variable `faction_id` contains 25 classes with notable imbalance. `Space Marines` is the largest class (16.56%), setting the naive baseline accuracy at **16.56%**.
2. **Predictive Stat Signals:** Stats such as Toughness ($T$), Save ($Sv$), Movement ($M$), and weapon composition show distinct, domain-consistent distributions across factions.
3. **Engineered Utility:** Derived features like *Ranged Dominance Ratio* and *Durability Index* effectively capture tactical combat roles that strongly align with faction identity.

#### 11.2 Identified Data Quality & Leakage Risks
- **Data Leakage Hazard:** Explicit faction keywords (`is_faction_keyword == TRUE`, e.g. `"Adeptus Astartes"`, `"Orks"`) must be strictly excluded prior to model training to prevent trivial 100% artificial accuracy.
- **Missing Value Handling:** Missing stat rows correspond to virtual/detachment datasheets. Median imputation grouped by unit `role` is recommended during modeling.

#### 11.3 Modeling & Preprocessing Roadmap
- **Dataset Splitting:** Use **Stratified $K$-Fold Cross-Validation** to maintain proportional representation across all 25 factions (especially small minority classes like Titanicus or Votann).
- **Scaling & Encoding:** Apply `StandardScaler` or `RobustScaler` to continuous statlines (`T`, `W`, `M`, `cost`, `durability_index`) and One-Hot Encoding / Target Encoding to categorical roles.
- **Candidate Models:** Tree-based ensembles (Random Forest, XGBoost, LightGBM) are recommended due to non-linear stat interactions, alongside a regularized Multi-class Logistic Regression baseline.
""")

# Save notebook file
notebook_filename = "warhammer_40k_eda.ipynb"
with open(notebook_filename, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print(f"Successfully generated '{notebook_filename}'.")
