import re

def analyze_c_cpp(code, file_path):
    """Analyzes C and C++ code using Regular Expressions to find dangerous patterns."""
    issues = []
    lines = code.split('\n')
    
    for i, line in enumerate(lines):
        line_num = i + 1
        
        # Check for dangerous functions like gets() which cause buffer overflows
        if re.search(r'\bgets\s*\(', line):
            issues.append({
                "line": line_num, "type": "Error", "code": "C001", 
                "message": "Dangerous function 'gets()' used. It does not check buffer bounds and causes vulnerabilities. Use 'fgets()' instead."
            })
        
        # Check for malloc memory management
        if re.search(r'\bmalloc\s*\(', line) or re.search(r'\bnew\s+', line):
            issues.append({
                "line": line_num, "type": "Warning", "code": "C002", 
                "message": "Manual memory allocation detected. Ensure 'free()' or 'delete' is called to prevent memory leaks."
            })
            
        # Check for using namespace std in header files (bad practice)
        if file_path.endswith('.h') or file_path.endswith('.hpp'):
            if re.search(r'\busing\s+namespace\s+std\s*;', line):
                 issues.append({
                     "line": line_num, "type": "Warning", "code": "CPP001", 
                     "message": "'using namespace std' in a header file can cause severe name collisions in C++."
                 })

    return issues

def analyze_java(code, file_path):
    """Analyzes Java code using Regular Expressions to find common Java anti-patterns."""
    issues = []
    lines = code.split('\n')
    
    for i, line in enumerate(lines):
        line_num = i + 1
        
        # Check for string comparison using == instead of .equals()
        if re.search(r'".*"\s*==\s*[a-zA-Z0-9_]+', line) or re.search(r'[a-zA-Z0-9_]+\s*==\s*".*"', line):
            issues.append({
                "line": line_num, "type": "Error", "code": "J001", 
                "message": "String comparison using '=='. This compares memory addresses. Use '.equals()' to compare string values in Java."
            })

        # Check for catching general exception
        if re.search(r'catch\s*\(\s*Exception\s+[a-zA-Z0-9_]+\s*\)', line):
            issues.append({
                "line": line_num, "type": "Warning", "code": "J002", 
                "message": "Catching general 'Exception'. It is a best practice to catch specific exceptions like IOException."
            })
            
        # System.out.println used instead of a proper logger
        if re.search(r'System\.out\.(print|println)', line):
            issues.append({
                "line": line_num, "type": "Warning", "code": "J003", 
                "message": "Console logging ('System.out.print') used. Consider using a logging framework like SLF4J or Log4j for production code."
            })

    return issues

def analyze_generic(code, file_path):
    """Language-agnostic checks that apply to any file type."""
    issues = []
    lines = code.split('\n')
    for i, line in enumerate(lines):
        line_num = i + 1
        
        # Check for forgotten TODO comments
        if re.search(r'(?i)\bTODO\b', line):
             issues.append({
                 "line": line_num, "type": "Warning", "code": "GEN001", 
                 "message": "TODO comment found. Ensure this task is resolved before deploying to production."
             })
             
    return issues
