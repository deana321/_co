#!/usr/bin/env python3
# nand2tetris Hack Assembler (Project 6)
# 讀取 .asm，輸出 .hack（每行 16 個 '0'/'1'）。
# 用法：python Assembler.py 輸入.asm [輸出.hack]

import sys
import os


# ============================================================
# 編碼表（來自 nand2tetris 第 6 章規格）
# ============================================================

COMP = {
    "0":   "0101010",
    "1":   "0111111",
    "-1":  "0111010",
    "D":   "0001100",
    "A":   "0110000",
    "!D":  "0001101",
    "!A":  "0110001",
    "-D":  "0001111",
    "-A":  "0110011",
    "D+1": "0011111",
    "A+1": "0110111",
    "D-1": "0001110",
    "A-1": "0110010",
    "D+A": "0000010",
    "D-A": "0010011",
    "A-D": "0000111",
    "D&A": "0000000",
    "D|A": "0010101",
    "M":   "1110000",
    "!M":  "1110001",
    "-M":  "1110011",
    "M+1": "1110111",
    "M-1": "1110010",
    "D+M": "0000010",
    "D-M": "0010011",
    "M-D": "0000111",
    "D&M": "0000000",
    "D|M": "0010101",
}

DEST = {
    "null": "000",
    "M":    "001",
    "D":    "010",
    "MD":   "011",
    "A":    "100",
    "AM":   "101",
    "AD":   "110",
    "AMD":  "111",
}

JUMP = {
    "null": "000",
    "JGT":  "001",
    "JEQ":  "010",
    "JGE":  "011",
    "JLT":  "100",
    "JNE":  "101",
    "JLE":  "110",
    "JMP":  "111",
}

# 預載入符號表
PREDEFINED_SYMBOLS = {
    "SP":     0,
    "LCL":    1,
    "ARG":    2,
    "THIS":   3,
    "THAT":   4,
    "R0":     0,
    "R1":     1,
    "R2":     2,
    "R3":     3,
    "R4":     4,
    "R5":     5,
    "R6":     6,
    "R7":     7,
    "R8":     8,
    "R9":     9,
    "R10":    10,
    "R11":    11,
    "R12":    12,
    "R13":    13,
    "R14":    14,
    "R15":    15,
    "SCREEN": 16384,
    "KBD":    24576,
}


def strip_comment_and_whitespace(line):
    """去除 // 註解與前後空白，回傳純指令字串；若為空則回傳 None。"""
    comment_idx = line.find("//")
    if comment_idx != -1:
        line = line[:comment_idx]
    line = line.strip()
    if line == "":
        return None
    return line


def parse_line(line):
    """
    解析單一純指令行，回傳 (type, payload)。
    type: "A" | "C" | "L"
    A-instruction: payload = symbol 或數值字串 (不含 @)
    C-instruction: payload = (dest, comp, jump)
    L-instruction (label): payload = label 名稱 (不含括號)
    """
    line = line.strip()
    if line.startswith("(") and line.endswith(")"):
        return ("L", line[1:-1].strip())
    if line.startswith("@"):
        return ("A", line[1:].strip())
    # C-instruction: dest=comp;jump 或 comp 或 dest=comp 或 comp;jump
    dest = "null"
    comp = ""
    jump = "null"
    body = line
    if ";" in body:
        comp_part, jump = body.split(";", 1)
        jump = jump.strip()
        body = comp_part
    if "=" in body:
        dest, comp = body.split("=", 1)
        dest = dest.strip()
        comp = comp.strip()
    else:
        comp = body.strip()
    return ("C", (dest, comp, jump))


class Assembler:
    def __init__(self):
        self.symbol_table = dict(PREDEFINED_SYMBOLS)
        self.next_variable_address = 16  # 變數從 RAM[16] 開始分配
        self.instructions = []  # (type, payload, original_line)

    def first_pass(self, lines):
        """
        掃描所有行，將 (LABEL) 登錄到符號表，對應 ROM 位址。
        不產生輸出。只有真正的指令（A/C）才佔用 ROM 位址。
        """
        rom_address = 0
        for raw in lines:
            line = strip_comment_and_whitespace(raw)
            if line is None:
                continue
            instr_type, payload = parse_line(line)
            if instr_type == "L":
                # 登錄 label：對應下一條實際指令的 ROM 位址
                self.symbol_table[payload] = rom_address
            else:
                self.instructions.append((instr_type, payload))
                rom_address += 1

    def resolve_symbol(self, symbol):
        """
        將 A-instruction 的符號轉為數值地址。
        若是數字則直接回傳；若是已知符號則回傳對應地址；
        否則視為新變數，從 RAM[16] 依序分配。
        """
        if symbol.isdigit() or (symbol.startswith("-") and symbol[1:].isdigit()):
            return int(symbol)
        if symbol in self.symbol_table:
            return self.symbol_table[symbol]
        address = self.next_variable_address
        self.symbol_table[symbol] = address
        self.next_variable_address += 1
        return address

    def assemble_a_instruction(self, symbol):
        address = self.resolve_symbol(symbol)
        if address < 0 or address > 32767:
            raise ValueError(f"地址超出 15 位元範圍: {address}")
        return "0" + format(address, "015b")

    def assemble_c_instruction(self, dest, comp, jump):
        if comp not in COMP:
            raise ValueError(f"未知的 comp: {comp}")
        if dest not in DEST:
            raise ValueError(f"未知的 dest: {dest}")
        if jump not in JUMP:
            raise ValueError(f"未知的 jump: {jump}")
        return "111" + COMP[comp] + DEST[dest] + JUMP[jump]

    def second_pass(self):
        output_lines = []
        for instr_type, payload in self.instructions:
            if instr_type == "A":
                output_lines.append(self.assemble_a_instruction(payload))
            else:  # "C"
                dest, comp, jump = payload
                output_lines.append(self.assemble_c_instruction(dest, comp, jump))
        return output_lines

    def assemble_file(self, input_path, output_path):
        with open(input_path, "r", encoding="utf-8") as f:
            raw_lines = f.readlines()
        self.first_pass(raw_lines)
        binary_lines = self.second_pass()
        with open(output_path, "w", encoding="utf-8") as f:
            for binary in binary_lines:
                f.write(binary + "\n")
        return len(binary_lines)


def main(argv):
    if len(argv) < 2:
        print("用法：python Assembler.py 輸入.asm [輸出.hack]")
        return 1
    input_path = argv[1]
    if len(argv) >= 3:
        output_path = argv[2]
    else:
        base, _ = os.path.splitext(input_path)
        output_path = base + ".hack"
    if not os.path.isfile(input_path):
        print(f"找不到檔案：{input_path}")
        return 1
    assembler = Assembler()
    count = assembler.assemble_file(input_path, output_path)
    print(f"組譯完成：{input_path} -> {output_path}（{count} 行指令）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
