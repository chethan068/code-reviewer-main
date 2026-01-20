import json
import os
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import StandardScaler
import pickle
import sys

# Add the parent directory to the path so we can import the feature_extractor
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from code_reviewer.feature_extractor import extract_features_from_snippet

DATA_DIR = 'data'
MODEL_DIR = 'models'

def train_for_language(language, json_file):
    """
    Trains a dedicated model for a specific language.
    """
    print(f"\n--- Training model for: {language} ---")
    
    try:
        with open(json_file, 'r') as f:
            dataset = json.load(f)
    except FileNotFoundError:
        print(f"Skipping {language}: Data file '{json_file}' not found.")
        return
        
    if len(dataset) < 10:
        print(f"⚠️ Not enough data for {language} (Found {len(dataset)} samples). Skipping.")
        return

    data = []
    for entry in dataset:
        # We handle the format from mine_data.py
        data.append({'snippet': entry['buggy'], 'label': 1})
        data.append({'snippet': entry['fixed'], 'label': 0})
    
    df = pd.DataFrame(data)
    
    print(f"Extracting features for {len(df)} snippets...")
    # CRITICAL: We pass the 'language' to the feature extractor so it uses the right keywords
    features = df['snippet'].apply(lambda s: extract_features_from_snippet(s, language))
    
    # Convert list of lists to DataFrame
    df_features = pd.DataFrame(features.tolist())
    X = df_features
    y = df['label']

    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Scale
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Train LightGBM
    print(f"Training LightGBM classifier for {language}...")
    model = lgb.LGBMClassifier(n_estimators=100, random_state=42, verbose=-1)
    model.fit(X_train_scaled, y_train)

    # Evaluate
    acc = accuracy_score(y_test, model.predict(X_test_scaled))
    print(f"✅ {language} Model Accuracy: {acc:.4f}")
# print(f"{language} Model Accuracy)
    # Save model specifically for this language (e.g., model_java.pkl)
    model_filename = f'model_{language.lower()}.pkl'
    model_path = os.path.join(MODEL_DIR, model_filename)
    
    payload = {'model': model, 'scaler': scaler}
    with open(model_path, 'wb') as f:
        pickle.dump(payload, f)
    print(f"Saved model to {model_path}")

def train_all():
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
    
    print(f"Scanning '{DATA_DIR}' for datasets...")
    
    # Automatically find all data files like bugfix_java.json, bugfix_python.json
    found_files = False
    for filename in os.listdir(DATA_DIR):
        if filename.startswith('bugfix_') and filename.endswith('.json'):
            found_files = True
            # Extract language name from filename (bugfix_java.json -> Java)
            language = filename.replace('bugfix_', '').replace('.json', '').capitalize()
            
            # Handle special casing if needed (e.g., Cpp -> C++)
            if language == 'Cpp': language = 'C++'
            if language == 'Csharp': language = 'C#'
            
            train_for_language(language, os.path.join(DATA_DIR, filename))
            
    if not found_files:
        print("No 'bugfix_*.json' files found. Please run scripts/mine_data.py first.")

if __name__ == '__main__':
    train_all()