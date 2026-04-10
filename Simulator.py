import sys

from SimpleAssembler import instructions


# ──────────────────────────────────────────────────────────────────────────────
# Utility Helpers
# ──────────────────────────────────────────────────────────────────────────────

def to_signed(value, bits):
    """Interpret `value` as a signed integer of width `bits`."""
    sign_bit  = 2 ** (bits - 1)
    max_value = 2 ** bits

    if value >= sign_bit:
        return value - max_value   # fold into negative range

    return value


def to_unsigned(value, bits):
    """Clamp `value` to an unsigned integer of width `bits`."""
    mask = (2 ** bits) - 1
    return value & mask


def int_to_bin32(value):
    """Return a 32-character binary string with '0b' prefix."""
    return '0b' + format(to_unsigned(value, 32), '032b')


def int_to_bin(value, bits):
    """Return an n-character binary string with '0b' prefix."""
    return '0b' + format(to_unsigned(value, bits), f'0{bits}b')


# ──────────────────────────────────────────────────────────────────────────────
# Memory Model
# ──────────────────────────────────────────────────────────────────────────────

class Memory:
    """
    Byte-addressable memory backed by a dict.
    Only word (32-bit) accesses are supported (lw / sw).

    Regions:
      Program : 0x00000000 – 0x000000FF  (256 bytes / 64 words)
      Stack   : 0x00000100 – 0x0000017F  (128 bytes / 32 words)
      Data    : 0x00010000 – 0x0001007F  (128 bytes / 32 words)
    """

    def __init__(self):
        self._mem = {}   # address (word-aligned int) -> 32-bit int

    # ── Reads ──────────────────────────────────────────────────────────────────

    def load_word(self, addr):
        """Load a 32-bit word from `addr` (automatically word-aligned)."""
        aligned = addr - (addr % 4)
        return self._mem.get(aligned, 0)

    # ── Writes ─────────────────────────────────────────────────────────────────

    def store_word(self, addr, value):
        """Store a 32-bit word at `addr` (automatically word-aligned)."""
        aligned       = addr - (addr % 4)
        self._mem[aligned] = to_unsigned(value, 32)

    def load_program(self, instructions):
        """Write a list of 32-bit instruction words starting at address 0."""
        for index, instr in enumerate(instructions):
            self._mem[index * 4] = instr

    # ── Diagnostics ────────────────────────────────────────────────────────────

    def data_dump(self):
        """Return a list of formatted strings for the 32-word data region."""
        lines   = []
        address = 0x00010000

        for _ in range(32):
            value = self._mem.get(address, 0)
            lines.append(f"0x{address:08X}:0b{value:032b}")
            address += 4

        return lines


# ──────────────────────────────────────────────────────────────────────────────
# Instruction Decoder
# ──────────────────────────────────────────────────────────────────────────────

def bits(value, hi, lo):
    """Extract bits [hi:lo] (inclusive) from `value`."""
    size = hi - lo + 1
    mask = (2 ** size) - 1
    return (value >> lo) & mask


def decode(word):
    """
    Decode a 32-bit instruction word into a dict describing the instruction.
    Returns None for unrecognised opcodes.
    """
    opcode = bits(word,  6,  0)
    rd     = bits(word, 11,  7)
    funct3 = bits(word, 14, 12)
    rs1    = bits(word, 19, 15)
    rs2    = bits(word, 24, 20)
    funct7 = bits(word, 31, 25)

    # ── R-type ────────────────────────────────────────────────────────────────
    if opcode == 0b0110011:
        return {
            'type':   'R',
            'rd':     rd,
            'rs1':    rs1,
            'rs2':    rs2,
            'funct3': funct3,
            'funct7': funct7,
        }

    # ── I-type: arithmetic / logical (addi, sltiu, …) ─────────────────────────
    if opcode == 0b0010011:
        return {
            'type':   'I',
            'rd':     rd,
            'rs1':    rs1,
            'funct3': funct3,
            'imm':    to_signed(bits(word, 31, 20), 12),
        }

    # ── I-type: load (lw) ─────────────────────────────────────────────────────
    if opcode == 0b0000011:
        return {
            'type':   'I',
            'rd':     rd,
            'rs1':    rs1,
            'funct3': funct3,
            'imm':    to_signed(bits(word, 31, 20), 12),
            'load':   True,
        }

    # ── I-type: jalr ──────────────────────────────────────────────────────────
    if opcode == 0b1100111:
        return {
            'type':   'JALR',
            'rd':     rd,
            'rs1':    rs1,
            'funct3': funct3,
            'imm':    to_signed(bits(word, 31, 20), 12),
        }

    # ── S-type: store (sw) ────────────────────────────────────────────────────
    if opcode == 0b0100011:
        raw_imm = (bits(word, 31, 25) << 5) | bits(word, 11, 7)
        return {
            'type':   'S',
            'rs1':    rs1,
            'rs2':    rs2,
            'funct3': funct3,
            'imm':    to_signed(raw_imm, 12),
        }

    # ── B-type: branch ────────────────────────────────────────────────────────
    if opcode == 0b1100011:
        raw_imm = (
            (bits(word, 31, 31) << 12)
            | (bits(word,  7,  7) << 11)
            | (bits(word, 30, 25) <<  5)
            | (bits(word, 11,  8) <<  1)
        )
        return {
            'type':   'B',
            'rs1':    rs1,
            'rs2':    rs2,
            'funct3': funct3,
            'imm':    to_signed(raw_imm, 13),
        }

    # ── U-type: lui ───────────────────────────────────────────────────────────
    if opcode == 0b0110111:
        return {
            'type': 'U',
            'rd':   rd,
            'imm':  to_signed(bits(word, 31, 12) << 12, 32),
            'op':   'lui',
        }

    # ── U-type: auipc ─────────────────────────────────────────────────────────
    if opcode == 0b0010111:
        return {
            'type': 'U',
            'rd':   rd,
            'imm':  to_signed(bits(word, 31, 12) << 12, 32),
            'op':   'auipc',
        }

    # ── J-type: jal ───────────────────────────────────────────────────────────
    if opcode == 0b1101111:
        raw_imm = (
            (bits(word, 31, 31) << 20)
            | (bits(word, 19, 12) << 12)
            | (bits(word, 20, 20) << 11)
            | (bits(word, 30, 21) <<  1)
        )
        return {
            'type': 'JAL',
            'rd':   rd,
            'imm':  to_signed(raw_imm, 21),
        }

    return None   # unrecognised opcode


# ──────────────────────────────────────────────────────────────────────────────
# CPU / Simulator Core
# ──────────────────────────────────────────────────────────────────────────────
class Simulator:
    def __init__(self):
        self.reg  = [0] * 32      # x0–x31
        self.pc   = 0
        self.mem  = Memory()
        self.reg[2] = 0x0000017C # x2 (sp) initialised to 0x0000017C

    def _write_reg(self, rd, value):
        if rd == 0:
            return
        self.reg[rd] = value & 0xFFFFFFFF #checks if the rd is 0, and if it's not then it ensurse that there is  no overflow issues

    def _reg_signed(self, r):
        val = self.reg[r]
        if val >= (1 << 31):
            return val - (1 << 32)
        return val #it reads the number from the register, but if it’s supposed to be negative, show it as negative

    def _reg_unsigned(self, r):
        return self.reg[r]        # already stored unsigned

    def _format_trace_line(self):
        #One trace line: PC then x0..x31 separated by spaces, with trailing space
        parts = [int_to_bin32(self.pc)]
        parts += [int_to_bin32(self.reg[i]) for i in range(32)]
        return ' '.join(parts) + ' '

    def _is_virtual_halt(self, word):
        """beq zero, zero, 0  →  opcode=1100011, funct3=000, rs1=0, rs2=0, imm=0
        this checks for the halt word, if found then it stops everything
        """
        opcode = bits(word, 6, 0)
        funct3 = bits(word, 14, 12)
        rs1    = bits(word, 19, 15)
        rs2    = bits(word, 24, 20)
        # Reconstruct imm for beq
        imm12   = bits(word, 31, 31)
        imm10_5 = bits(word, 30, 25)
        imm4_1  = bits(word, 11, 8)
        imm11   = bits(word, 7, 7)
        raw = (imm12 << 12) | (imm11 << 11) | (imm10_5 << 5) | (imm4_1 << 1)
        imm = to_signed(raw, 13)
        return (opcode == 0b1100011 and funct3 == 0b000
                and rs1 == 0 and rs2 == 0 and imm == 0)

    def run(self, program_words, output_lines):
        #This function runs the entire program instruction by instruction
        self.mem.load_program(program_words)
        max_addr = (len(program_words) - 1) * 4 #It calculates the last valid memory address of our program, if there are 3 inst then it will do (3-1)*4 to give the number of bytes and continue

        while True: #this keeps on running until it finds the word HALT
            if self.pc < 0 or self.pc > max_addr: #checking if PC is valid, if not stop
                print(f"Error: PC out of program range: 0x{self.pc:08X}", file=sys.stderr)
                break

            word = program_words[self.pc >> 2]

            # ── Check for virtual halt BEFORE executing ──
            if self._is_virtual_halt(word):
                # Print trace for the halt instruction itself
                output_lines.append(self._format_trace_line())
                # Then dump memory
                output_lines.extend(self.mem.data_dump())
                break

            instr = decode(word) #it converts binary to instruction meaning
            if instr is None:
                # if there is an unknown instruction then treat as NOP, advance PC
                self.pc += 4
                output_lines.append(self._format_trace_line())
                continue

            next_pc = self.pc + 4   
            t = instr['type']

            #Executes different instruction types (R, I, load, store, branch, jump) and updates registers, memory, and PC accordingly
            # ── R-type ──
            if t == 'R':
                rd, rs1, rs2 = instr['rd'], instr['rs1'], instr['rs2']
                f3, f7 = instr['funct3'], instr['funct7']
                v1s = self._reg_signed(rs1)
                v2s = self._reg_signed(rs2)
                v1u = self._reg_unsigned(rs1)
                v2u = self._reg_unsigned(rs2)

                if f3 == 0b000 and f7 == 0b0000000:   # add
                    self._write_reg(rd, v1s + v2s)
                elif f3 == 0b000 and f7 == 0b0100000: # sub
                    self._write_reg(rd, v1s - v2s)
                elif f3 == 0b001:                      # sll
                    shamt = v2u & 0x1F                 #Shift Amount, it takes only last 5 bits
                    self._write_reg(rd, v1u << shamt)
                elif f3 == 0b010:                      # slt
                    self._write_reg(rd, 1 if v1s < v2s else 0)
                elif f3 == 0b011:                      # sltu
                    self._write_reg(rd, 1 if v1u < v2u else 0)
                elif f3 == 0b100:                      # xor
                    self._write_reg(rd, v1u ^ v2u)
                elif f3 == 0b101 and f7 == 0b0000000: # srl
                    shamt = v2u & 0x1F
                    self._write_reg(rd, v1u >> shamt)
                elif f3 == 0b110:                      # or
                    self._write_reg(rd, v1u | v2u)
                elif f3 == 0b111:                      # and
                    self._write_reg(rd, v1u & v2u)

            #I-type
            elif t == 'I' and not instr.get('load'):
                rd, rs1, imm = instr['rd'], instr['rs1'], instr['imm']
                f3 = instr['funct3']
                v1s = self._reg_signed(rs1)
                v1u = self._reg_unsigned(rs1)

                if f3 == 0b000:   # addi
                    self._write_reg(rd, v1s + imm)
                elif f3 == 0b011: # sltiu
                    self._write_reg(rd, 1 if v1u < to_unsigned(imm, 32) else 0)

            #I-type (load: lw)
            elif t == 'I' and instr.get('load'):
                rd, rs1, imm = instr['rd'], instr['rs1'], instr['imm']
                addr = to_unsigned(self._reg_signed(rs1) + imm, 32)
                val  = self.mem.load_word(addr)
                self._write_reg(rd, to_signed(val, 32))

            #JALR
            elif t == 'JALR':
                rd, rs1, imm = instr['rd'], instr['rs1'], instr['imm']
                ret = self.pc + 4
                target = (self._reg_signed(rs1) + imm) & ~1   # clear LSB
                self._write_reg(rd, ret)
                next_pc = to_unsigned(target, 32)

            #S-type (sw)
            elif t == 'S':
                rs1, rs2, imm = instr['rs1'], instr['rs2'], instr['imm']
                addr = to_unsigned(self._reg_signed(rs1) + imm, 32)
                self.mem.store_word(addr, self.reg[rs2])

            #B-type
            elif t == 'B':
                rs1, rs2, imm = instr['rs1'], instr['rs2'], instr['imm']
                f3 = instr['funct3']
                v1s = self._reg_signed(rs1)
                v2s = self._reg_signed(rs2)
                v1u = self._reg_unsigned(rs1)
                v2u = self._reg_unsigned(rs2)
                taken = False

                if   f3 == 0b000: taken = (v1s == v2s)   # beq
                elif f3 == 0b001: taken = (v1s != v2s)   # bne
                elif f3 == 0b100: taken = (v1s <  v2s)   # blt
                elif f3 == 0b101: taken = (v1s >= v2s)   # bge
                elif f3 == 0b110: taken = (v1u <  v2u)   # bltu
                elif f3 == 0b111: taken = (v1u >= v2u)   # bgeu

                if taken:
                    next_pc = to_unsigned(self.pc + imm, 32)

            # U-type
            elif t == 'U':
                rd, imm = instr['rd'], instr['imm']
                if instr['op'] == 'lui':
                    self._write_reg(rd, imm)
                else:  # auipc
                    self._write_reg(rd, self.pc + imm)

            # JAL
            elif t == 'JAL':
                rd, imm = instr['rd'], instr['imm']
                ret = self.pc + 4
                self._write_reg(rd, ret)
                next_pc = to_unsigned(self.pc + imm, 32)
                next_pc = next_pc & ~1   # clear LSB; it should already be 0

            # Advance PC and record trace
            self.pc = next_pc
            output_lines.append(self._format_trace_line())
# ──────────────────────────────────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 3:
        print(
            "Usage: python3 Simulator.py <input_binary_file> <output_trace_file>",
            file=sys.stderr,
        )
        sys.exit(1)

    input_path  = sys.argv[1]
    output_path = sys.argv[2]
    program_words = []

    try:
        with open(input_path, 'r') as f:
            for line_number, line in enumerate(f, start=1):
                line = line.strip()

                if not line:
                    continue

                if len(line) != 32 or any(c not in '01' for c in line):
                    print(
                        f"Error: Line {line_number}: invalid binary word '{line}'",
                        file=sys.stderr,
                    )
                    sys.exit(1)

                program_words.append(int(line, 2))

    except FileNotFoundError:
        print(f"Error: input file '{input_path}' not found.", file=sys.stderr)
        sys.exit(1)

    if not program_words:
        print("Error: empty input file.", file=sys.stderr)
        sys.exit(1)

    sim          = Simulator()
    output_lines = []
    sim.run(program_words, output_lines)

    with open(output_path, 'w') as f:
        for line in output_lines:
            f.write(line + '\n')


if __name__ == '__main__':
    main()
