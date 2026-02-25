# Python Static Code Analyzer

This is a lightweight static code analyzer created in Python for a college project. It analyzes Python source code without executing it to detect logical bugs, style issues, and syntax errors. This serves as an excellent foundational project for understanding Abstract Syntax Trees (ASTs) and compiler theory.

## Features
The analyzer parses code into an AST and traverses the nodes to detect the following:
1. **Syntax Errors:** Checks if the code can be compiled properly.
2. **Mutable Default Arguments (`W001`):** Detects things like `def func(lst=[])`, which is a common Python pitfall.
3. **Bare Except Clauses (`E001`):** Flags `except:` blocks that catch `SystemExit` and `KeyboardInterrupt` which normally you don't want to catch.
4. **General Exception Catching (`W002`):** Flags instances where `Exception` is caught generally rather than explicitly. 
5. **Unused Variables (`W003`):** Warns about variables that are assigned a value but are never explicitly used in the execution path, while correctly reporting the exact line number the variable was defined on.
6. **Missing Docstrings (`W004`):** Ensures all functions are documented using docstrings.
7. **Snake Case Naming Conventions (`W005`):** Checks that all variable and function names conform to standard Python `snake_case` naming conventions.

## Project Structure
- `analyzer.py`: Contains the `StaticAnalyzer` class which inherits from `ast.NodeVisitor` to implement the logic for inspecting AST nodes.
- `main.py`: The Command Line Interface (CLI) to accept a file or a folder argument and parse it using `analyzer.py`.
- `sample_code.py`: A playground file containing deliberate violations to test the analyzer.

## How to Run

1. Open your terminal in this directory.
2. You have two options when running the analyzer:

### Option A: Analyze a Single File
Run the main script, passing the target python file you want to analyze as an argument:
```bash
python main.py sample_code.py
```

### Option B: Analyze an Entire Directory
Run the main script and pass the path to a folder (or a `.` to analyze the directory you're currently in). The analyzer will recursively scan the folder for all `.py` files and analyze every single one:
```bash
python main.py .
```

## How It Works (For Your College Presentation!)
Static code analyzers work by "reading" code rather than "running" it. 
When you pass a script into this tool, Python's built-in `ast` module parses the plain text of your code into an **Abstract Syntax Tree**. The AST is a tree-like representation of your program's structure.

Our `StaticAnalyzer` class acts as a "Visitor". It traverses this tree block by block. For instance:
- When it visits a function definition (`visit_FunctionDef`), it checks if a docstring exists, checks if the function name matches snake_case regex rules, and peeks at the arguments to see if any are lists or dictionaries.
- When it visits assignments (`visit_Assign`), it stores the variable name and exact line number into a dictionary, while testing the name against `snake_case` rules.
- When it visits names being loaded (`visit_Name`), it logs that a variable was used in a set. 
Finally, in the report generation, it calculates the difference between variables defined and variables used to find "Unused Variables".
