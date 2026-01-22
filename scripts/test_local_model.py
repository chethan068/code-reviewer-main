import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import time

def test_local_model():
    print("--- 🧪 Testing Local Fine-Tuned Model ---")
    
    # 1. Configuration
    base_model_id = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
    
    # Path logic to find your specific folder
    # Goes up one level from 'scripts', then into 'local_model/my_finetuned_model'
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    adapter_path = os.path.join(project_root, 'local_model', 'my_finetuned_model')

    print(f"📂 Looking for adapter at: {adapter_path}")

    if not os.path.exists(adapter_path):
        print("❌ Error: Adapter path does not exist!")
        return

    # 2. Load Tokenizer & Base Model
    print("⏳ Loading Base Model (TinyLlama)... This consumes RAM.")
    try:
        tokenizer = AutoTokenizer.from_pretrained(base_model_id)
        
        # Load in Float32 (CPU friendly)
        base_model = AutoModelForCausalLM.from_pretrained(
            base_model_id,
            torch_dtype=torch.float32, 
            device_map="cpu"
        )
    except Exception as e:
        print(f"❌ Error loading base model: {e}")
        return

    # 3. Load Adapter
    print("🔗 Attaching Fine-Tuned Adapter...")
    try:
        model = PeftModel.from_pretrained(base_model, adapter_path)
        print("✅ Model successfully assembled!")
    except Exception as e:
        print(f"❌ Error loading adapter: {e}")
        return

    # 4. Run a Test Inference
    print("\n📝 Running Test Prediction...")
    
    test_code = """
    def divide(a, b):
        return a / b
    """
    
    prompt = f"<|system|>\nYou are an expert code reviewer.<|user|>\nReview this Python code for bugs:\n{test_code}\n<|assistant|>\n"
    
    inputs = tokenizer(prompt, return_tensors="pt")
    
    start_time = time.time()
    outputs = model.generate(
        **inputs, 
        max_new_tokens=100, 
        do_sample=True, 
        temperature=0.6
    )
    end_time = time.time()
    
    result = tokenizer.decode(outputs[0], skip_special_tokens=True)
    
    # Extract just the answer
    if "<|assistant|>" in result:
        answer = result.split("<|assistant|>")[-1].strip()
    else:
        answer = result

    print("\n--- 🤖 Local Model Output ---")
    print(answer)
    print("-----------------------------")
    print(f"⏱️ Inference took {end_time - start_time:.2f} seconds")

if __name__ == "__main__":
    test_local_model()
