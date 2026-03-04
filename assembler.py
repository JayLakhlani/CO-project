import sys

# ---------------- REGISTER ENCODING ----------------
registers = {
    "zero":"00000","ra":"00001","sp":"00010","gp":"00011","tp":"00100",
    "t0":"00101","t1":"00110","t2":"00111",
    "s0":"01000","fp":"01000","s1":"01001",
    "a0":"01010","a1":"01011","a2":"01100","a3":"01101","a4":"01110","a5":"01111",
    "a6":"10000","a7":"10001",
    "s2":"10010","s3":"10011","s4":"10100","s5":"10101","s6":"10110","s7":"10111",
    "s8":"11000","s9":"11s001","s10":"11010","s11":"11011",
    "t3":"11100","t4":"11101","t5":"11110","t6":"11111"
}

# ---------------- INSTRUCTION TYPES ----------------
# funct 7 + funct 3 + opcode
R_type = {
    "add":("0000000","000","0110011"),
    "sub":("0100000","000","0110011"),
    "sll":("0000000","001","0110011"),
    "slt":("0000000","010","0110011"),
    "sltu":("0000000","011","0110011"),
    "xor":("0000000","100","0110011"),
    "srl":("0000000","101","0110011"),
    "or":("0000000","110","0110011"),
    "and":("0000000","111","0110011")
}

# funct3 + opcode
I_type = {
    "addi":("000","0010011"),
    "sltiu":("011","0010011"),
    "lw":("010","0000011"),
    "jalr":("000","1100111")
}
# funct3 + opcode
S_type = {
    "sw":("010","0100011")
}

# only needs funct 3 as opcode is always 1100011
B_type = {
    "beq":"000",
    "bne":"001",
    "blt":"100",
    "bge":"101",
    "bltu":"110",
    "bgeu":"111"
}

# unique opcode so differently identifies 
U_type = {
    "lui":"0110111",
    "auipc":"0010111"
}

# same thing unique opcode
J_type = {
    "jal":"1101111"
}

# ---------------- HELPER ----------------
def to_binary(value, bits):
    return format(int(value) & ((1 << bits) - 1), f'0{bits}b')

# ---------------- ENCODERS ----------------

def encode_R(inst, rd, rs1, rs2):
    funct7, funct3, opcode = R_type[inst]
    return funct7 + registers[rs2] + registers[rs1] + funct3 + registers[rd] + opcode


def encode_I(inst, rd, rs1, imm):
    funct3, opcode = I_type[inst]
    imm_bin = to_binary(imm,12)
    return imm_bin + registers[rs1] + funct3 + registers[rd] + opcode


def encode_S(inst, rs2, rs1, imm):
    funct3, opcode = S_type[inst]
    imm_bin = to_binary(imm,12)

    imm1 = imm_bin[:7]
    imm2 = imm_bin[7:]

    return imm1 + registers[rs2] + registers[rs1] + funct3 + imm2 + opcode


def encode_B(inst, rs1, rs2, imm):
    funct3 = B_type[inst]
    opcode = "1100011"

    imm_bin = to_binary(imm,13)

    return (
        imm_bin[0] +
        imm_bin[2:8] +
        registers[rs2] +
        registers[rs1] +
        funct3 +
        imm_bin[8:12] +
        imm_bin[1] +
        opcode
    )


def encode_U(inst, rd, imm):
    opcode = U_type[inst]
    imm_bin = to_binary(imm,20)

    return imm_bin + registers[rd] + opcode


def encode_J(inst, rd, imm):
    opcode = J_type[inst]

    imm_bin = to_binary(imm,21)

    return (
        imm_bin[0] +
        imm_bin[10:20] +
        imm_bin[9] +
        imm_bin[1:9] +
        registers[rd] +
        opcode
    )


# ---------------- MAIN ASSEMBLER ----------------

def assemble_line(line):

    line = line.replace(",", " ")
    parts = line.split()

    inst = parts[0]

    if inst in R_type:
        rd, rs1, rs2 = parts[1], parts[2], parts[3]
        return encode_R(inst, rd, rs1, rs2)

    elif inst in I_type:

        if inst == "lw":
            rd = parts[1]

            imm, reg = parts[2].split("(")
            rs1 = reg[:-1]

            return encode_I(inst, rd, rs1, imm)

        rd, rs1, imm = parts[1], parts[2], parts[3]
        return encode_I(inst, rd, rs1, imm)

    elif inst in S_type:
        rs2 = parts[1]

        imm, reg = parts[2].split("(")
        rs1 = reg[:-1]

        return encode_S(inst, rs2, rs1, imm)

    elif inst in B_type:
        rs1, rs2, imm = parts[1], parts[2], parts[3]
        return encode_B(inst, rs1, rs2, imm)

    elif inst in U_type:
        rd, imm = parts[1], parts[2]
        return encode_U(inst, rd, imm)

    elif inst in J_type:
        rd, imm = parts[1], parts[2]
        return encode_J(inst, rd, imm)

    else:
        raise Exception(f"Unknown instruction {inst}")


# ---------------- FILE HANDLING ----------------

def main():

    input_file = sys.argv[1]
    output_file = sys.argv[2]

    with open(input_file) as f:
        lines = f.readlines()

    machine = []

    for line in lines:

        line = line.strip()

        if not line or line.startswith("#"):
            continue

        code = assemble_line(line)
        machine.append(code)

    with open(output_file, "w") as f:
        for m in machine:
            f.write(m + "\n")


if __name__ == "__main__":
    main()