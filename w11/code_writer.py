"""Generate Hack assembly for nand2tetris VM commands."""

import os


class CodeWriter:
    _BASE = {"local": "LCL", "argument": "ARG", "this": "THIS", "that": "THAT"}

    def __init__(self, output_path):
        self._out = open(output_path, "w", encoding="utf-8", newline="\n")
        self._file = "Unknown"
        self._function = ""
        self._comparison_count = 0
        self._return_count = 0

    def close(self):
        if not self._out.closed:
            self._out.close()

    def set_file_name(self, file_name):
        self._file = os.path.splitext(os.path.basename(file_name))[0]
        self._function = ""

    def write_init(self):
        self._emit("@256", "D=A", "@SP", "M=D")
        self.write_call("Sys.init", 0)

    def write_arithmetic(self, command):
        if command in ("add", "sub", "and", "or"):
            operation = {"add": "M=D+M", "sub": "M=M-D", "and": "M=D&M", "or": "M=D|M"}[command]
            self._emit("@SP", "AM=M-1", "D=M", "A=A-1", operation)
        elif command in ("neg", "not"):
            self._emit("@SP", "A=M-1", "M=" + ("-M" if command == "neg" else "!M"))
        elif command in ("eq", "gt", "lt"):
            self._comparison_count += 1
            true_label = "COMP_TRUE_%d" % self._comparison_count
            end_label = "COMP_END_%d" % self._comparison_count
            jump = {"eq": "D;JEQ", "gt": "D;JGT", "lt": "D;JLT"}[command]
            self._emit("@SP", "AM=M-1", "D=M", "A=A-1", "D=M-D", "@" + true_label,
                       jump, "@SP", "A=M-1", "M=0", "@" + end_label, "0;JMP",
                       "(" + true_label + ")", "@SP", "A=M-1", "M=-1", "(" + end_label + ")")
        else:
            raise ValueError("Unknown arithmetic command: %r" % command)

    def write_push_pop(self, command, segment, index):
        if command == "push":
            self._push(segment, index)
        elif command == "pop":
            self._pop(segment, index)
        else:
            raise ValueError("Unknown stack command: %r" % command)

    def _push(self, segment, index):
        if segment == "constant":
            self._emit("@%d" % index, "D=A")
        elif segment in self._BASE:
            self._emit("@%d" % index, "D=A", "@" + self._BASE[segment], "A=D+M", "D=M")
        elif segment == "temp":
            self._check_temp(index)
            self._emit("@%d" % (5 + index), "D=M")
        elif segment == "pointer":
            self._emit("@" + self._pointer(index), "D=M")
        elif segment == "static":
            self._emit("@" + self._static(index), "D=M")
        else:
            raise ValueError("Unknown segment: %r" % segment)
        self._emit("@SP", "A=M", "M=D", "@SP", "M=M+1")

    def _pop(self, segment, index):
        if segment == "constant":
            raise ValueError("pop constant is illegal")
        if segment in self._BASE:
            self._emit("@%d" % index, "D=A", "@" + self._BASE[segment], "D=D+M", "@R13", "M=D",
                       "@SP", "AM=M-1", "D=M", "@R13", "A=M", "M=D")
        elif segment == "temp":
            self._check_temp(index)
            self._emit("@SP", "AM=M-1", "D=M", "@%d" % (5 + index), "M=D")
        elif segment == "pointer":
            self._emit("@SP", "AM=M-1", "D=M", "@" + self._pointer(index), "M=D")
        elif segment == "static":
            self._emit("@SP", "AM=M-1", "D=M", "@" + self._static(index), "M=D")
        else:
            raise ValueError("Unknown segment: %r" % segment)

    def write_label(self, label):
        self._emit("(" + self._scoped(label) + ")")

    def write_goto(self, label):
        self._emit("@" + self._scoped(label), "0;JMP")

    def write_if(self, label):
        self._emit("@SP", "AM=M-1", "D=M", "@" + self._scoped(label), "D;JNE")

    def write_function(self, name, local_count):
        self._function = name
        self._emit("(" + name + ")")
        for _ in range(local_count):
            self._emit("@SP", "A=M", "M=0", "@SP", "M=M+1")

    def write_call(self, name, argument_count):
        return_label = "RET_%d" % self._return_count
        self._return_count += 1
        self._emit("@" + return_label, "D=A")
        self._push_d()
        for register in ("LCL", "ARG", "THIS", "THAT"):
            self._emit("@" + register, "D=M")
            self._push_d()
        self._emit("@SP", "D=M", "@5", "D=D-A", "@%d" % argument_count, "D=D-A", "@ARG", "M=D",
                   "@SP", "D=M", "@LCL", "M=D", "@" + name, "0;JMP", "(" + return_label + ")")

    def write_return(self):
        self._emit("@LCL", "D=M", "@R13", "M=D", "@5", "A=D-A", "D=M", "@R14", "M=D",
                   "@SP", "AM=M-1", "D=M", "@ARG", "A=M", "M=D", "@ARG", "D=M", "@SP", "M=D+1")
        for offset, register in ((1, "THAT"), (2, "THIS"), (3, "ARG"), (4, "LCL")):
            self._emit("@R13", "D=M", "@%d" % offset, "A=D-A", "D=M", "@" + register, "M=D")
        self._emit("@R14", "A=M", "0;JMP")

    def _push_d(self):
        self._emit("@SP", "A=M", "M=D", "@SP", "M=M+1")

    def _scoped(self, label):
        return "%s$%s" % (self._function, label) if self._function else label

    def _static(self, index):
        return "%s.%d" % (self._file, index)

    @staticmethod
    def _check_temp(index):
        if not 0 <= index <= 7:
            raise ValueError("temp index must be 0..7")

    @staticmethod
    def _pointer(index):
        if index == 0:
            return "THIS"
        if index == 1:
            return "THAT"
        raise ValueError("pointer index must be 0 or 1")

    def _emit(self, *lines):
        for line in lines:
            self._out.write(line + "\n")
