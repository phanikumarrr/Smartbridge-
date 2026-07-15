import os
import pickle
import numpy as np
import pandas as pd
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Paths
MODEL_PATH = os.path.join('models', 'prosperity_model.pkl')
DATA_PATH = os.path.join('data', 'prosperity_data.csv')

# Global variables for model and data
model = None
data_df = None

def load_model_and_data():
    global model, data_df
    # Load Model
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, 'rb') as f:
                model = pickle.load(f)
            print("Prosperity model loaded successfully.")
        except Exception as e:
            print(f"Error loading model: {e}")
    else:
        print("Warning: Prosperity model not found. Run train_model.py first.")

    # Load Data
    if os.path.exists(DATA_PATH):
        try:
            data_df = pd.read_csv(DATA_PATH)
            print("Preprocessed dataset loaded successfully.")
        except Exception as e:
            print(f"Error loading dataset: {e}")
    else:
        print("Warning: Prosperity dataset not found. Run train_model.py first.")

# Initial load
load_model_and_data()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict')
def predict_page():
    return render_template('predict.html')

@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')

# --- API ENDPOINTS ---

@app.route('/api/countries', methods=['GET'])
def get_countries():
    global data_df
    if data_df is None:
        load_model_and_data()
        
    if data_df is not None:
        countries = sorted(data_df['Country'].unique().tolist())
        return jsonify(countries)
    return jsonify([])

@app.route('/api/countries/<name>', methods=['GET'])
def get_country_data(name):
    global data_df
    if data_df is None:
        load_model_and_data()
        
    if data_df is not None:
        country_rows = data_df[data_df['Country'].str.lower() == name.lower()]
        if not country_rows.empty:
            row = country_rows.iloc[0]
            return jsonify({
                'country': row['Country'],
                'status': row['Status'],
                'life_expectancy': float(row['Life Expectancy']),
                'expected_schooling': float(row['Expected Years of Schooling']),
                'mean_schooling': float(row['Mean Years of Schooling']),
                'gni_per_capita': float(row['GNI per Capita']),
                'prosperity_score': float(row['Prosperity Score'])
            })
    return jsonify({'error': 'Country not found'}), 404

@app.route('/api/data', methods=['GET'])
def get_all_data():
    global data_df
    if data_df is None:
        load_model_and_data()
        
    if data_df is not None:
        records = []
        for _, row in data_df.iterrows():
            records.append({
                'country': row['Country'],
                'status': row['Status'],
                'life_expectancy': float(row['Life Expectancy']),
                'expected_schooling': float(row['Expected Years of Schooling']),
                'mean_schooling': float(row['Mean Years of Schooling']),
                'gni_per_capita': float(row['GNI per Capita']),
                'prosperity_score': float(row['Prosperity Score'])
            })
        return jsonify(records)
    return jsonify([])

@app.route('/api/predict', methods=['POST'])
def predict_prosperity():
    global model
    if model is None:
        load_model_and_data()
        
    if model is None:
        return jsonify({'success': False, 'error': 'Predictive engine not initialized. Run train_model.py first.'}), 500
        
    try:
        req_data = request.get_json()
        
        # Extract features
        life_exp = float(req_data.get('life_expectancy'))
        expected_sch = float(req_data.get('expected_schooling'))
        mean_sch = float(req_data.get('mean_schooling'))
        gni_pc = float(req_data.get('gni_per_capita'))
        
        # Prepare feature vector
        features = np.array([[life_exp, expected_sch, mean_sch, gni_pc]])
        
        # Predict Prosperity Index (corresponds to HDI)
        pred_score = float(model.predict(features)[0])
        pred_score = np.clip(pred_score, 0.300, 0.999)
        
        # Classify Tiers
        if pred_score >= 0.800:
            tier = "Very High"
        elif pred_score >= 0.700:
            tier = "High"
        elif pred_score >= 0.550:
            tier = "Medium"
        else:
            tier = "Low"
            
        # Calculate indexes for bottlenecks
        lei = (life_exp - 20) / 65
        lei = np.clip(lei, 0, 1)
        
        eysi = expected_sch / 18
        mysi = mean_sch / 15
        ei = (eysi + mysi) / 2
        ei = np.clip(ei, 0, 1)
        
        ii = (np.log(max(gni_pc, 100)) - np.log(100)) / (np.log(75000) - np.log(100))
        ii = np.clip(ii, 0, 1)
        
        indices = {
            'Health & Lifespan Index': lei,
            'Educational Quality & Access': ei,
            'Material Living Standards': ii
        }
        
        # Find lagging dimension
        bottleneck = min(indices, key=indices.get)
        bottleneck_score = indices[bottleneck]
        
        # Build diagnostics
        diagnostic = f"The prosperity model projects an index score of <strong>{pred_score:.3f}</strong>, categorizing this country profile in the <strong>{tier} Human Prosperity</strong> tier. "
        diagnostic += f"Socioeconomic profiling indicates that <strong>{bottleneck}</strong> represents the primary constraint (score: <strong>{bottleneck_score:.3f}</strong>)."
        
        if bottleneck.startswith('Health'):
            diagnostic += " Strengthening vital health systems, medical clinics, and insurance coverages is essential to improve overall well-being."
            recs = [
                "Expand municipal health facilities, community clinics, and vaccine distribution channels.",
                "Increase capital funding for local sanitation, clean drinking water systems, and child nutrition projects.",
                "Establish government-subsidized primary care options to protect vulnerable low-income demographics."
            ]
        elif bottleneck.startswith('Educational'):
            diagnostic += " Upgrading school accessibility, literacy campaigns, and vocational facilities represents the most critical development pathway."
            recs = [
                "Improve physical secondary school networks and transport services in rural sectors.",
                "Upgrade teacher certifications, textbook distribution, and visual learning aids in public classrooms.",
                "Implement conditional cash grants for families to reduce school dropout rates in secondary education."
            ]
        else:
            diagnostic += " Generating economic growth, promoting small businesses, and boosting job sectors are the key priorities to lift living standards."
            recs = [
                "Open micro-finance credits and support networks for small-and-medium enterprise (SMEs).",
                "Invest in transportation infrastructure (roads, rail) and local energy grids to lower logistic overheads.",
                "Promote industrial expansion and structural pivots toward higher-value manufacturing or tech exports."
            ]
            
        return jsonify({
            'success': True,
            'prosperity_score': pred_score,
            'tier': tier,
            'diagnostic': diagnostic,
            'recommendations': recs
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
