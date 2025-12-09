import parser
import re, builtins, ast, keyword
from data_model import ProgramModel, Variable, Type, IntType, FloatType, ComplexType, StrType, BoolType

#global variables
modus = ""
BASIC_TYPES = {"int", "complex", "bool", "float", "str"}
dummy_values = {'int': 1,'float': 0.1,'str': '" "','complex': 1 + 1j,'bool': True}
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
#Helper function(s) for the program
#::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::
def replace_variables_with_dummy(s: str, model, var_name: str=None) -> str:
    """ This function replaces the variables with dummy values, in case of assumptions, just
        replace the variables which come after this variable in the model
        e.g:  x:float = (we can't use y here even if i have filled it before)
              y:float = 1.3 """
    relevant_variables = dict()
    if var_name is not None:
        my_var_index = model.assumptions_names_list.index(var_name)
        for name,value in model.variables.items():
            #if he is in model.args add him without any condition
            if name in model.args_names_list:
                relevant_variables[name] = value
            #else we must check if the index 
            elif name in model.assumptions_names_list:
                if my_var_index > model.assumptions_names_list.index(name):
                    relevant_variables[name] = value
    else:
        relevant_variables = model.variables
    sorted_vars = sorted(relevant_variables, key=lambda x: -len(x))
    for var in sorted_vars:
        var_type = str(relevant_variables[var])
        dummy = dummy_values[var_type]
        #matches only isolated variables (only whitespace can occur, no letters or digits)
        pattern = rf'(?<!\w)(\s*){re.escape(var)}(\s*)(?!\w)'
        #Replace function which preserves whitespace and replaces only the variable_name
        def replacer(match):
            before = match.group(1)
            after = match.group(2)
            return f"{before}{dummy}{after}"
        s = re.sub(pattern, replacer, s)
    return s
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def get_index(index_in_free_list ,model, second_list)->int:# like give me the second free element
    """ A function that synchronizes the indexing between lists (e.g., model.args and free_args_list).
    It returns the index of the element in model.args."""
    var = model.free_args_list[index_in_free_list] if second_list == model.args else model.free_assumptions_list[index_in_free_list]
    return second_list.index(var)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def move_to_the_first_open_hole(model) -> None:
    """ Helper fundtion for switch_handler, which shows an important msg """
    if model.switch_pointer < len(model.shared_variables_list)-1:
        model.switch_mode = True
        #we must not increase it in every case
        model.switch_pointer += 1
        print("\n",f'You are now in the {model.switch_pointer}th hole!', sep="")
        decorate_the_actual_hole(model)
    elif model.switch_pointer + 1 == model.return_expression_hole.index:
        print("\n",'You are now in the return_hole!', sep="")
        model.return_expression_hole.actual_hole = True
        decorate_the_actual_hole(model)
    elif model.switch_pointer == model.return_expression_hole.index or model.return_expression:
        if len(model.shared_variables_list) > 0:
            print("\n",f".. you will be redirected to the first open hole", sep="")
            model.switch_mode = True
            if model.switch_pointer != 0:
                model.switch_pointer = 0
            decorate_the_actual_hole(model)
        else:
            print("\n",'No any open Holes more!', sep="")
            model.switch_mode = False
    else:
        if model.return_expression is None or model.return_expression_hole.index:
            print("\n",'You are now in the last hole!', sep="")
            decorate_the_actual_hole(model)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * 
def decorate_the_actual_hole(model) -> None:
    """This function sets all holes to False except the actual hole and marks the actual hole with star."""
    if model.shared_variables_list:
        for var in model.shared_variables_list:
            #define in which list is the variable
            if var in model.args:
                second_list = model.args
                free_list = model.free_args_list
            else:
                second_list = model.assumptions
                free_list = model.free_assumptions_list
            #find the index in the free list
            free_index = free_list.index(var)
            #bring the variable 
            my_index = get_index(free_index, model, second_list)
            my_var = second_list[my_index]
            #is it the actual hole?
            my_var.temporary_value.actual_hole = (model.switch_pointer == my_var.temporary_value.index)
    #if the actual hole is return hole, mark it
    model.return_expression_hole.actual_hole = (model.switch_pointer == len(model.shared_variables_list))
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def save_assumptions(assumption:str, model) -> bool:
    """ This function will be used in fill_handler to save the value of some local variable,
        when it gives True it means a variable has been filled successfully """
    original_assum_value = assumption.strip()
    if model.switch_mode == True:
        my_index = model.switch_pointer - len(model.free_args_list)
    else:
        my_index = next((i for i, sublist in enumerate(model.free_assumptions_list) if None == sublist.value), None)
    Var = model.free_assumptions_list[my_index]
    assum_name = Var.name
    my_var_index = get_index(my_index,model, model.assumptions)
    assum_type = extract_the_type(original_assum_value, model, assum_name)
    if str(model.assumptions_types_list[my_var_index]) != str(assum_type):
        print ("\n","The type does not match!", sep="")
        return False
    else:
        #save assumptions operation
        if model.switch_mode:
            model.assumptions[my_var_index].value = original_assum_value
        else: 
            for var in model.assumptions:
                if var.value is None:
                    var.value = original_assum_value
                    break  #Just the first assumption, which has no value. then leave
        model.variables[assum_name] = assum_type
        model.switch_mode = False
    return True
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def save_local_variables(assumption:str, model) -> bool:
    """ Helper function which is used in let_handler to save local variable, it gives back True when the local variable has been saved successfully  """
    assum_name , assum_value = assumption.split(":")
    assum_name = assum_name.strip()
    assum_value = assum_value.strip()
    if not parser.is_valid_name(assum_name):
        print("\n","Invalid variable name!", sep="")
        return False
    if assum_name in model.variables:
        print("\n",'This Variable name was already used!', sep="")
        return False
    elif assum_value not in BASIC_TYPES:
        print("\n",'Invalid type!', sep="")
        return False
    else:
        new_local_variable = Variable(assum_value)
        new_local_variable.name = assum_name
        Anz_args = len(model.shared_variables_list)
        new_local_variable.temporary_value.index = Anz_args
        model.update_holes_index()
        model.assumptions.append(new_local_variable)
        model.variables[assum_name] = assum_value
        model.switch_mode = True; model.switch_pointer = Anz_args
        return True
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def typ_kompatibel(actual: str, expected: str) -> bool:
    """ Helper function for überprüfe_rückgabe_typ which checks wether two types are compatible """
    if actual == "bool" and expected != "bool":
        return False
    if expected == actual:
        return True
    if expected == str and actual != str:
        return False
    if expected == "float" and actual == "int":
        return True
    if expected == "int" and actual == "float":
        return False
    if expected == "complex" and actual == 'int':
        return True
    else:
        return False
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def überprüfe_rückgabe_typ(expr: str, rueckgabe_typ: str, model, var_name=None) -> bool:
    """ This function checks the type for the 3 types: complex, int, float, e.g:
        überprüfe_rückgabe_typ(' 5.6+6 ', 'float', model) -> True """
    expr = replace_variables_with_dummy(expr, model, var_name)
    try:
        #use Ast, to read the code before you run it block not desired things before they happen, like strings
        tree = ast.parse(expr, mode='eval')
        #block the strings, we have another special function for them
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return False
        #run the expression without access to python_builtins
        result = eval(expr, {"__builtins__": None})
        actual_type_str = type(result).__name__
        return typ_kompatibel(actual_type_str, rueckgabe_typ)
    except Exception:
        return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def is_boolean_expression(expr: str, model, var_name) -> bool:
    """ This function checks for boolean: is_boolean_expression('True or False', model) -> True """
    try:
        #replace the variables of your model with dummy_values
        expr = replace_variables_with_dummy(expr, model, var_name)
        #evaluate the expression
        result = eval(expr, {"__builtins__": None})
        #check if the result is bool
        return isinstance(result, bool)
    except Exception:
        return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def is_string(s, model) -> bool:
    try:
        context = {var: val for var, val in model.variables.items()}
        return isinstance(eval(s, {"__builtins__": None}, context), str)
    except Exception:
        return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def extract_the_type(expression, model, var_name) -> Type:
    """ This function transforms the python types into our own types(IntType ,BoolType,...) """
    expression = replace_variables_with_dummy(expression,model, var_name)
    if is_string(expression, model):
        return StrType()
    elif überprüfe_rückgabe_typ(expression, 'int' ,model, var_name):
        return IntType()
    elif überprüfe_rückgabe_typ(expression, 'float' ,model, var_name):
        return FloatType()
    elif überprüfe_rückgabe_typ(expression, 'complex' ,model, var_name):
        return ComplexType()
    elif is_boolean_expression(expression, model, var_name):
        return BoolType()
    else:
        return None
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * 
def check_the_type(expression, expected_type ,model, var_name=None) -> bool:
    """ This function checks wether the expession has the expected type, e.g:
        check_the_type('5+"s"', StrType() ,model) -> False"""
    expression = replace_variables_with_dummy(expression,model, var_name)
    if is_string(expression, model) and (expected_type == StrType() or str(expected_type) == 'str'):
        return True
    elif überprüfe_rückgabe_typ(expression, str(expected_type) ,model, var_name):
        return True  
    elif is_boolean_expression(expression, model, var_name) and (expected_type == BoolType() or str(expected_type) == 'bool'):
        return True
    else:
        return False
####END OF HELPER FUNCTIONS####   &  ####START OF MAIN_FUNCTIONS####
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def description_handler(command, model) -> bool:
    """ description_handler('description: A simple program', model) ->  #A simple program """
    if model.given['description'] == True:
        print('You have already given the description!')
        return False
    model.description = command[len("description:"):].strip()
    print("Description successful *_*")
    model.given['description'] = True
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def signature_handler(command, model) -> bool:
    """ signature_handler(signature: main: (int, bool) -> str, model) -> def main ([0]:int, [1]:bool) -> str: """
    if model.given['description'] == False:
        print("\n",'Description part is missed!',sep="")
        return False
    elif model.given['signature'] == True:
        print("\n",'You have already given the signature!',sep="")
        return False
    part = command[len("signature:"):].strip()
    if not parser.check_signature(part):
        print("\n","Signature has not the right Format!",sep="")
        return False
    else:
        part = command[len("signature:"):].strip()
        name_and_types = part.split(":")
        model.name = name_and_types[0].strip()
        types_part = name_and_types[1].strip()
        parser.extract_direct_types(types_part, model)
        for i,lst in enumerate(model.args):
            lst.temporary_value.index =  i 
        model.update_holes_index()
        decorate_the_actual_hole(model)
        print("\n", model, sep="")
        print("\n","Signature part is saved *_*",sep="")
        model.given['signature'] = True
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def let_handler(command, model) -> bool:
    """ let_handler('let: x:int', model) -> x:int = [some_hole_number]"""
    if model.given['signature'] == False or model.given['description'] == False:
        print("\n",'A priority command is missed!',sep="")
        return False
    if model.return_expression is not None:    
        print("\n",'You are not allowed to intialize new variables after you have filled the reutrn hole.',sep="")
        return False
    if model.switch_pointer < len(model.free_args_list):
        if model.args[get_index(model.switch_pointer, model, model.args)].name is not None:
            print("\n",'The selected hole expects a name and is already filled!',sep="")
        else:
            print("\n",'The selected hole expects a name, not an expression!',sep="")
        return False
    elif model.switch_pointer < len(model.shared_variables_list):
        print("\n",'The selected hole expects an expression, not a statement!',sep="")
        return False
    else:
        local_variable = command[len("let:"):].strip()       
        res = save_local_variables(local_variable, model)
        if res == True:
            model.update_holes_index()
            print("\n","A new expression is saved *_*",sep="")
            decorate_the_actual_hole(model)
            print("\n", model, sep="")
        else:
            print("\n","Assumption is not ok. There is something wrong!",sep="")
            return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def intro_handler(command, model) -> bool:
    """ intro_handler('intro: n', model) -> def main (n:int, [1]:bool) -> str """
    if model.given['signature'] == False or model.given['description'] == False:
        print("\n",'A priority command is missed!',sep="")
        return False
    part = command[len("intro:"):].strip()
    text = part.split()
    if all(arg.name is not None for arg in model.args):
        print("\n",'All names_holes are already filled!',sep="")
        return False
    elif model.switch_pointer >= len(model.shared_variables_list) and not model.return_expression_hole.index:
        print("\n",'The selected hole expects a statement not a name!',sep="")
        return False
    elif model.switch_pointer >= len(model.free_args_list):
        print("\n",'The selected hole expects an expression, not a name!',sep="")
        return False
    elif len(text) > 1:
        print("\n",'I expect one variable at once!',sep="")
        return False
    elif part != None and (part in model.args_names_list or part in model.assumptions_names_list):
        print("\n","You have already given some variable with this name!",sep="")
        return False
    elif not parser.is_valid_name(part):
        print("\n",'Invalid input name',sep="")
        return False
    else:
        if model.switch_pointer < len(model.free_args_list):
            if model.free_args_list[model.switch_pointer].name != None:
                print("\n",'This hole is already filled!',sep="")
                return False
            else:
                index = get_index(model.switch_pointer ,model, model.args)
                model.args[index].name = part
                model.args[index].temporary_value.actual_hole = False
                model.variables[part] = model.args[index].type
                model.update_holes_index()
                print("\n","A new input name is saved *_*",sep="")
                decorate_the_actual_hole(model)
                print("\n", model, sep="")
                if all(arg.name is not None for arg in model.args):
                    print("\n",'All input names are filled!',sep="")
                return False
        else:
            print("\n",'The selected hole does not expect a name!',sep="")
            return False
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def switch_handler(command, model) -> bool:
    """ This function goes internally to the desired hole, if it is available but if not then it goes
        to the first open hole in the program. User gives things like:  switch: [2]     """
    if model.given['signature'] == False or model.given['description'] == False:
        print("\n",'A priority command is missed!',sep="")
        return False
    command_part = command[len("switch:"):].strip()
    part1_index = command_part.find("[")
    part2_index = command_part.rfind("]")
    Hole_index = command_part[part1_index+1:part2_index].strip()
    if not isinstance(eval(Hole_index), int):
        print("\n",'Invalid input!',sep="")
        return False
    Hole_index = int(Hole_index)
    model.switch_mode = True
    #No holes more
    if Hole_index == 0 and len(model.shared_variables_list) == 0 and model.return_expression is not None:
        print('All holes are filled!')
        return False
    elif Hole_index == model.switch_pointer :
        print("\n",'You are already in this hole!',sep="")
        return False
    elif Hole_index < len(model.shared_variables_list):
        model.switch_pointer = Hole_index
        decorate_the_actual_hole(model)
        print('\n'+f'You are now in the {Hole_index}th Hole!',sep="")
        print("\n", model, sep="")
        return False
    elif Hole_index == len(model.shared_variables_list):
        if model.return_expression != None:
            print('\n'+'This is the return hole which is already filled!',sep="")
            move_to_the_first_open_hole(model)
            model.switch_mode = False
        #it means we did not give the return: command at all, otherwise it would have got some index
        elif model.return_expression_hole.index is None:
            model.switch_pointer = Hole_index
            decorate_the_actual_hole(model)
            print("\n", model, sep="")
        elif Hole_index == model.return_expression_hole.index:
            print("\n",'You are in the return hole!',sep="")
            decorate_the_actual_hole(model)
            print("\n", model, sep="")
        return False
    elif Hole_index > len(model.shared_variables_list) : # +1 because of return hole
        print('\n'+'The selected hole does not exist!',sep="")
        move_to_the_first_open_hole(model)
        return False
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def fill_handler(command, model) -> bool:
    """ The user gives things like: fill: 4 , according to the hole he is filling """
    if model.given['signature'] == False or model.given['description'] == False:
        print("\n",'A priority command is missed!',sep="")
        return False
    elif model.return_expression is not None and len(model.shared_variables_list) == 0:
        print('All holes are filled!')
        return False
    statement = command[len("fill:"):].strip()
    if model.switch_pointer == model.return_expression_hole.index:
        return return_handler_processing(statement, model)
    elif model.switch_pointer < len(model.free_args_list):
        print("\n",'The selected hole expects a name not an expression!', sep='')
        return False
    elif len(model.shared_variables_list) == model.switch_pointer and model.return_expression_hole.index is None:
        print("\n",'The selected hole expects a statement not an expression!',sep="")
        return False
    elif len(model.assumptions_names_list) >= len(model.statements):
        res = save_assumptions(statement, model)
    else:
        print("\n","This is a statement hole not an expression hole!",sep="")
        return False
    if res == True:
        model.update_holes_index()
        print("\n","A new Statement is saved *_*",sep="")
        move_to_the_first_open_hole(model)
        decorate_the_actual_hole(model)
        print("\n", model, sep="")
        #add the statement in model.statements
        model.statements.append(next(
            (var for var in reversed(model.assumptions) if var.temporary_value.index is not None),None))
    else:
        print("\n","Assumption is not defined!",sep="")
        return False
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def return_handler(command, model):
    """ This Function will be called when the user commands return: """
    if model.given['signature'] == False or model.given['description'] == False:
        print("\n",'A priority command is missed!',sep="")
        return False
    if model.return_expression_hole.index is not None:
        print("\n","you have already given return command!",sep="")
        return False
    expression = command[len("return:"):].strip(); expression = expression.strip()
    if len(expression) > 0:
        print("\n",'Invalid command Format!',sep="")
    else:
        print("\n",'Return Command is applied!', sep="")
        model.return_expression_hole.index = model.switch_pointer
        decorate_the_actual_hole(model)
        model.return_expression_hole.actual_hole = True
        print("\n", model, sep="")
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def return_handler_processing(statement, model) -> bool:
    """ Tis function is a helper function for fill_handler which concerns about return expression.
    The user gives a command like: fill:4+x and if the type matches it will  be saved, and there will be no other
    chance to change it. But if the type does not match, then the user will be given infinite chances """
    if model.return_expression is not None:
        print("\n","you have already given return expression!",sep="")
        return False
    expression = statement.strip()
    res = check_the_type(expression, model.return_type ,model)
    if res:
        model.return_expression = expression
        print("\n","return_expression part is saved *_*",sep="")
        decorate_the_actual_hole(model)
        move_to_the_first_open_hole(model)
        print("\n", model, sep="")
        return False 
    else:                                 
        print("\n","Invalid return-type",sep="")
        return False
    return False
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def finish_handler(command, model) -> bool:
    """ when the user gives: finish: and all important commands are given correctly and every hole is filled with the right type -> end the program successfully """
    if model.given['signature'] == False or model.given['description'] == False or model.return_expression is None:
        print("\n",'A priority command is missed!',sep="")
        return False
    the_rest = command[len("finish:"):].strip()
    if len(the_rest) > 0:
        print('\n', 'Invalid command!', sep='')
        return False
    #we can't finish when there are still open holes
    if model.assumptions:
        if any(var.value == None for var in model.assumptions):
            print("\n","Not all expression holes have been filled yet!",sep="")
            return False
    if model.args:
        if any(var.name == None for var in model.args):
            print("\n","Not all Names holes have been filled yet!",sep="")
            return False
            
    if model.return_expression is None:
        print("\n","Your program is not complete, you have not provided any valid return expression!",sep="")
        return False
    else:
        model.given["finish"] = True
        #show the full program with the description
        print("\n",'#'+ model.description, sep="")
        print("\n",model,sep="")
        print("\n")
        print('Implementation successful')
        return True
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def tactic_interpreter(command, model):
    """ The function for handling the commands through the helper function tactic_interpreter_main"""
    if type(command) == list:
        for item in command:
            tactic_interpreter_main(item, model)
    else:
        tactic_interpreter_main(command, model)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def tactic_interpreter_main(command, model):
    """ Helper function for tactic_interpreter, it handles all commands """
    if model.given['finish'] == True:
        print('You have already finished you program!')
        return True
    if command.startswith("description:"):
        return description_handler(command, model)
    
    elif command.startswith("signature:"):
        return signature_handler(command,model)

    elif command.startswith("intro:"):  
        return intro_handler(command,model)

    elif command.startswith("let:"):  
        return let_handler(command,model)

    elif command.startswith("fill:"):
        return fill_handler(command,model)

    elif command.startswith("switch:"):
        return switch_handler(command,model)

    elif command.startswith("return:"):
        return return_handler(command,model)

    elif command.startswith("finish:"):
        return finish_handler(command,model)
    else:
        print("You have a type error!")
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def tutor_loop():
    """ The main function of the program, it takes inputs from user, decides in which mode are we, give command to process_tactic
        which reads command and together with tactic_interpreter they handle all the commands """
    model = ProgramModel()
    print("Gib einen Befehl ein:  ")
    command = input("").strip()
    global modus
    if command.endswith(".txt"):
        modus = "file_reading"
        while parser.process_tactic_helper(command, model,tactic_interpreter) == False:
            parser.process_tactic_helper(command, model,tactic_interpreter)       
    else:
        modus = "interaktiv"
        #for the first line
        if parser.process_tactic(command, model,tactic_interpreter):
            return
        counter = 0
        while True:
            commandi = input("").strip()
            parser.process_tactic(commandi, model, tactic_interpreter)
            if commandi == "":
                counter += 1
            if counter == 1:
                break
    return
tutor_loop()

