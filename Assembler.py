import sys
from registers import REGISTERS
from instructions import *
from helper_functions import *
from error_handler import *


# Reads the assembly program and separates instructions and labels
def read_file():

    instructions = [] # list that will store all instructions
    labels = {}       # stores label name → instruction number
    
    # Reads the input assembly code
    lines = sys.stdin.readlines()

    pc = 0 # program counter (tracks instruction position)

    for i in lines:

        i = i.strip()

        if len(i) == 0:  # Skip blank lines
            continue

        if ":" in i:     # If a label appears in the line

            parts = i.split(":", 1)

            label = parts[0].strip()
            rest = parts[1].strip()
            
            # Check that label name is valid and not repeated
            validate_label_name(label)
            validate_duplicate_label(label, labels)
            
            # Save label location
            labels[label] = pc

            # If an instruction exists after the label
            if rest != "":
                instructions.append(rest)
                pc = pc + 1

        else:

            # Clean extra spaces in instruction
            temp = i.strip()

            temp = " ".join(temp.split())

            instructions.append(temp)

            pc = pc + 1

    return instructions, labels

# Converts a single instruction into its binary machine code
def encode(instruction, pc, labels):

    temp = instruction

    # Remove commas and brackets so splitting is easier
    if "," in temp:
        temp = temp.replace(",", " ")

    if "(" in temp:
        temp = temp.replace("(", " ")

    if ")" in temp:
        temp = temp.replace(")", " ")

    parts = temp.split()

    # Check if instruction structure is valid
    validate_instruction(parts, R_TYPE, I_TYPE, S_TYPE, B_TYPE, U_TYPE, J_TYPE)
    op = parts[0]

    
    # ---------- R-TYPE ----------
    if op in R_TYPE:

        # Check register inputs  
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        validate_register(parts[2],REGISTERS)
        validate_register_format(parts[2])
        validate_register_range(parts[2])
        
        validate_register(parts[3],REGISTERS)
        validate_register_format(parts[3])
        validate_register_range(parts[3])
        

        rd = REGISTERS[parts[1]]        # destination register
        rs1 = REGISTERS[parts[2]]       # source register 1
        rs2 = REGISTERS[parts[3]]       # source register 2
        opcode, funct3, funct7 = R_TYPE[op]

        # Combine all binary fields to form the final instruction
        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return result
    
    # ---------- I-TYPE ----------
    if op in I_TYPE:
        validate_register(parts[1],REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        
        rd = REGISTERS[parts[1]]

        # Special case: load instruction uses memory format
        if op == "lw":                           
            validate_memory_operand(parts)
            
            validate_immediate(parts[2])

            validate_register_format(parts[3])
            validate_register_range(parts[3])
            validate_register(parts[3],REGISTERS)
            
            imm = int(parts[2])                    # memory offset 
            rs1 = REGISTERS[parts[3]]              # base register
        else:         
             # standard I-type
            validate_register_format(parts[2])
            validate_register_range(parts[2])
            validate_register(parts[2],REGISTERS)
            validate_immediate(parts[3])
            
            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])

        # Ensure the immediate fits allowed bit size
        imm = check_imm(imm, 12)
        opcode, funct3 = I_TYPE[op]
        imm_bin = decimal_to_binary(imm, 12)
        result = imm_bin + rs1 + funct3 + rd + opcode
        return result
    
    # ---------- S-TYPE ----------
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
        
        # immediate split across two fields
        part1 = imm_bin[:7]
        part2 = imm_bin[7:]
        result = part1 + rs2 + rs1 + funct3 + part2 + opcode
        return result
    
    # ---------- B-TYPE ----------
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

        # numeric offset
        if target.lstrip('-').isdigit():
            validate_immediate(target)
            offset = int(target)

        else:  # label branch target
            validate_label_defined(target, labels)

            target_pc = labels[target]
            # PC-relative branch offset
            offset = (target_pc - (pc + 1)) * 4

        offset = check_imm(offset, 13)

        opcode, funct3 = B_TYPE[op]

        imm = decimal_to_binary(offset, 13)
        
        # branch bit rearrangement
        result = imm[0] + imm[2:8] + rs2 + rs1 + funct3 + imm[8:12] + imm[1] + opcode

        return result
    
    # ---------- J-TYPE ----------
    if op in J_TYPE:
        validate_register_format(parts[1])
        validate_register_range(parts[1])
        validate_register(parts[1],REGISTERS)

        rd = REGISTERS[parts[1]]

        label = parts[2]
        
        validate_label_defined(label, labels)

        # PC-relative jump offset
        offset = (labels[label] - pc - 1) * 4
        offset = check_imm(offset, 21)

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return result
    
   # ---------- U-TYPE ----------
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

# Program entry point
def main():

    instructions, labels = read_file()

    if len(instructions) == 0:
        print("The file is empty!")
        sys.exit(1)
    
    # check for mandatory virtual halt instruction
    last_inst = instructions[-1]

    halt = last_inst.replace(" ","")
    if halt!="beqzero,zero,0":
        print("Missing Virtual Halt instruction")
        sys.exit(1)
    
    # encode each instruction
    for pc, inst in enumerate(instructions):

        try:
            binary = encode(inst, pc, labels)
            print(binary)

        except Exception as e:

            # show error with line number
            print("Error at line", pc + 1, ":", e)
            sys.exit(1)


if __name__ == "__main__":
    main()
