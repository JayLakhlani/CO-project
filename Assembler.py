import sys
from registers import REGISTERS
from instructions import *
from helper_functions import *
from error_handler import *


# This function reads the assembly program from input and seperates the instuction and labels
def read_file():

    instructions = []  
    labels = {}        
    
    lines = sys.stdin.readlines()

    pc = 0   #program counter

    for i in lines:

        i = i.strip() 

        if len(i) == 0:
            continue

        # if : is present it means there is a label in the line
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


# This function converts one assembly instruction to binary machine code
def encode(instruction, pc, labels):

    temp = instruction

    # removing commas and brackets so splitting becomes easier
    if "," in temp:
        temp = temp.replace(",", " ")

    if "(" in temp:
        temp = temp.replace("(", " ")

    if ")" in temp:
        temp = temp.replace(")", " ")

    parts = temp.split()

    validate_instruction(parts, R_TYPE, I_TYPE, S_TYPE, B_TYPE, U_TYPE, J_TYPE)

    op = parts[0]  

    
    # ---------- R TYPE INSTRUCTIONS ----------
    # format example : add rd rs1 rs2
    if op in R_TYPE:

        # validating registers
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        validate_register(parts[2],REGISTERS)
        validate_register_format(parts[2])
        validate_register_range(parts[2])
        
        validate_register(parts[3],REGISTERS)
        validate_register_format(parts[3])
        validate_register_range(parts[3])
        
        rd = REGISTERS[parts[1]]     # destination register
        rs1 = REGISTERS[parts[2]]    # source register 1
        rs2 = REGISTERS[parts[3]]    # source register 2

        opcode, funct3, funct7 = R_TYPE[op]

        # joining all fields together to create final 32 bit instruction
        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return result
    

    # ---------- I TYPE INSTRUCTIONS ----------
# handles instructions like addi rd rs1 imm
    if op in I_TYPE:
    # validate destination register
        validate_register(parts[1],REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        rd = REGISTERS[parts[1]]

        # lw instruction uses memory format like lw rd imm(rs1)
        if op == "lw":

            validate_memory_operand(parts)
            validate_immediate(parts[2])

            validate_register_format(parts[3])
            validate_register_range(parts[3])
            validate_register(parts[3],REGISTERS)
            
            imm = int(parts[2])       # offset value
            rs1 = REGISTERS[parts[3]]

        else:

            validate_register_format(parts[2])
            validate_register_range(parts[2])
            validate_register(parts[2],REGISTERS)

            validate_immediate(parts[3])
            
            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])

        # checking if immediate fits in required bits
        imm = check_imm(imm, 12)

        opcode, funct3 = I_TYPE[op]

        imm_bin = decimal_to_binary(imm, 12)
    # final instruction format: imm | rs1 | funct3 | rd | opcode
        result = imm_bin + rs1 + funct3 + rd + opcode

        return result
    

    # ---------- S TYPE INSTRUCTIONS ----------
    # example : sw rs2 imm(rs1)
    if op in S_TYPE:
        #check if the memory operand format is correct
        validate_memory_operand(parts)
    # validate the register whose value we are storing (rs2)
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)
    # validate the base register used for the memory address (rs1)
        validate_register_format(parts[3])
        validate_register_range(parts[3])
        validate_register(parts[3],REGISTERS)
        # check that the immediate offset is a valid number
        validate_immediate(parts[2])
        
        rs2 = REGISTERS[parts[1]]
        imm = int(parts[2])
        rs1 = REGISTERS[parts[3]]

        imm = check_imm(imm, 12)

        opcode, funct3 = S_TYPE[op]
    # convert immediate to 12-bit binary
        imm_bin = decimal_to_binary(imm, 12)
        
        # S type splits the immediate into two parts
        # first 7 bits go to the start, last 5 bits go near the end
        part1 = imm_bin[:7]
        part2 = imm_bin[7:]

        result = part1 + rs2 + rs1 + funct3 + part2 + opcode #final 32 bit instruction

        return result
    

    # B type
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

        # if branch target is given as a number
        if target.lstrip('-').isdigit():

            validate_immediate(target)

            offset = int(target)

        else:

            # if target is a label
            validate_label_defined(target, labels)

            target_pc = labels[target]

            # calculating PC relative offset
            offset = (target_pc - (pc + 1)) * 4

        offset = check_imm(offset, 13)

        opcode, funct3 = B_TYPE[op]

        imm = decimal_to_binary(offset, 13)
        
        result = imm[0] + imm[2:8] + rs2 + rs1 + funct3 + imm[8:12] + imm[1] + opcode

        return result
    

    # J Type
    if op in J_TYPE:

        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)

        rd = REGISTERS[parts[1]]

        label = parts[2]

        validate_label_defined(label, labels)

        # calculating jump offset relative to current PC
        offset = (labels[label] - pc - 1) * 4

        offset = check_imm(offset, 21)

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return result
    

   # ---------- U TYPE INSTRUCTIONS ----------
   # example : lui rd imm
    if op in U_TYPE:

        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)
        
        validate_immediate(parts[2])

        rd = REGISTERS[parts[1]]
        imm = int(parts[2])

        opcode = U_TYPE[op]
        
        # Ensure the immediate fits in 20 bits
        imm = check_imm(imm,20)

        # Convert immediate value to a 20-bit binary string
        imm_bin = decimal_to_binary(imm, 20)

        result = imm_bin + rd + opcode

        return result
    

    # if opcode does not match any type
    raise ValueError("Instruction given is invalid")



# main function where program execution starts
def main():

    # first read file and separate instructions and labels
    instructions, labels = read_file()

    # if no instructions were found
    if len(instructions) == 0:
        print("The file is empty!")
        sys.exit(1)
    
    # checking for mandatory virtual halt instruction
    last_inst = instructions[-1]

    halt = last_inst.replace(" ","")

    if halt!="beqzero,zero,0":
        print("Missing Virtual Halt instruction")
        sys.exit(1)
    
    # encoding every instruction one by one
    for pc, inst in enumerate(instructions):

        try:

            binary = encode(inst, pc, labels)

            print(binary)

        except Exception as e:

            # if any error happens we show line number
            print("Error at line", pc + 1, ":", e)

            sys.exit(1)


# this ensures main() runs when program is executed
if __name__ == "__main__":
    main()
