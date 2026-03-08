from main_register import REGISTERS
from main_instruction import *
from helper_functions import decimal_to_binary, check_imm

def read_file(filename):

    instructions = []
    labels = {}

    with open(filename) as f:
        lines = f.readlines()
    
    if len(lines) == 0:
        raise ValueError("Error: The file is empty")

    pc = 0 

    for i in lines:

        i = i.strip() 

        if len(i) == 0:
            continue

        if ":" in i:

            parts = i.split(":", 1)

            label = parts[0].strip()
            instruction_text = parts[1].strip()

            if label in labels:
                raise ValueError("Duplicate label found: " + label)

            labels[label] = pc

            instruction_text = str(instruction_text)

            if instruction_text != "":
                instructions.append(instruction_text)
                pc = pc + 1

        else:

            temp = i.strip()
            instructions.append(temp)
            pc = pc + 1

    return instructions, labels
