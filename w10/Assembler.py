#!/usr/bin/env python3
"""Assembler for the nand2tetris Hack assembly language."""

import os
import sys


COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010",
    "D": "0001100", "A": "0110000", "!D": "0001101", "!A": "0110001",
    "-D": "0001111", "-A": "0110011", "D+1": "0011111", "A+1": "0110111",
    "D-1": "0001110", "A-1": "0110010", "D+A": "0000010", "D-A": "0010011",
    "A-D": "0000111", "D&A": "0000000", "D|A": "0010101",
    "M": "1110000", "!M": "1110001", "-M": "1110011", "M+1": "1110111",
    "M-1": "1110010", "D+M": "1000010", "D-M": "1010011", "M-D": "1000111",
    "D&M": "1000000", "D|M": "1010101",
}
DEST = {
    "": "000", "M": "001", "D": "010", "MD": "011",
    "A": "100", "AM": "101", "AD": "110", "AMD": "111",
}
JUMP = {
    "": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}
SYMBOLS = {"SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
           "SCREEN": 16384, "KBD": 24576}
SYMBOLS.update({f"R{i}": i for i in range(16)})


def clean(line):
    return line.split("//", 1)[0].strip()


def valid_symbol(symbol):
    return bool(symbol) and (symbol[0].isalpha() or symbol[0] in "_.$:") \
        and all(ch.isalnum() or ch in "_.$:" for ch in symbol)


class Assembler:
    def __init__(self):
        self.symbols = dict(SYMBOLS)
        self.instructions = []
        self.next_variable = 16

    def first_pass(self, lines):
        rom = 0
        for line_number, raw in enumerate(lines, 1):
            line = clean(raw)
            if not line:
                continue
            if line.startswith("("):
                if not line.endswith(")"):
                    raise ValueError(f"line {line_number}: invalid label")
                label = line[1:-1].strip()
                if not valid_symbol(label):
                    raise ValueError(f"line {line_number}: invalid label: {label}")
                if label in self.symbols or label in (x[1] for x in self.instructions if x[0] == "L"):
                    raise ValueError(f"line {line_number}: duplicate label: {label}")
                self.symbols[label] = rom
                continue
            if line.startswith("@"):
                value = line[1:].strip()
                if not value:
                    raise ValueError(f"line {line_number}: empty A-instruction")
                self.instructions.append(("A", value, line_number))
            else:
                self.instructions.append(("C", line, line_number))
            rom += 1

    def address(self, token, line_number):
        if token.isdecimal():
            value = int(token)
        else:
            if not valid_symbol(token):
                raise ValueError(f"line {line_number}: invalid symbol: {token}")
            if token not in self.symbols:
                self.symbols[token] = self.next_variable
                self.next_variable += 1
            value = self.symbols[token]
        if not 0 <= value <= 32767:
            raise ValueError(f"line {line_number}: address out of range: {value}")
        return value

    def c_instruction(self, text, line_number):
        if text.count("=") > 1 or text.count(";") > 1:
            raise ValueError(f"line {line_number}: invalid C-instruction: {text}")
        left, sep, jump = text.partition(";")
        dest, eq, comp = left.partition("=")
        if not eq:
            comp = dest
            dest = ""
        dest, comp, jump = dest.strip(), comp.strip(), jump.strip()
        if comp not in COMP or dest not in DEST or jump not in JUMP:
            raise ValueError(f"line {line_number}: invalid C-instruction: {text}")
        return "111" + COMP[comp] + DEST[dest] + JUMP[jump]

    def assemble(self, lines):
        self.first_pass(lines)
        output = []
        for kind, text, line_number in self.instructions:
            if kind == "A":
                output.append(f"{self.address(text, line_number):016b}")
            else:
                output.append(self.c_instruction(text, line_number))
        return output


def main(argv):
    if len(argv) not in (2, 3):
        print("Usage: python Assembler.py input.asm [output.hack]", file=sys.stderr)
        return 2
    input_path = argv[1]
    output_path = argv[2] if len(argv) == 3 else os.path.splitext(input_path)[0] + ".hack"
    try:
        # utf-8-sig also accepts ordinary UTF-8 while ignoring an optional BOM.
        with open(input_path, encoding="utf-8-sig") as source:
            output = Assembler().assemble(source.readlines())
        with open(output_path, "w", encoding="utf-8", newline="\n") as target:
            target.write("\n".join(output) + ("\n" if output else ""))
    except (OSError, ValueError) as error:
        print(f"Assembler: {error}", file=sys.stderr)
        return 1
    print(f"Assembled {len(output)} instructions: {input_path} -> {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
