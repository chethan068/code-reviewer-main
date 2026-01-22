import subprocess
import tempfile
import os
import json
import xml.etree.ElementTree as ET

# --- Configuration ---
# Define paths relative to this file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(BASE_DIR, 'tools')
CHECKSTYLE_JAR = os.path.join(TOOLS_DIR, 'checkstyle-11.0.1-all.jar')

def analyze_static_code(file_content, language):
    """
    Dispatcher function that selects the right static analyzer based on language.
    """
    if language == 'Java':
        return analyze_java(file_content)
    elif language == 'Python':
        return analyze_python(file_content)
    # Placeholder for future expansion
    # elif language == 'JavaScript':
    #     return analyze_javascript(file_content)
    else:
        # For languages without a configured static analyzer, return empty list
        # The LLM analyzer will still provide feedback.
        return []

# --- Java Analysis (Checkstyle) ---
def analyze_java(file_content):
    if not os.path.exists(CHECKSTYLE_JAR):
        print(f"⚠️ Warning: Checkstyle JAR not found at {CHECKSTYLE_JAR}.")
        return []

    issues = []
    # Checkstyle requires a file on disk
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.java', delete=False) as temp_file:
        temp_file.write(file_content)
        temp_file_path = temp_file.name

    try:
        # Run Checkstyle using Google's checks (usually built-in as /google_checks.xml or /sun_checks.xml)
        command = ['java', '-jar', CHECKSTYLE_JAR, '-c', '/sun_checks.xml', '-f', 'xml', temp_file_path]
        
        # Capture output
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        
        if result.stdout:
            try:
                root = ET.fromstring(result.stdout)
                for file_element in root.findall('file'):
                    for error in file_element.findall('error'):
                        issues.append({
                            'line': int(error.get('line', 0)),
                            'severity': error.get('severity', 'info'),
                            'message': error.get('message'),
                            'source': 'Static' # Updated label
                        })
            except ET.ParseError:
                print("Error parsing Checkstyle XML output.")

    except Exception as e:
        print(f"❌ Java analysis error: {e}")
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

    return issues

# --- Python Analysis (Pylint) ---
def analyze_python(file_content):
    issues = []
    # Pylint requires a file on disk
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.py', delete=False, encoding='utf-8') as temp_file:
        temp_file.write(file_content)
        temp_file_path = temp_file.name

    try:
        # Run Pylint with JSON output
        # Requires: pip install pylint
        command = ['pylint', '--output-format=json', temp_file_path]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        
        if result.stdout:
            try:
                pylint_issues = json.loads(result.stdout)
                for error in pylint_issues:
                    issues.append({
                        'line': int(error.get('line', 0)),
                        'severity': error.get('type', 'warning'), # convention, refactor, warning, error
                        'message': f"{error.get('message-id')}: {error.get('message')}",
                        'source': 'Static' # Updated label
                    })
            except json.JSONDecodeError:
                pass # Pylint sometimes outputs non-JSON text if config is missing
    except FileNotFoundError:
        print("⚠️ Pylint not installed. Run 'pip install pylint'")
    except Exception as e:
        print(f"❌ Python analysis error: {e}")
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

    return issues