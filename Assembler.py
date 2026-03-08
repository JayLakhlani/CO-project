import sys
from registers import REGISTERS
from instructions import *
from helper_functions import decimal_to_binary, check_imm

OPERAND_COUNT={
"add":3,"sub":3,"sll":3,"slt":3,"sltu":3,"xor":3,"srl":3,"or":3,"and":3,
"addi":3,"lw":2,"sltiu":3,"jalr":3,
"sw":2,"beq":3,"bne":3,"blt":3,"bge":3,"bltu":3,"bgeu":3,"lui":2,"auipc":2,"jal":2}

def validate_register(reg):
    if reg not in REGISTERS:
        raise ValueError("Invalid register: " + reg)

def validate_immediate(val):
    try:
        int(val)
    except:
        raise ValueError("Immediate must be an integer")

def validate_instruction(parts):

    if len(parts)==0:
        raise ValueError("Empty Instruction")

    op = parts[0]

    if op not in R_TYPE and op not in I_TYPE and op not in S_TYPE and op not in B_TYPE and op not in U_TYPE and op not in J_TYPE:
        raise ValueError("Invalid instruction")
    if op in OPERAND_COUNT:
        expected=OPERAND_COUNT[op]
        given=len(parts)-1
        if given!=expected:
            raise ValueError("Wrong number of operands")
        

def read_file(filename):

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
    validate_instruction(parts)
    op = parts[0]

    op = str(op)

    if op in R_TYPE:
        validate_register(parts[1])
        validate_register(parts[2])
        validate_register(parts[3])

        rd = REGISTERS[parts[1]]
        rs1 = REGISTERS[parts[2]]
        rs2 = REGISTERS[parts[3]]
        opcode, funct3, funct7 = R_TYPE[op]
        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return str(result)
    
    if op in I_TYPE:
        validate_register(parts[1])
        rd = REGISTERS[parts[1]]
        if op == "lw":
            validate_immediate(parts[2])
            validate_register(parts[3])
            
            imm = int(parts[2])
            rs1 = REGISTERS[parts[3]]
        else:
            validate_register(parts[2])
            validate_immediate(parts[3])
            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])
        imm = check_imm(imm, 12)
        opcode, funct3 = I_TYPE[op]
        imm_bin = decimal_to_binary(imm, 12)
        result = imm_bin + rs1 + funct3 + rd + opcode
        return str(result)
    
    if op in S_TYPE:
        validate_register(parts[1])
        validate_register(parts[3])
        validate_immediate(parts[2])
        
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
        validate_register(parts[1])
        validate_register(parts[2])
        

        rs1 = REGISTERS[parts[1]]
        rs2 = REGISTERS[parts[2]]
        target = parts[3]

        if target.lstrip('-').isdigit():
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
        validate_register(parts[1])

        rd = REGISTERS[parts[1]]

        label = parts[2]

        if label not in labels.keys():
            raise ValueError("label is undefined")

        offset = (labels[label] - pc - 1) * 4

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return str(result)

    if op in U_TYPE:
        validate_register(parts[1])
        validate_immediate(parts[2])

        rd = REGISTERS[parts[1]]
        imm = int(parts[2])

        opcode = U_TYPE[op]

        imm_bin = decimal_to_binary(imm, 20)

        result = imm_bin + rd + opcode

        return str(result)
    
    raise ValueError("Instruction given is invalid")

def main():

    if len(sys.argv) < 2:

        print("Please provide an input assembly (.asm) file")
        sys.exit(1)

    filename = sys.argv[1]

    filename = str(filename)

    instructions, labels = read_file(filename)

    if len(instructions) == 0:
        print("The file is empty!")
        sys.exit(1)

    last_inst = instructions[-1]

    halt = last_inst.replace(" ","")
    if halt!="beqzero,zero,0":
        print("Missing Virtual Halt instruction")
        sys.exit(1)

    for pc, inst in enumerate(instructions):

        try:
            inst = str(inst)
            binary = encode(inst, pc, labels)
            binary = str(binary)
            print(binary)

        except Exception as e:

            print("Error at line", pc + 1, ":", e)
            sys.exit(1)


if __name__ == "__main__":
    main()
