import os
import uuid
import json
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

# Import modules
from .github_client import GithubClient
from .ml_model import RiskModel
# Import the universal static analyzer
from .static_analyzer import analyze_static_code
from .llm_analyzer import analyze_with_llm

load_dotenv()
app = Flask(__name__)

# Configuration
REPORTS_DIR = 'reports'
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
BASE_URL = os.getenv("NGROK_URL", "http://127.0.0.1:5000") 

# EXPANDED Language Map - Maps extensions to Language Names
LANGUAGE_MAP = {
    '.java': 'Java',
    '.py':   'Python',
    '.js':   'JavaScript',
    '.ts':   'TypeScript',
    '.c':    'C',
    '.cpp':  'C++',
    '.cs':   'C#',
    '.go':   'Go',
    '.rb':   'Ruby',
    '.php':  'PHP',
    '.rs':   'Rust',
    '.kt':   'Kotlin',
    '.swift':'Swift',
    '.html': 'HTML',
    '.css':  'CSS'
}

try:
    github_client = GithubClient(
        app_id=os.getenv("GITHUB_APP_ID"),
        private_key=os.getenv("GITHUB_PRIVATE_KEY"),
        installation_id=os.getenv("GITHUB_INSTALLATION_ID")
    )
    risk_model = RiskModel()
    if not os.path.exists(REPORTS_DIR): os.makedirs(REPORTS_DIR)
    print("✅ System initialized successfully.")
except Exception as e:
    print(f"❌ Error during initialization: {e}")
    github_client = None

# --- Routes ---
@app.route('/report/<report_id>')
def serve_report_page(report_id):
    return send_from_directory(FRONTEND_DIR, 'report.html')

@app.route('/api/report/<report_id>')
def get_report_data(report_id):
    path = os.path.join(REPORTS_DIR, f"{report_id}.json")
    if os.path.exists(path):
        with open(path, 'r') as f: return jsonify(json.load(f))
    return jsonify({"error": "Report not found"}), 404

# --- Webhook ---
@app.route("/webhook", methods=["POST"])
def github_webhook():
    if not github_client: return jsonify({"error": "Server misconfigured"}), 500

    if not github_client.verify_signature(request.data, request.headers.get('X-Hub-Signature-256')):
        return jsonify({"status": "unauthorized"}), 401
    
    payload = request.get_json()
    if request.headers.get('X-GitHub-Event') == "pull_request" and payload.get("action") in ["opened", "synchronize", "reopened"]:
        pr_num = payload["pull_request"]["number"]
        repo = payload["repository"]["full_name"]
        sha = payload['pull_request']['head']['sha']
        print(f"➡️ Processing PR #{pr_num} for {repo}")

        try:
            diff = github_client.get_pr_diff(repo, pr_num)
            files = github_client.parse_diff(diff)
            
            for file in files:
                fname = file['filename']
                ext = os.path.splitext(fname)[1]
                
                # Check if we support this language
                if ext not in LANGUAGE_MAP:
                    continue
                
                language = LANGUAGE_MAP[ext]
                print(f"  - Detected {language} file: {fname}")
                
                full_content = github_client.get_file_content(repo, fname, sha)
                if not full_content: continue

                # --- UNIVERSAL ANALYSIS LOGIC ---
                
                # 1. ML Risk Prediction
                # Pass 'language' so the model loader knows which .pkl file to use
                prediction = risk_model.predict(file['content'], language=language)
                
                # If HIGH RISK or FORCE_RISK trigger is found
                if prediction[0] == 1 or "FORCE_RISK" in file['content']:
                    print(f"    -> [ML Model] Flagged as High Risk.")
                    
                    all_issues = []
                    
                    # --- STAGE 2: Deep Analysis (Universal) ---
                    
                    # 1. Static Analysis (Dispatched based on language)
                    static_issues = analyze_static_code(full_content, language)
                    all_issues += static_issues
                    
                    # 2. AI Analysis (Universal - passing the language argument)
                    ai_issues = analyze_with_llm(full_content, language=language)
                    all_issues += ai_issues

                    # --- Reporting ---
                    if all_issues:
                        report_id = str(uuid.uuid4())
                        with open(os.path.join(REPORTS_DIR, f"{report_id}.json"), 'w') as f:
                            json.dump({"filename": fname, "issues": all_issues, "code": full_content}, f)
                        
                        link = f"{BASE_URL}/report/{report_id}"
                        comment = (
                            f"**🤖 {language} Code Review Report**\n\n"
                            f"Our ML model flagged `{fname}` as **high-risk**.\n"
                            f"Analysis found **{len(all_issues)} issues**.\n"
                            f"👉 **[View Full Report]({link})**"
                        )
                        github_client.post_comment(repo, pr_num, comment)
                        print(f"    ✅ Posted report for {fname}")
                else:
                    print(f"    -> [ML Model] Low Risk for {fname}. Skipping.")

        except Exception as e:
            print(f"❌ Error: {e}")

    return jsonify({"status": "processed"}), 200

if __name__ == '__main__':
    app.run(port=5000, debug=False)