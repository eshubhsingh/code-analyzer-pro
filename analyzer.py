import ast
import re

class StaticAnalyzer(ast.NodeVisitor):
    def __init__(self):
        """Initializes the StaticAnalyzer with tracking data structures."""
        self.issues = []
        # Store variable name mapped to the line number it was defined
        self.defined_variables = {} 
        self.used_variables = set()

    def check_snake_case(self, name, lineno, identifier_type):
        """Checks if a given identifier string conforms to standard snake_case naming conventions."""
        # Ignore standard python dunder variables/methods
        if name.startswith('__') and name.endswith('__'):
            return
        
        # Ignore ast.NodeVisitor specific method patterns (like visit_FunctionDef)
        if name.startswith('visit_'):
            return
        
        # Simple snake_case regex. If it contains capital letters, it fails.
        if not re.match(r'^[a-z_][a-z0-9_]*$', name):
             self.issues.append({
                "line": lineno,
                "type": "Warning",
                "code": "W005",
                "message": f"{identifier_type} '{name}' does not follow snake_case naming convention."
            })

    def visit_Assign(self, node):
        """Visits variable assignments to track where they are defined and check convention rules."""
        for target in node.targets:
            if isinstance(target, ast.Name):
                # Track exact line number for unused variables
                if target.id not in self.defined_variables:
                    self.defined_variables[target.id] = target.lineno
                # Check variable naming convention
                self.check_snake_case(target.id, target.lineno, "Variable")
        self.generic_visit(node)

    def visit_Name(self, node):
        """Visits variable names to track when a variable's value is explicitly accessed/loaded."""
        if isinstance(node.ctx, ast.Load):
            self.used_variables.add(node.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        """Visits function definitions to check naming conventions, docstrings, and safe default arguments."""
        # Check function naming convention
        self.check_snake_case(node.name, node.lineno, "Function")
        
        # Check for missing docstrings
        if not ast.get_docstring(node):
            self.issues.append({
                "line": node.lineno,
                "type": "Warning",
                "code": "W004",
                "message": f"Missing docstring in function '{node.name}'."
            })

        # Check for mutable default arguments
        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.issues.append({
                    "line": node.lineno,
                    "type": "Warning",
                    "code": "W001",
                    "message": f"Mutable default argument used in function '{node.name}'. This can lead to unexpected state retention."
                })
        self.generic_visit(node)
        
    def visit_ExceptHandler(self, node):
        """Visits Try/Except exception handlers to look for dangerous bare except clauses."""
        # Check for bare excepts or general Exception
        if node.type is None:
            self.issues.append({
                "line": node.lineno,
                "type": "Error",
                "code": "E001",
                "message": "Bare 'except' clause detected. Avoid this, as it catches SystemExit and KeyboardInterrupt."
            })
        elif isinstance(node.type, ast.Name) and node.type.id == "Exception":
             self.issues.append({
                "line": node.lineno,
                "type": "Warning",
                "code": "W002",
                "message": "Catching general 'Exception'. It is a best practice to catch specific functional exceptions."
            })
        self.generic_visit(node)

    def report(self):
        """Aggregates all found issues, calculating complex ones like universally unused variables."""
        # Identify unused variables
        # defined_variables is a dict: { 'var_name': line_number }
        unused = set(self.defined_variables.keys()) - self.used_variables
        for var in unused:
             # Basic filter to ignore common unused loop variable names like '_'
             if var != "_":
                 self.issues.append({
                    "line": self.defined_variables[var],
                    "type": "Warning",
                    "code": "W003",
                    "message": f"Variable '{var}' is assigned but its value is never explicitly used."
                })
        return self.issues

def analyze_code(code_string):
    """Entry point to convert a raw python code string into an AST and run the StaticAnalyzer against it."""
    try:
        tree = ast.parse(code_string)
    except SyntaxError as e:
        return [{"line": e.lineno, "type": "Error", "code": "SYNTAX", "message": f"Syntax Error: {e.msg}"}]

    analyzer = StaticAnalyzer()
    analyzer.visit(tree)
    return analyzer.report()
