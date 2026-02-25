import sys
import os
from analyzer import analyze_code as analyze_python
from multi_analyzer import analyze_c_cpp, analyze_java, analyze_generic

def analyze_file(file_path):
    """Reads a file path and passes its contents to the core engines, mapping it to CLI output."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
            code = file.read()
    except Exception as e:
        print(f"Error reading '{file_path}': {e}")
        return False

    print(f"Analyzing '{file_path}'...")
    
    issues = []
    
    # 1. Run generic language-agnostic checks (like looking for TODOs)
    issues.extend(analyze_generic(code, file_path))
    
    # 2. Run language-specific engines
    if file_path.endswith('.py'):
        issues.extend(analyze_python(code))
    elif file_path.endswith(('.c', '.cpp', '.h', '.hpp')):
        issues.extend(analyze_c_cpp(code, file_path))
    elif file_path.endswith('.java'):
        issues.extend(analyze_java(code, file_path))
    else:
        print(f"  ⏭️  Skipping unsupported file type.\n")
        return True

    if not issues:
        print("  ✅ No issues found! Code looks great.\n")
        return True
    else:
        print(f"  ⚠️ Found {len(issues)} issue(s):")
        # Sort issues by line number where possible
        issues.sort(key=lambda x: (x['line'] == 'N/A', x['line'] if isinstance(x['line'], int) else 9999))
        
        for issue in issues:
            line_info = f"Line {issue['line']}" if issue['line'] != "N/A" else "General"
            color = "\033[91m" if issue['type'] == 'Error' else "\033[93m"  # Red for Error, Yellow for Warning
            reset = "\033[0m"
            print(f"    {color}[{issue['type']} - {issue['code']}] {line_info}:{reset} {issue['message']}")
        print() # Add a blank line for readability between files
        return False

def main():
    """Command Line Interface entry point handling arguments and directory traversal."""
    if len(sys.argv) < 2:
        print("Usage: python main.py <file_or_directory_to_analyze>")
        return

    target_path = sys.argv[1]
    
    if os.path.isfile(target_path):
        # Analyze single file
        analyze_file(target_path)
    elif os.path.isdir(target_path):
        # Analyze directory recursively
        print(f"Scanning directory '{target_path}' for Supported files...\n")
        files_checked = 0
        
        for root, _, files in os.walk(target_path):
            for file in files:
                # Check for Python, C, C++, and Java files
                if file.endswith(('.py', '.c', '.cpp', '.java', '.h', '.hpp')):
                    files_checked += 1
                    file_path = os.path.join(root, file)
                    analyze_file(file_path)
                        
        print(f"Scan complete. Checked {files_checked} file(s).")
    else:
        print(f"Error: Path '{target_path}' does not exist.")

if __name__ == "__main__":
    main()
