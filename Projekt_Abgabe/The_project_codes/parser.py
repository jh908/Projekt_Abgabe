from data_model import ProgramModel, Variable, Type, IntType, FloatType, ComplexType, StrType, BoolType
import re, keyword

basic_types = {"int", "bool", "str", "float", "complex"}

#The following 5 functions concern about the signature ↓

def is_valid_name(name: str) -> bool:
    """This function checks whether a name is available in Python."""
    return name.isidentifier() and not keyword.iskeyword(name)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def check_signature(s):
    """ This function checks the signature for syntactic correctness, according to the following rules:
        1. Names must have the same rules like Function name convention in python.
        2. One Input, with or without parantheses is accpeted format.
        3. More than one input or no input, parantheses are mandatory.
        4. all Types must be basic types.
        5. No redundant commas or so paranthses, but white spaces are ok. """
    try:
        name, types_part = s.split(':')
    except Exception:
        return False
    if not is_valid_name(name):
        print('invalid signature_name!')
        return False
    if '->' not in types_part:
        return False
    else: 
        args_types ,return_type = types_part.split('->')
        args_types = args_types.strip()
        if return_type.strip() not in basic_types:
            return False
        if not(args_types.startswith('(') and args_types.endswith(')')):
            if args_types not in basic_types:
                return False
            return True
        else:
            inner = args_types[1:-1].strip()
            args_types_list = args_types[1:-1].split(',')
            if inner == "":
                return True
            else:
                args_types_list = [arg.strip() for arg in args_types_list]
                for arg in args_types_list:
                    if arg not in basic_types:
                        return False
    return True
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * 
def extract_direct_types(signature_without_name:str, model):
    """ This Function extract the types of in the signature and fills them in the model """
    res = []
    args_part, return_part = signature_without_name.split('->')
    model.return_type, args_part = return_part.strip(), args_part.strip()
    if '(' not in args_part:#it means we have one input
        res.append(args_part.strip())
    else:
        inner = args_part[1:-1].strip()
        args_types_list = args_part[1:-1].split(',')
        args_types_list = [arg.strip() for arg in args_types_list]
        if inner == "":#it means no inputs
            pass
        else:#it means one input or more
            res = args_part[1:-1].split(',')
    for i in range(len(res)):
        model.args.append(Variable(res[i].strip()))
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def process_tactic_helper(command,model, tactic_interpreter_func):
    """ This function takes the input_commands from the user and give it at the end to tactic_interpreter function to handle them.
        This process in this function is done in file_reading_mode """
    if command.endswith(".txt"):
        commands = ["signature", "description", "testing", "intro", "assume", "return", "finish"]
        blocks = []            # Sorted list of all commands blocks
        current_block = []     # Current block (List of lines)
        current_command = None # Current command
        with open(command, "r", encoding="utf-8") as file:
            for line in file:
                stripped = line.strip()
                # Check if line starts with one of the commands
                found_command = next((cmd for cmd in commands if stripped.startswith(cmd)), None)

                if found_command:
                    #Start a new block (save the old one, if available)
                    if current_block:
                        blocks.append(current_block)
                    current_block = [stripped]
                    current_command = found_command
                else:
                    #line belongs to the current block (if there is open one)
                    if current_command:
                        current_block.append(stripped)

            #Do not forget the last block
            if current_block:
                blocks.append(current_block)
            flat_blocks = [line for block in blocks for line in block]
            ress = []
            current_group = []

            for item in flat_blocks:
                if item.strip() == "":
                    if current_group:
                        ress.append(" ".join(current_group))
                        current_group = []
                    else:
                        #Empty lines but no previous group -> just pass
                        continue           
                else:
                    current_group.append(item)
            #if anything remains at the end
            if current_group:
                ress.append(" ".join(current_group))

            ress = [item for item in ress if item != ""]
    return tactic_interpreter_func(ress, model)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
def process_tactic(command, model, tactic_interpreter_func):
    """ This  function does the same as process_tactic_helper but in the interactive mode """
    lines = []
    #Add the first line
    lines.append(command)
    while True:
        try:
            line = input()
        except EOFError:
            break
        #If the user just presses Enter (i.e., an empty line) -> exit
        if line.strip() == "":
            break
        #If the user adds more than one line at once(i.e., with copy_paste) -> check for duplicate line breaks
        split_lines = line.splitlines()
        if "" in [l.strip() for l in split_lines]:
            lines.extend(split_lines)
            break
        else:
            lines.append(line)
    #Merge all to one string
    full_command = "\n".join(lines)
    #Give it to tactic_interpreter
    return tactic_interpreter_func(full_command, model)
#* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
