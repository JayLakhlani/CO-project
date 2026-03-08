OPERAND_COUNT={
"add":3,"sub":3,"sll":3,"slt":3,"sltu":3,"xor":3,"srl":3,"or":3,"and":3,
"addi":3,"lw":2,"sltiu":3,"jalr":3,
"sw":2,"beq":3,"bne":3,"blt":3,"bge":3,"bltu":3,"bgeu":3,"lui":2,"auipc":2,"jal":2
}

def validate_register(reg, REGISTERS):
    if reg not in REGISTERS:
        raise ValueError("Invalid register: " + reg)


def validate_immediate(val):
    try:
        int(val)
    except:
        raise ValueError("Immediate must be an integer")


def validate_instruction(parts, R_TYPE, I_TYPE, S_TYPE, B_TYPE, U_TYPE, J_TYPE):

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
