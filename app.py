import json
import subprocess
import tempfile
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from analyzer import analyze_code as analyze_python
from multi_analyzer import analyze_c_cpp, analyze_java, analyze_generic

app = Flask(__name__, static_folder='.', static_url_path='')
# Enable CORS for frontend hosting separately if needed (Vercel)
CORS(app)

# --- Security Configurations for Cloud ---
# 1. Disable code execution by default for public links (True = execution allowed, False = execution banned)
# If someone finds your server url, they can't run malicious code.
ALLOW_CODE_EXECUTION = False 

# 2. Timeout lengths (protects server from infinite loops like `while True: pass`)
EXECUTION_TIMEOUT_SECONDS = 3


def check_syntax(code, language):
    issues = []
    if language in ['c', 'cpp']:
        ext = '.c' if language == 'c' else '.cpp'
        compiler = 'gcc' if language == 'c' else 'g++'
        
        # Security test: check if compiler is actually installed on the runner OS (Render might not have gcc!)
        try:
            subprocess.run([compiler, '--version'], capture_output=True, check=True)
        except Exception:
            return [] # Skip compilation syntax checks if gcc isn't installed
            
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            f.write(code.encode('utf-8'))
            src_file = f.name
        
        comp_result = subprocess.run([compiler, '-fsyntax-only', src_file], capture_output=True, text=True)
        if comp_result.returncode != 0:
            for line in comp_result.stderr.split('\n'):
                if 'error:' in line:
                    msg = line.split('error:')[1].strip()
                    try:
                        line_num = int(line.split('error:')[0].split(':')[1])
                    except:
                        line_num = "N/A"
                    issues.append({
                        "line": line_num,
                        "type": "Error",
                        "code": "SYNTAX",
                        "message": f"Syntax Error: {msg}"
                    })
        if os.path.exists(src_file):
            os.remove(src_file)
            
    elif language == 'java':
        # Security test: check if javac is installed
        try:
            subprocess.run(['javac', '-version'], capture_output=True, check=True)
        except Exception:
            return [] # Skip compilation syntax checks if Java isn't installed
            
        with tempfile.NamedTemporaryFile(suffix='.java', delete=False) as f:
            f.write(code.encode('utf-8'))
            src_file = f.name
        
        comp_result = subprocess.run(['javac', src_file], capture_output=True, text=True)
        if comp_result.returncode != 0:
            for line in comp_result.stderr.split('\n'):
                if 'error:' in line:
                    msg = line.split('error:')[1].strip()
                    try:
                        line_num = int(line.split('error:')[0].split(':')[1])
                    except:
                        line_num = "N/A"
                    issues.append({
                        "line": line_num,
                        "type": "Error",
                        "code": "SYNTAX",
                        "message": f"Syntax Error: {msg}"
                    })
        
        # Clean up javac generated .class files if any
        dir_name = os.path.dirname(src_file)
        try:
            for fname in os.listdir(dir_name):
                if fname.endswith('.class') and fname.startswith(os.path.basename(src_file).split('.')[0]):
                    os.remove(os.path.join(dir_name, fname))
        except:
            pass
            
        if os.path.exists(src_file):
            os.remove(src_file)
            
    return issues

def check_code(code, language):
    issues = []
    issues.extend(analyze_generic(code, f"file.{language}"))
    
    if language == 'python':
        issues.extend(analyze_python(code))
    elif language in ['c', 'cpp']:
        issues.extend(analyze_c_cpp(code, f"file.{language}"))
        issues.extend(check_syntax(code, language))
    elif language == 'java':
        issues.extend(analyze_java(code, f"file.{language}"))
        issues.extend(check_syntax(code, language))
        
    issues.sort(key=lambda x: (x['line'] == 'N/A', x['line'] if isinstance(x['line'], int) else 9999))
    
    # Suggestions
    for issue in issues:
        if issue['code'] == 'W001':
            issue['suggestion'] = "Set the default argument to 'None', and inside the function add: if arg is None: arg = []"
        elif issue['code'] == 'E001':
            issue['suggestion'] = "Change 'except:' to 'except Exception as e:'"
        elif issue['code'] == 'C001':
            issue['suggestion'] = "Change gets(buffer) to fgets(buffer, sizeof(buffer), stdin)"
        elif issue['code'] == 'J001':
            issue['suggestion'] = "Change 'a == b' to 'a.equals(b)'"
        else:
            issue['suggestion'] = "Review the documentation and apply best practices."
            
    return issues


@app.route('/')
def index():
    """Serves the main HTML page"""
    return send_from_directory('.', 'index.html')


@app.route('/analyze', methods=['POST'])
def analyze_endpoint():
    """Endpoint for the Live Regex + AST Static Analysis (100% Secure)"""
    try:
        data = request.json
        code = data.get('code', '')
        language = data.get('language', 'python')
        
        issues = check_code(code, language)
        return jsonify({'issues': issues}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/run', methods=['POST'])
def run_endpoint():
    """Endpoint to compile and run code on the cloud machine (Heavily restricted!)"""
    try:
        if not ALLOW_CODE_EXECUTION:
            return jsonify({
                'output': '', 
                'error': 'SECURITY POLICY: Executing unknown code on the public cloud server is disabled for safety. Live Static Analysis is still fully active!'
            }), 200
            
        data = request.json
        code = data.get('code', '')
        language = data.get('language', 'python')
        
        output = ""
        error = ""
        
        if language == 'python':
            result = subprocess.run(['python3', '-c', code], capture_output=True, text=True, timeout=EXECUTION_TIMEOUT_SECONDS)
            output = result.stdout
            error = result.stderr
        elif language in ['c', 'cpp']:
            ext = '.c' if language == 'c' else '.cpp'
            compiler = 'gcc' if language == 'c' else 'g++'
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                f.write(code.encode('utf-8'))
                src_file = f.name
            exe_file = src_file[:-2] if language == 'c' else src_file[:-4]
            
            comp_result = subprocess.run([compiler, src_file, '-o', exe_file], capture_output=True, text=True)
            if comp_result.returncode != 0:
                error = "Compilation Error:\n" + comp_result.stderr
            else:
                run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=EXECUTION_TIMEOUT_SECONDS)
                output = run_result.stdout
                error = run_result.stderr
                if os.path.exists(exe_file):
                    os.remove(exe_file)
            if os.path.exists(src_file):
                os.remove(src_file)
        elif language == 'java':
            with tempfile.NamedTemporaryFile(suffix='.java', delete=False) as f:
                f.write(code.encode('utf-8'))
                src_file = f.name
            
            result = subprocess.run(['java', src_file], capture_output=True, text=True, timeout=EXECUTION_TIMEOUT_SECONDS)
            output = result.stdout
            error = result.stderr
            if os.path.exists(src_file):
                os.remove(src_file)
        else:
            error = "Running this language is not supported yet."

        return jsonify({'output': output, 'error': error}), 200
        
    except subprocess.TimeoutExpired:
        return jsonify({'output': '', 'error': f'Execution timed out ({EXECUTION_TIMEOUT_SECONDS} second limit)'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # When deployed to production clouds, Gunicorn will run this instead.
    port = int(os.environ.get("PORT", 8000))
    app.run(host='0.0.0.0', port=port, debug=False)
