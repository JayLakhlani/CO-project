def decimal_to_binary(value, bits):

    if value < 0:
        power = 2 ** bits
        value = power + value

    binary = ""

    while value > 0:
        remainder = value % 2
        binary = str(remainder) + binary
        value = value // 2

    while len(binary) < bits:
        binary = "0" + binary

    return binary


def check_imm(val, bits):

    low = -(2 ** (bits - 1))
    high = (2 ** (bits - 1)) - 1

    if val < low or val > high:
        raise ValueError("Immediate out of range")

    return val