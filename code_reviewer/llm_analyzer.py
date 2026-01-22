import os
import google.generativeai as genai
import json
import re
import time

def analyze_with_llm(code_snippet, language="Java"):
    """
    Analyzes a code snippet using the Google Gemini model.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("⚠️ Warning: GOOGLE_API_KEY not found in .env file. Skipping LLM analysis.")
        return []

    try:
        genai.configure(api_key=api_key)
        
        # Using 'gemini-2.5-flash' based on your configuration
        model = genai.GenerativeModel('gemini-2.5-flash')

        prompt = f"""
        You are an expert Senior Software Engineer specializing in {language}.
        Perform a critical code review on the following {language} code snippet.
        
        Identify potential logical errors, security vulnerabilities, performance issues, or violations of best practices specific to {language}.
        Do NOT comment on simple style issues. Focus on major and critical bugs.

        For each distinct issue, provide a response as a JSON object within a list.
        Each JSON object MUST have exactly three keys:
        1. "line": integer line number.
        2. "severity": string ("major" or "critical").
        3. "message": string (concise explanation).

        If no issues are found, return empty list: [].

        Code to review:
        ```{language}
        {code_snippet}
        ```
        """

        try:
            response = model.generate_content(prompt)
        except Exception as e:
            if "429" in str(e):
                print("⚠️ Rate limit hit. Waiting 5 seconds...")
                time.sleep(5)
                response = model.generate_content(prompt)
            else:
                raise e

        text = response.text
        
        # Robust JSON extraction
        json_match = re.search(r'\[.*\]', text, re.DOTALL)
        if json_match:
            json_response_str = json_match.group(0)
        else:
            json_response_str = text.strip().replace('```json', '').replace('```', '').strip()
        
        issues = json.loads(json_response_str)
        
        for issue in issues:
            # --- FIX: Changed label to just 'AI' ---
            issue['source'] = 'AI'
            
        return issues

    except Exception as e:
        print(f"❌ Error during LLM analysis: {e}")
        return []



# #local#
# import os
# import torch
# from transformers import AutoTokenizer, AutoModelForCausalLM
# from peft import PeftModel
# import re

# # Global variable to hold the model instance
# # This prevents reloading the heavy model on every single webhook request
# _local_engine = None

# class LocalLLMEngine:
#     def __init__(self):
#         print("⏳ Initializing Local LLM Engine... (This happens once)")
        
#         # 1. Configuration
#         self.base_model_id = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
        
#         # PATH CONFIGURATION:
#         # Goes up one level from 'code_reviewer', then into 'local_model/my_finetuned_model'
#         self.adapter_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'local_model', 'my_finetuned_model'))

#         print(f"   📂 Adapter Path: {self.adapter_path}")

#         try:
#             # 2. Load Tokenizer
#             print("   Loading Tokenizer...")
#             self.tokenizer = AutoTokenizer.from_pretrained(self.base_model_id)

#             # 3. Load Base Model (CPU Mode)
#             # We use float32 for maximum compatibility with CPUs. 
#             # If you have a GPU, you can change this to float16 and device_map="cuda"
#             print("   Please wait, loading Base Model (~2.2GB) into memory...")
#             self.base_model = AutoModelForCausalLM.from_pretrained(
#                 self.base_model_id,
#                 torch_dtype=torch.float32, 
#                 device_map="cpu" 
#             )

#             # 4. Load Fine-Tuned Adapter
#             if os.path.exists(self.adapter_path):
#                 print("   Loading Fine-Tuned Adapter...")
#                 self.model = PeftModel.from_pretrained(self.base_model, self.adapter_path)
#                 print("✅ Custom Fine-Tuned Model Loaded Successfully!")
#             else:
#                 print(f"⚠️ Error: Adapter not found at {self.adapter_path}")
#                 print("   Falling back to base model (Performance will be lower).")
#                 self.model = self.base_model

#         except Exception as e:
#             print(f"❌ Critical Error loading local model: {e}")
#             self.model = None

#     def analyze(self, code_snippet, language="Java"):
#         if not self.model:
#             print("⚠️ Model not initialized. Skipping analysis.")
#             return []

#         print(f"   🧠 Local AI is analyzing {language} code...")

#         # TinyLlama Chat Format - This matches how we trained it
#         prompt = f"<|system|>\nYou are an expert code reviewer.<|user|>\nReview this {language} code for bugs:\n{code_snippet}\n<|assistant|>\n"
        
#         try:
#             # Tokenize Input
#             inputs = self.tokenizer(prompt, return_tensors="pt")
            
#             # Generate Response (Inference)
#             # max_new_tokens=150 keeps it relatively fast on CPU
#             outputs = self.model.generate(
#                 **inputs, 
#                 max_new_tokens=150, 
#                 do_sample=True, 
#                 temperature=0.6,
#                 top_p=0.9
#             )
            
#             # Decode Output
#             result = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
#             # Extract just the AI's response (remove the prompt)
#             if "<|assistant|>" in result:
#                 analysis_text = result.split("<|assistant|>")[-1].strip()
#             else:
#                 analysis_text = result

#             # Format as a structured issue for the frontend
#             # Since local models don't always output perfect JSON, we return one big comment
#             return [{
#                 "line": 1, 
#                 "severity": "major", 
#                 "message": f"AI Review: {analysis_text}", 
#                 "source": "Local Fine-Tuned Model"
#             }]

#         except Exception as e:
#             print(f"❌ Error during local inference: {e}")
#             return []

# def analyze_with_llm(code_snippet, language="Java"):
#     """
#     Wrapper function called by app.py.
#     Ensures the model is loaded only once (Lazy Loading / Singleton).
#     """
#     global _local_engine
#     if _local_engine is None:
#         _local_engine = LocalLLMEngine()
    
#     return _local_engine.analyze(code_snippet, language)