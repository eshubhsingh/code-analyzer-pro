import json
import subprocess
import tempfile
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from analyzer import analyze_code as analyze_python
from multi_analyzer import analyze_c_cpp, analyze_java, analyze_generic

def check_syntax(code, language):
    issues = []
    if language in ['c', 'cpp']:
        ext = '.c' if language == 'c' else '.cpp'
        compiler = 'gcc' if language == 'c' else 'g++'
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

# A helper to map our existing file-path based logic to web language selections
def check_code(code, language):
    issues = []
    # Generic checks apply everywhere
    issues.extend(analyze_generic(code, f"file.{language}"))
    
    if language == 'python':
        issues.extend(analyze_python(code))
    elif language in ['c', 'cpp']:
        issues.extend(analyze_c_cpp(code, f"file.{language}"))
        issues.extend(check_syntax(code, language))
    elif language == 'java':
        issues.extend(analyze_java(code, f"file.{language}"))
        issues.extend(check_syntax(code, language))
        
    # Sort issues by line
    issues.sort(key=lambda x: (x['line'] == 'N/A', x['line'] if isinstance(x['line'], int) else 9999))
    
    # Generate simple suggestions for common errors
    for issue in issues:
        if issue['code'] == 'W001': # Mutable python default argument
            issue['suggestion'] = "Set the default argument to 'None', and inside the function add: if arg is None: arg = []"
        elif issue['code'] == 'E001': # Bare except
            issue['suggestion'] = "Change 'except:' to 'except Exception as e:'"
        elif issue['code'] == 'C001': # gets()
            issue['suggestion'] = "Change gets(buffer) to fgets(buffer, sizeof(buffer), stdin)"
        elif issue['code'] == 'J001': # == in java
            issue['suggestion'] = "Change 'a == b' to 'a.equals(b)'"
        else:
            issue['suggestion'] = "Review the documentation and apply best practices."
            
    return issues

class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            with open('index.html', 'rb') as file:
                self.wfile.write(file.read())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            
            if self.path == '/analyze':
                code = data.get('code', '')
                language = data.get('language', 'python')
                
                issues = check_code(code, language)
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'issues': issues}).encode('utf-8'))
                
            elif self.path == '/run':
                code = data.get('code', '')
                language = data.get('language', 'python')
                
                output = ""
                error = ""
                
                if language == 'python':
                    result = subprocess.run(['python3', '-c', code], capture_output=True, text=True, timeout=5)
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
                        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=5)
                        output = run_result.stdout
                        error = run_result.stderr
                        if os.path.exists(exe_file):
                            os.remove(exe_file)
                    if os.path.exists(src_file):
                        os.remove(src_file)
                elif language == 'java':
                    # Assuming modern java (11+) that supports running source directly
                    with tempfile.NamedTemporaryFile(suffix='.java', delete=False) as f:
                        f.write(code.encode('utf-8'))
                        src_file = f.name
                    
                    # Need to name it perfectly if class is public, but single file source execution works around this sometimes.
                    result = subprocess.run(['java', src_file], capture_output=True, text=True, timeout=5)
                    output = result.stdout
                    error = result.stderr
                    if os.path.exists(src_file):
                        os.remove(src_file)
                else:
                    error = "Running this language is not supported yet."

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'output': output, 'error': error}).encode('utf-8'))
                
            else:
                self.send_response(404)
                self.end_headers()
                
        except json.JSONDecodeError:
            self.send_response(400)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Invalid JSON'}).encode('utf-8'))
        except subprocess.TimeoutExpired:
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'output': '', 'error': 'Execution timed out (5 second limit)'}).encode('utf-8'))
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))

def run_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, RequestHandler)
    print(f"🚀 Real-time Analyzer UI running at http://localhost:{port}")
    print("Press Ctrl+C to stop it.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()

if __name__ == '__main__':
    run_server()
