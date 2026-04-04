import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from registers import REGISTERS
from instructions import *
from helper_functions import *
from error_handler import *


# This function reads the assembly program from a file and separates instructions and labels
def read_file(input_path):

    instructions = []
    labels = {}

    with open(input_path, 'r') as f:
        lines = f.readlines()

    pc = 0  # program counter (instruction index)

    for i in lines:

        i = i.strip()

        if len(i) == 0:
            continue

        # if ':' is present it means there is a label in the line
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

    # normalize spaces around commas/parens then remove separators
    if "," in temp:
        temp = temp.replace(",", " ")

    if "(" in temp:
        temp = temp.replace("(", " ")

    if ")" in temp:
        temp = temp.replace(")", " ")

    # collapse multiple spaces
    parts = temp.split()

    validate_instruction(parts, R_TYPE, I_TYPE, S_TYPE, B_TYPE, U_TYPE, J_TYPE)

    op = parts[0]

    # ------------------------------------------------------------------
    # R Type  e.g.  add rd, rs1, rs2
    # ------------------------------------------------------------------
    if op in R_TYPE:

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        validate_register(parts[2], REGISTERS)
        validate_register_format(parts[2])
        validate_register_range(parts[2])

        validate_register(parts[3], REGISTERS)
        validate_register_format(parts[3])
        validate_register_range(parts[3])

        rd  = REGISTERS[parts[1]]
        rs1 = REGISTERS[parts[2]]
        rs2 = REGISTERS[parts[3]]

        opcode, funct3, funct7 = R_TYPE[op]

        result = funct7 + rs2 + rs1 + funct3 + rd + opcode

        return result

    # ------------------------------------------------------------------
    # I Type  e.g.  addi rd, rs1, imm   OR   lw rd, imm(rs1)
    # ------------------------------------------------------------------
    if op in I_TYPE:

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        rd = REGISTERS[parts[1]]

        if op == "lw":

            validate_memory_operand(parts)
            validate_immediate(parts[2])

            validate_register(parts[3], REGISTERS)
            validate_register_format(parts[3])
            validate_register_range(parts[3])

            imm = int(parts[2])
            rs1 = REGISTERS[parts[3]]

        else:

            validate_register(parts[2], REGISTERS)
            validate_register_format(parts[2])
            validate_register_range(parts[2])

            validate_immediate(parts[3])

            rs1 = REGISTERS[parts[2]]
            imm = int(parts[3])

        imm = check_imm(imm, 12)

        opcode, funct3 = I_TYPE[op]

        imm_bin = decimal_to_binary(imm, 12)

        result = imm_bin + rs1 + funct3 + rd + opcode

        return result

    # ------------------------------------------------------------------
    # S Type  e.g.  sw rs2, imm(rs1)
    # ------------------------------------------------------------------
    if op in S_TYPE:

        validate_memory_operand(parts)

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        validate_register(parts[3], REGISTERS)
        validate_register_format(parts[3])
        validate_register_range(parts[3])

        validate_immediate(parts[2])

        rs2 = REGISTERS[parts[1]]
        imm = int(parts[2])
        rs1 = REGISTERS[parts[3]]

        imm = check_imm(imm, 12)

        opcode, funct3 = S_TYPE[op]

        imm_bin = decimal_to_binary(imm, 12)

        # S-type splits immediate: upper 7 bits first, lower 5 bits after rs fields
        part1 = imm_bin[:7]
        part2 = imm_bin[7:]

        result = part1 + rs2 + rs1 + funct3 + part2 + opcode

        return result

    # ------------------------------------------------------------------
    # B Type  e.g.  beq rs1, rs2, label_or_imm
    # ------------------------------------------------------------------
    if op in B_TYPE:

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        validate_register(parts[2], REGISTERS)
        validate_register_format(parts[2])
        validate_register_range(parts[2])

        rs1 = REGISTERS[parts[1]]
        rs2 = REGISTERS[parts[2]]

        target = parts[3]

        if target.lstrip('-').isdigit():
            # numeric immediate given directly
            validate_immediate(target)
            offset = int(target)
        else:
            # label — compute PC-relative byte offset
            # FIX: offset is relative to the current instruction's own PC
            validate_label_defined(target, labels)
            target_pc = labels[target]
            offset = (target_pc - pc) * 4

        offset = check_imm(offset, 13)

        opcode, funct3 = B_TYPE[op]

        imm = decimal_to_binary(offset, 13)

        # B-type immediate scramble:
        # [31:25] = imm[12|10:5]  -> imm[0] + imm[2:8]
        # [11:7]  = imm[4:1|11]   -> imm[8:12] + imm[1]
        result = imm[0] + imm[2:8] + rs2 + rs1 + funct3 + imm[8:12] + imm[1] + opcode

        return result

    # ------------------------------------------------------------------
    # J Type  e.g.  jal rd, label_or_imm
    # ------------------------------------------------------------------
    if op in J_TYPE:

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        rd = REGISTERS[parts[1]]

        target = parts[2]

        if target.lstrip('-').isdigit():
            # numeric immediate given directly
            validate_immediate(target)
            offset = int(target)
        else:
            # label — compute PC-relative byte offset
            # FIX: offset is relative to the current instruction's own PC
            validate_label_defined(target, labels)
            offset = (labels[target] - pc) * 4

        offset = check_imm(offset, 21)

        imm = decimal_to_binary(offset, 21)

        opcode = J_TYPE[op]

        # J-type immediate scramble:
        # [31:12] = imm[20|10:1|11|19:12]
        # string: imm[0]+imm[10:20]+imm[9]+imm[1:9]
        result = imm[0] + imm[10:20] + imm[9] + imm[1:9] + rd + opcode

        return result

    # ------------------------------------------------------------------
    # U Type  e.g.  lui rd, imm
    # ------------------------------------------------------------------
    if op in U_TYPE:

        validate_register(parts[1], REGISTERS)
        validate_register_format(parts[1])
        validate_register_range(parts[1])

        validate_immediate(parts[2])

        rd  = REGISTERS[parts[1]]
        imm = int(parts[2])

        opcode = U_TYPE[op]

        imm = check_imm(imm, 20)

        imm_bin = decimal_to_binary(imm, 20)

        result = imm_bin + rd + opcode

        return result

    raise ValueError("Instruction given is invalid")


# main function
def main():

    # ------------------------------------------------------------------
    # Parse command-line arguments
    # Usage: python3 Assembler.py <input_asm> <output_bin> [readable_bin]
    # ------------------------------------------------------------------
    if len(sys.argv) < 3:
        print("Usage: python3 Assembler.py <input_file> <output_file> [readable_file]")
        sys.exit(1)

    input_path    = sys.argv[1]
    output_path   = sys.argv[2]
    readable_path = sys.argv[3] if len(sys.argv) > 3 else None

    instructions, labels = read_file(input_path)

    if len(instructions) == 0:
        print("Error: The file is empty!")
        sys.exit(1)

    # Check mandatory virtual halt as LAST instruction.
    # A valid halt is any "beq zero, zero, <imm_or_label>" at the end.
    # The canonical form is "beq zero,zero,0" but label-based self-loops are also accepted.
    last_inst = instructions[-1]
    last_parts = last_inst.replace(",", " ").split()
    if not (last_parts[0] == "beq" and last_parts[1] in ("zero", "x0") and last_parts[2] in ("zero", "x0")):
        print("Error: Missing Virtual Halt instruction (last instruction must be beq zero,zero,...)")
        sys.exit(1)

    # Encode every instruction and collect results
    binary_lines = []

    for pc, inst in enumerate(instructions):

        try:
            binary = encode(inst, pc, labels)
            binary_lines.append(binary)

        except Exception as e:
            print("Error at line", pc + 1, ":", e)
            sys.exit(1)

    # Write binary output to the file the grader reads
    with open(output_path, 'w') as f:
        for line in binary_lines:
            f.write(line + "\n")

    # Write human-readable copy if a third path was supplied
    if readable_path:
        with open(readable_path, 'w') as f:
            for line in binary_lines:
                f.write(line + "\n")


if __name__ == "__main__":
    main()
