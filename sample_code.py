def add_item_to_list(item, my_list=[]):
    # Issue 1 & 2: Missing docstring, mutable default argument
    my_list.append(item)
    
    # Issue 3 & 4: Unused variable, plus it breaks snake_case
    unusedVar = 10  
    
    return my_list

def DivideNumbers(a, b):
    # Issue 5 & 6: Function name breaks snake_case, missing docstring
    try:
        result = a / b
    except: 
        # Issue 7: Bare except clause!
        print("An error occurred")
        return None
    
    return result

def load_data():
    """Reads data from the file system. (This one has a docstring!)"""
    try:
        data = open("data.txt", "r").read()
    except Exception as e:
        # Issue 8: Catching general Exception
        print("Failed to load")

x = 5
print(DivideNumbers(10, 2))
