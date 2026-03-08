import sys
from main_register import REGISTERS
from main_instruction import *
from helper_functions import check_imm , decimal_to_binary

#we need to first go through files and understand what is to be done
def parse_file(filename):

    instructions = []
    labels = {}

    with open(filename) as f:
        lines = f.readlines()

    pc = 0 # this is the program counter 
    for line in lines:

        line = line.strip()

        if line == "":
            continue

        # here add the function that there should not be two different labels with the same name
        if ":" in line:
            label, rest = line.split(":", 1)
            labels[label.strip()] = pc
            rest = rest.strip()

            if rest != "":
                instructions.append(rest)
                pc += 1

        else:

            instructions.append(line)
            pc += 1

    return instructions, labels


