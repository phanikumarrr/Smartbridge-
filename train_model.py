import os
import pickle
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score

# Set seed for reproducibility
np.random.seed(101)

# Ensure directories exist
os.makedirs('data', exist_ok=True)
os.makedirs('models', exist_ok=True)
os.makedirs('static/plots', exist_ok=True)

print("Starting custom Data Pipeline for Global Human Prosperity Predictor...")

# 1. Dataset Collection (Fallback to synthetic if network issue)
DATA_URL = "https://raw.githubusercontent.com/Rogerio-mack/Visualizacao-de-Dados-em-Python/main/data/Life_Expectancy_Data.csv"
raw_data_path = os.path.join('data', 'raw_life_expectancy.csv')

try:
    print(f"Downloading dataset from {DATA_URL}...")
    response = requests.get(DATA_URL, timeout=10)
    response.raise_for_status()
    with open(raw_data_path, 'wb') as f:
        f.write(response.content)
    print("Dataset downloaded successfully.")
except Exception as e:
    print(f"Failed to download dataset: {e}")
    print("Falling back to generating a realistic synthetic Prosperity dataset...")
    # Generate high-quality realistic dataset if offline
    countries = [
        ("Switzerland", "Developed", 83.5, 16.5, 13.9, 85000, 0.967),
        ("Norway", "Developed", 83.0, 16.0, 13.0, 78000, 0.966),
        ("Iceland", "Developed", 82.7, 15.8, 12.8, 65000, 0.959),
        ("Germany", "Developed", 81.2, 15.0, 14.1, 58000, 0.950),
        ("United States", "Developed", 78.2, 16.3, 13.7, 69000, 0.927),
        ("Japan", "Developed", 84.8, 15.2, 12.5, 43000, 0.925),
        ("United Kingdom", "Developed", 80.9, 16.6, 12.9, 47000, 0.940),
        ("Australia", "Developed", 83.2, 17.0, 12.7, 54000, 0.946),
        ("Canada", "Developed", 81.7, 16.1, 13.1, 51000, 0.935),
        ("Singapore", "Developed", 82.8, 16.2, 11.5, 95000, 0.949),
        ("Brazil", "Developing", 76.2, 14.2, 8.1, 15000, 0.760),
        ("China", "Developing", 78.2, 14.0, 8.5, 18000, 0.788),
        ("India", "Developing", 67.2, 11.5, 6.7, 7200, 0.644),
        ("South Africa", "Developing", 65.3, 13.6, 10.2, 13000, 0.713),
        ("Russia", "Developing", 72.8, 15.8, 12.1, 28000, 0.822),
        ("Mexico", "Developing", 74.8, 14.9, 8.8, 19000, 0.758),
        ("Nigeria", "Developing", 53.5, 10.1, 6.2, 5000, 0.548),
        ("Pakistan", "Developing", 66.1, 8.7, 4.5, 4800, 0.540),
        ("Bangladesh", "Developing", 73.0, 11.9, 6.2, 6500, 0.670),
        ("Kenya", "Developing", 62.1, 10.7, 6.6, 4500, 0.575),
        ("Ethiopia", "Developing", 65.0, 9.7, 2.9, 2500, 0.498),
        ("Afghanistan", "Developing", 62.5, 10.2, 3.0, 1600, 0.462),
    ]
    synthetic_records = []
    for _ in range(25):
        for name, status, le, eys, mys, gni, hdi in countries:
            noise_le = np.random.normal(0, 1.2)
            noise_eys = np.random.normal(0, 0.7)
            noise_mys = np.random.normal(0, 0.4)
            noise_gni = np.random.normal(0, gni * 0.07)
            
            c_le = np.clip(le + noise_le, 45, 90)
            c_eys = np.clip(eys + noise_eys, 3, 22)
            c_mys = np.clip(mys + noise_mys, 1, 16)
            c_gni = np.clip(gni + noise_gni, 400, 130000)
            
            lei = (c_le - 20) / 65
            eysi = c_eys / 18
            mysi = c_mys / 15
            ei = (eysi + mysi) / 2
            ii = (np.log(c_gni) - np.log(100)) / (np.log(75000) - np.log(100))
            c_hdi = (lei * ei * ii) ** (1/3)
            c_hdi = np.clip(c_hdi + np.random.normal(0, 0.012), 0.3, 0.99)
            
            synthetic_records.append([name, status, c_le, c_eys, c_mys, c_gni, c_hdi])
            
    df_syn = pd.DataFrame(synthetic_records, columns=['Country', 'Status', 'Life Expectancy', 'Expected Years of Schooling', 'Mean Years of Schooling', 'GNI per Capita', 'Prosperity Score'])
    df_syn.to_csv(raw_data_path, index=False)
    print("Synthetic dataset generated successfully.")

# 2. Data Preprocessing
print("Preprocessing dataset...")
df = pd.read_csv(raw_data_path)
df.columns = df.columns.str.strip()

if 'Life expectancy' in df.columns and 'Schooling' in df.columns:
    df = df.rename(columns={
        'Life expectancy': 'Life Expectancy',
        'Schooling': 'Expected Years of Schooling',
        'GDP': 'GNI per Capita',
        'Income composition of resources': 'Prosperity Score'
    })
    
    # Clean null target values
    df = df[df['Prosperity Score'].notna() & (df['Prosperity Score'] > 0)]
    
    # Impute numeric features using country/status means
    for col in ['Life Expectancy', 'Expected Years of Schooling', 'GNI per Capita']:
        df[col] = df.groupby('Country')[col].transform(lambda x: x.fillna(x.mean()))
        df[col] = df.groupby('Status')[col].transform(lambda x: x.fillna(x.mean()))
        df[col] = df[col].fillna(df[col].mean())
    
    # Synthesize Mean Years of Schooling
    df['Mean Years of Schooling'] = (df['Expected Years of Schooling'] * 0.72 + np.random.normal(0, 0.25, len(df)) - 0.4).clip(lower=1, upper=15)
    df['GNI per Capita'] = df['GNI per Capita'].clip(lower=400, upper=120000)
    
    df = df[['Country', 'Status', 'Life Expectancy', 'Expected Years of Schooling', 'Mean Years of Schooling', 'GNI per Capita', 'Prosperity Score']]

# Rename target column to 'Prosperity Score' in final output
df = df.rename(columns={'Prosperity Score': 'Prosperity Score'})

cleaned_path = os.path.join('data', 'prosperity_data.csv')
df.to_csv(cleaned_path, index=False)
print(f"Preprocessed data saved to {cleaned_path}. Shape: {df.shape}")

# 3. Exploratory Data Analysis (EDA) - Customized Warm Tones
print("Generating customized EDA plots (Warm Tones)...")
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.sans-serif'] = 'Arial'

# Plot 1: Strip Plot of Prosperity Score by Status (using 'rocket' palette)
plt.figure()
sns.stripplot(data=df, x='Status', y='Prosperity Score', hue='Status', palette='rocket', jitter=0.25, size=5, legend=False)
plt.title('Prosperity Score Distribution by Development Status', fontsize=13, weight='bold', pad=15)
plt.xlabel('Country Status', fontsize=11)
plt.ylabel('Prosperity Score', fontsize=11)
plt.tight_layout()
plt.savefig('static/plots/strip_plot.png', dpi=150)
plt.close()

# Plot 2: Distribution Plot of Prosperity Score (using warm 'flare' KDE)
plt.figure()
sns.histplot(df['Prosperity Score'], kde=True, color='orangered', bins=25)
plt.title('Overall Distribution of Global Prosperity Index', fontsize=13, weight='bold', pad=15)
plt.xlabel('Prosperity Index Score', fontsize=11)
plt.ylabel('Count', fontsize=11)
plt.tight_layout()
plt.savefig('static/plots/dist_plot.png', dpi=150)
plt.close()

# Plot 3: Heatmap (using Warm 'YlOrRd' palette)
plt.figure(figsize=(8, 6))
numeric_cols = ['Life Expectancy', 'Expected Years of Schooling', 'Mean Years of Schooling', 'GNI per Capita', 'Prosperity Score']
corr_matrix = df[numeric_cols].corr()
sns.heatmap(corr_matrix, annot=True, cmap='YlOrRd', fmt='.3f', square=True, cbar_kws={'shrink': 0.8})
plt.title('Correlation Heatmap of Prosperity Elements', fontsize=13, weight='bold', pad=15)
plt.tight_layout()
plt.savefig('static/plots/heatmap.png', dpi=150)
plt.close()

# Plot 4: Scatter Plot (Life Expectancy vs Prosperity Score using 'magma')
plt.figure()
sns.scatterplot(data=df, x='Life Expectancy', y='Prosperity Score', hue='Status', palette='magma', alpha=0.8)
plt.title('Impact of Life Expectancy on Prosperity Index', fontsize=13, weight='bold', pad=15)
plt.xlabel('Life Expectancy (Years)', fontsize=11)
plt.ylabel('Prosperity Index Score', fontsize=11)
plt.tight_layout()
plt.savefig('static/plots/scatter_plot.png', dpi=150)
plt.close()

print("Custom EDA plots saved in static/plots/")

# 4. Machine Learning Model Training
print("Training Linear Regression model...")
X = df[['Life Expectancy', 'Expected Years of Schooling', 'Mean Years of Schooling', 'GNI per Capita']]
y = df['Prosperity Score']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=101)

model = LinearRegression()
model.fit(X_train, y_train)

# Evaluation
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print("\n--- Model Performance Report ---")
print(f"Mean Squared Error (MSE): {mse:.6f}")
print(f"R-Squared (R2) Value: {r2:.4f}")
print("Feature Coefficients:")
for col, coef in zip(X.columns, model.coef_):
    print(f"  {col}: {coef:.6f}")
print(f"Intercept: {model.intercept_:.6f}")
print("--------------------------------\n")

# 5. Serialize Model using Pickle
model_path = os.path.join('models', 'prosperity_model.pkl')
with open(model_path, 'wb') as f:
    pickle.dump(model, f)

print(f"Model saved to {model_path}")
print("Data pipeline run complete!")
