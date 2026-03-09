OPERAND_COUNT={
"add":3,"sub":3,"sll":3,"slt":3,"sltu":3,"xor":3,"srl":3,"or":3,"and":3,
"addi":3,"lw":3,"sltiu":3,"jalr":3,
"sw":3,"beq":3,"bne":3,"blt":3,"bge":3,"bltu":3,"bgeu":3,"lui":2,"auipc":2,"jal":2
}

def validate_register(reg, REGISTERS):
    if reg not in REGISTERS:
        raise ValueError("Invalid register: " + reg)


def validate_immediate(val):
    try:
        int(val)
    except:
        raise ValueError("Immediate must be an integer")

def validate_register_format(reg):
    if not reg.startswith("x"):
        raise ValueError("Invalid register format: " + reg)

def validate_register_range(reg):
    try:
        if not reg.startswith("x"):
            raise ValueError
        num = int(reg[1:])
        if num < 0 or num > 31:
            raise ValueError("Register out of range: " + reg)
    except:
        raise ValueError("Invalid register: " + reg)

def validate_immediate_range(val,bits):
    num=int(val)
    min_val= -(2**(bits-1))
    max_val=(2**(bits-1))-1

    if num < min_val or num > max_val:
        raise ValueError("Immediate out of range")

def validate_label_name(label):
    if label.isidentifier()==False:
        raise ValueError("Invalid label name: " + label)

def validate_duplicate_label(label,labels):
    if label in labels:
        raise  ValueError("Duplicate label found: " + label)

def validate_label_defined(label,labels):
    if label not in labels:
        raise ValueError("label is undefined")

def validate_memory_operand(parts):
    if len(parts) != 4:
        raise ValueError("Invalid memory operand format")
        

    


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
