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
        
    # --- DEBUG PRINT ---
    print(f"  -> LLM Analyzer received request for language: {language}")
    # -------------------

    try:
        genai.configure(api_key=api_key)
        
        # Using 'gemini-2.5-flash' based on your available models list.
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
            # If regex fails, try simple stripping
            json_response_str = text.strip().replace('```json', '').replace('```', '').strip()
        
        issues = json.loads(json_response_str)
        
        for issue in issues:
            issue['source'] = 'LLM (AI)'
            
        return issues

    except Exception as e:
        print(f"❌ Error during LLM analysis: {e}")
        return []