import sys
from registers import REGISTERS
from instructions import *
from helper_functions import decimal_to_binary, check_imm
from error_handler import (validate_register,validate_immediate,validate_instruction,validate_register_format,validate_register_range,validate_label_name,validate_duplicate_label,validate_label_defined,validate_memory_operand)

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

            validate_label_name(label)
            validate_duplicate_label(label, labels)

            labels[label] = pc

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

 

    temp = instruction

    if "," in temp:
        temp = temp.replace(",", " ")

    if "(" in temp:
        temp = temp.replace("(", " ")

    if ")" in temp:
        temp = temp.replace(")", " ")

    parts = temp.split()
    validate_instruction(parts, R_TYPE, I_TYPE, S_TYPE, B_TYPE, U_TYPE, J_TYPE)
    op = parts[0]

   

    if op in R_TYPE:
        validate_register(parts[1],REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        validate_register(parts[2],REGISTERS)
        validate_register_format(parts[2])
        validate_register_range(parts[2])
        
        validate_register(parts[3],REGISTERS)
        validate_register_format(parts[3])
        validate_register_range(parts[3])
        

        rd = REGISTERS[parts[1]]
        rs1 = REGISTERS[parts[2]]
        rs2 = REGISTERS[parts[3]]
        opcode, funct3, funct7 = R_TYPE[op]
        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return result
    
    if op in I_TYPE:
        validate_register(parts[1],REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        rd = REGISTERS[parts[1]]
        if op == "lw":
            validate_memory_operand(parts)
            
            validate_immediate(parts[2])

            validate_register_format(parts[3])
            validate_register_range(parts[3])
            validate_register(parts[3],REGISTERS)
            
            imm = int(parts[2])
            rs1 = REGISTERS[parts[3]]
        else:
            validate_register_format(parts[2])
            validate_register_range(parts[2])
            validate_register(parts[2],REGISTERS)
            validate_immediate(parts[3])
            
            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])
        imm = check_imm(imm, 12)
        opcode, funct3 = I_TYPE[op]
        imm_bin = decimal_to_binary(imm, 12)
        result = imm_bin + rs1 + funct3 + rd + opcode
        return result
    
    if op in S_TYPE:
        validate_memory_operand(parts)

        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)

        validate_register_format(parts[3])
        validate_register_range(parts[3])
        validate_register(parts[3],REGISTERS)
        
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
        return result
    
    if op in B_TYPE:
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)

        validate_register_format(parts[2])
        validate_register_range(parts[2])
        validate_register(parts[2],REGISTERS)
        

        rs1 = REGISTERS[parts[1]]
        rs2 = REGISTERS[parts[2]]
        target = parts[3]

        if target.lstrip('-').isdigit():
            validate_immediate(target)
            offset = int(target)

        else:
            validate_label_defined(target, labels)


            target_pc = labels[target]
            offset = (target_pc - (pc + 1)) * 4

        offset = check_imm(offset, 13)

        opcode, funct3 = B_TYPE[op]

        imm = decimal_to_binary(offset, 13)

        result = imm[0] + imm[2:8] + rs2 + rs1 + funct3 + imm[8:12] + imm[1] + opcode

        return result
    
    if op in J_TYPE:
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)

        rd = REGISTERS[parts[1]]

        label = parts[2]
        
        validate_label_defined(label, labels)

        
        offset = (labels[label] - pc - 1) * 4
        offset = check_imm(offset, 21)

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return result

    if op in U_TYPE:
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)
        
        validate_immediate(parts[2])

        rd = REGISTERS[parts[1]]
        imm = int(parts[2])

        opcode = U_TYPE[op]
        
        imm = check_imm(imm,20)
        imm_bin = decimal_to_binary(imm, 20)

        result = imm_bin + rd + opcode

        return result
    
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
            
            binary = encode(inst, pc, labels)
            print(binary)

        except Exception as e:

            print("Error at line", pc + 1, ":", e)
            sys.exit(1)


if __name__ == "__main__":
    main()
