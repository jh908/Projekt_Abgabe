from dataclasses import is_dataclass, dataclass
from typing import List, Optional

@dataclass(frozen=True)
class Type:
    basic_type: type
@dataclass(frozen=True)
class IntType(Type):
    def __init__(self):
        super().__init__(int)
    def __str__(self):
        return "int"

@dataclass(frozen=True)
class FloatType(Type):
    def __init__(self):
        super().__init__(float)
    def __str__(self):
        return "float"

@dataclass(frozen=True)
class StrType(Type):
    def __init__(self):
        super().__init__(str)
    def __str__(self):
        return "str"

@dataclass(frozen=True)
class ComplexType(Type):
    def __init__(self):
        super().__init__(complex)
    def __str__(self):
        return "complex"

@dataclass(frozen=True)
class BoolType(Type):
    def __init__(self):
        super().__init__(bool)
    def __str__(self):
        return "bool"
#*******************************************************************************
class ProgramModel:
    def __init__(self):
        self.args = []           # The inputs which is list of InputArgument_variables
        self.assumptions = []    # The assumptions which is list of LocalVariable_variables
        self.variables = dict()  # A dictionary which contains all InputArgument(s) and LocalVariable(s) with their types
        self.return_expression = None
        self.return_type = None
        self.return_expression_hole = Hole()
        self.return_counter = 0
        self.description = None
        self.given = {"description":False, "signature":False,"finish":False}
        self.statements = []
        self.switch_mode = False; self.switch_pointer = 0 # both serve for switch_handler

    @property
    def args_names_list(self):
        return [names.name for names in self.args if names]
    @property
    def args_types_list(self):
        return [var.type for var in self.args if var]
    @property
    def assumptions_names_list(self):
        return [names.name for names in self.assumptions if names]
    @property
    def assumptions_types_list(self):
        return [var.type for var in self.assumptions if var]
    
    @property
    def free_assumptions_list(self):
        return [assump for assump in self.assumptions if assump.value == None]
    @property
    def free_args_list(self):
        return [arg for arg in self.args if arg.name == None]
    @property
    def shared_variables_list(self):
        return self.free_args_list + self.free_assumptions_list
    def __str__(self):
        lines = []
        # After you have given the sigature, show me the functions_head and return    
        if self.name:
            arg_list = []
            if len(self.args) > 0:
                for arg in self.args:
                    if arg.name is not None:
                        arg_line = str(arg.name) + ": " + str(arg.type)
                    else:
                        arg_line = str(arg.temporary_value)+ ": " + str(arg.type)
                    arg_list.append(arg_line)
            line = "def "+ str(self.name) + " ("+ ", ".join(arg_list)+ ") -> "+ str(self.return_type) + ":"
            lines.append(line)

            if self.assumptions :
                for assumption in self.assumptions:
                    lines.append("    " +str(assumption))
 
            #show return after assumptions when they are available if not then a hole
            if self.return_expression is not None:
                lines.append(f"    return {self.return_expression}")
            elif self.return_expression_hole.actual_hole:
                if self.return_expression_hole.index is not None:
                    lines.append(f"    return [{self.return_counter}*]")  # ohne return
                else:
                    lines.append(f"    [{self.return_counter}*]")
            elif self.return_expression_hole.index is not None:
                lines.append(f"    return  [{self.return_expression_hole.index}]")
            else:
                lines.append(f"    [{self.return_counter}]")
                    
            #merge all to one string
        return "\n".join(lines)

    def update_holes_index(self):
        self.return_counter = 0
        shared_variables_list = self.args + self.assumptions
        for i, arg in enumerate(shared_variables_list):
            if (arg.name is None and arg in self.args) or (arg in self.assumptions and arg.value is None):
                self.return_counter += 1 
        for i,arg in enumerate(shared_variables_list):
            l = shared_variables_list[:i]
            sub_list = []
            for var in l:
                if var.name is None and var in self.args:
                    sub_list.append(var)
                elif var in self.assumptions:
                    if var.value == None:
                        sub_list.append(var)
            arg.temporary_value.index =  len(sub_list)
#************************************************************************************************************
class Variable:
    def __init__(self,type_obj:Type):
        self.type = type_obj
        self.name = None
        self.value = None
        self.temporary_value = Hole() #like ** [2] ** will be filled in save_local_variables temporarily, till we have value for this variable

    def __str__(self):
        if self.value is not None:
            return f"{self.name}: {self.type} = {self.value}"
        else:
            return f"{self.name}: {self.type} = {self.temporary_value}"
#************************************************************************************************************
class Hole:
    def __init__(self):
        self.index = None
        self.actual_hole = False
    def __str__(self):
        if self.actual_hole == True:
            return '['+ str(self.index) +'*]'
        else:
            return '['+ str(self.index) +']'
