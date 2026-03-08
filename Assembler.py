import sys
from registers import REGISTERS
from instructions import *
from helper_functions import decimal_to_binary, check_imm

def parse_file(filename):

    instructions = []
    labels = {}

    with open(filename) as f:
        lines = f.readlines()

    pc = 0 

    for i in lines:

        i = i.strip()

        if len(i) == 0:
            continue

        if ":" in i:

            parts = i.split(":", 1)

            label = parts[0].strip()
            rest = parts[1].strip()

            if label in labels:
                raise ValueError("Duplicate label found: " + label)

            labels[label] = pc

            rest = str(rest)

            if rest != "":
                instructions.append(rest)
                pc = pc + 1

        else:

            temp = i.strip()

            temp = " ".join(temp.split())

            instructions.append(temp)

            pc = pc + 1

    return instructions, labels

def encode(instruction, pc, labels):

    instruction = str(instruction)

    temp = instruction

    if "," in temp:
        temp = temp.replace(",", " ")

    if "(" in temp:
        temp = temp.replace("(", " ")

    if ")" in temp:
        temp = temp.replace(")", " ")

    parts = temp.split()

    op = parts[0]

    op = str(op)

    if op in R_TYPE:

        rd = REGISTERS[parts[1]]
        rs1 = REGISTERS[parts[2]]
        rs2 = REGISTERS[parts[3]]
        opcode, funct3, funct7 = R_TYPE[op]
        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return str(result)
    
    if op in I_TYPE:
        rd = REGISTERS[parts[1]]
        if op == "lw":
            imm = int(parts[2])
            rs1 = REGISTERS[parts[3]]
        else:
            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])
        imm = check_imm(imm, 12)
        opcode, funct3 = I_TYPE[op]
        imm_bin = decimal_to_binary(imm, 12)
        result = imm_bin + rs1 + funct3 + rd + opcode
        return str(result)
    
    if op in S_TYPE:
        rs2 = REGISTERS[parts[1]]
        imm = int(parts[2])
        rs1 = REGISTERS[parts[3]]
        imm = check_imm(imm, 12)
        opcode, funct3 = S_TYPE[op]

        imm_bin = decimal_to_binary(imm, 12)

        part1 = imm_bin[:7]
        part2 = imm_bin[7:]
        result = part1 + rs2 + rs1 + funct3 + part2 + opcode
        return str(result)
    
    if op in B_TYPE:

        rs1 = REGISTERS[parts[1]]
        rs2 = REGISTERS[parts[2]]
        target = parts[3]

        if target.isdigit():
            offset = int(target)

        else:
            if target not in labels.keys():
                raise ValueError("label is undefined")

            target_pc = labels[target]
            offset = (target_pc - (pc + 1)) * 4

        offset = check_imm(offset, 13)

        opcode, funct3 = B_TYPE[op]

        imm = decimal_to_binary(offset, 13)

        result = imm[0] + imm[2:8] + rs2 + rs1 + funct3 + imm[8:12] + imm[1] + opcode

        return str(result)
    
    if op in J_TYPE:

        rd = REGISTERS[parts[1]]

        label = parts[2]

        if label not in labels.keys():
            raise ValueError("label is undefined")

        offset = (labels[label] - pc - 1) * 4

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return str(result)

    raise ValueError("Instruction given is invalid")

    if op in U_TYPE:

        rd = REGISTERS[parts[1]]
        imm = int(parts[2])

        opcode = U_TYPE[op]

        imm_bin = decimal_to_binary(imm, 20)

        result = imm_bin + rd + opcode

        return str(result)