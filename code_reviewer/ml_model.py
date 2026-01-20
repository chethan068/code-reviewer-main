import pickle
import os
import sys
import numpy as np

# Ensure we can import from the parent directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from .feature_extractor import extract_features_from_snippet

class RiskModel:
    def __init__(self):
        self.models = {}
        # Define the path to the models directory relative to this file
        self.model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'models'))
        
        # Automatically load all available language models
        if os.path.exists(self.model_dir):
            for filename in os.listdir(self.model_dir):
                # We look for files named 'model_java.pkl', 'model_python.pkl', etc.
                if filename.startswith('model_') and filename.endswith('.pkl'):
                    # Extract language name (e.g., model_java.pkl -> java)
                    lang_key = filename.replace('model_', '').replace('.pkl', '').lower()
                    
                    try:
                        with open(os.path.join(self.model_dir, filename), 'rb') as f:
                            self.models[lang_key] = pickle.load(f)
                        print(f"✅ Loaded ML model for: {lang_key}")
                    except Exception as e:
                        print(f"❌ Failed to load model {filename}: {e}")
        else:
            print(f"⚠️ Models directory not found at {self.model_dir}")

    def predict(self, code_snippet, language="Java"):
        """
        Predicts risk using the specific model for the given language.
        """
        lang_key = language.lower()
        
        # DEMO TRIGGER: Force High Risk if comment is present
        if "FORCE_RISK" in code_snippet:
            return np.array([1])

        # If we don't have a trained model for this language (e.g. CSS), default to Low Risk
        if lang_key not in self.models:
            # Uncomment the next line if you want to debug missing models
            # print(f"⚠️ No ML model found for {language}. Skipping risk check (Low Risk).")
            return np.array([0]) 

        model_data = self.models[lang_key]
        model = model_data['model']
        scaler = model_data['scaler']

        # 1. Extract features using the correct language context (different keywords)
        features = extract_features_from_snippet(code_snippet, language)
        
        # 2. Scale features using the saved scaler for this language
        # Reshape to (1, N) because the scaler expects a 2D array
        scaled_features = scaler.transform([features])
        
        # 3. Predict
        return model.predict(scaled_features)