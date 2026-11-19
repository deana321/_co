"""CodeWriter: translate VM commands into Hack assembly (Ch.7 + Ch.8)."""

import os


class CodeWriter:
    _BASE = {
        "local": "LCL",
        "argument": "ARG",
        "this": "THIS",
        "that": "THAT",
    }

    def __init__(self, out_path):
        self._out = open(out_path, "w", encoding="utf-8", newline="\n")
        self._file = "Unknown"
        self._func = ""
        self._cmp = 0
        self._ret_counters = {}

    def close(self):
        if not self._out.closed:
            self._out.close()

    # ---------- file / bootstrap ----------
    def set_file_name(self, file_name):
        base = os.path.basename(file_name)
        self._file = os.path.splitext(base)[0]
        self._func = ""

    def write_init(self):
        self._emit("// bootstrap: SP=256; call Sys.init")
        self._emit("@256", "D=A", "@SP", "M=D")
        self.write_call("Sys.init", 0)

    # ---------- arithmetic ----------
    def write_arithmetic(self, cmd):
        self._emit("// " + cmd)
        if cmd in ("add", "sub", "and", "or"):
            self._emit("@SP", "AM=M-1", "D=M", "A=A-1")
            self._emit({"add": "M=D+M", "sub": "M=M-D",
                        "and": "M=D&M", "or": "M=D|M"}[cmd])
        elif cmd in ("neg", "not"):
            self._emit("@SP", "A=M-1")
            self._emit("M=-M" if cmd == "neg" else "M=!M")
        elif cmd in ("eq", "gt", "lt"):
            self._cmp += 1
            t = "COMP_TRUE_%d" % self._cmp
            e = "COMP_END_%d" % self._cmp
            self._emit("@SP", "AM=M-1", "D=M", "A=A-1",
                       "D=M-D", "@" + t,
                       {"eq": "D;JEQ", "gt": "D;JGT",
                        "lt": "D;JLT"}[cmd],
                       "@SP", "A=M-1", "M=0",
                       "@" + e, "0;JMP",
                       "(%s)" % t, "@SP", "A=M-1", "M=-1",
                       "(%s)" % e)
        else:
            raise ValueError("Bad arithmetic: %r" % cmd)

    # ---------- push / pop ----------
    def write_push_pop(self, cmd, segment, index):
        self._emit("// %s %s %d" % (cmd, segment, index))
        if cmd == "push":
            self._do_push(segment, index)
        elif cmd == "pop":
            self._do_pop(segment, index)
        else:
            raise ValueError("Bad stack cmd: %r" % cmd)

    def _do_push(self, seg, i):
        if seg == "constant":
            self._emit("@%d" % i, "D=A", "@SP", "A=M",
                       "M=D", "@SP", "M=M+1")
        elif seg in self._BASE:
            b = self._BASE[seg]
            self._emit("@%d" % i, "D=A", "@" + b, "A=D+M",
                       "D=M", "@SP", "A=M", "M=D",
                       "@SP", "M=M+1")
        elif seg == "temp":
            self._check_temp(i)
            self._emit("@%d" % (5 + i), "D=M", "@SP", "A=M",
                       "M=D", "@SP", "M=M+1")
        elif seg == "pointer":
            self._emit("@" + self._pointer(i), "D=M", "@SP",
                       "A=M", "M=D", "@SP", "M=M+1")
        elif seg == "static":
            self._emit("@" + self._static(i), "D=M", "@SP",
                       "A=M", "M=D", "@SP", "M=M+1")
        else:
            raise ValueError("Bad segment: %r" % seg)

    def _do_pop(self, seg, i):
        if seg == "constant":
            raise ValueError("pop constant is illegal.")
        if seg in self._BASE:
            b = self._BASE[seg]
            self._emit("@%d" % i, "D=A", "@" + b, "D=D+M",
                       "@R13", "M=D", "@SP", "AM=M-1",
                       "D=M", "@R13", "A=M", "M=D")
        elif seg == "temp":
            self._check_temp(i)
            self._emit("@SP", "AM=M-1", "D=M",
                       "@%d" % (5 + i), "M=D")
        elif seg == "pointer":
            self._emit("@SP", "AM=M-1", "D=M",
                       "@" + self._pointer(i), "M=D")
        elif seg == "static":
            self._emit("@SP", "AM=M-1", "D=M",
                       "@" + self._static(i), "M=D")
        else:
            raise ValueError("Bad segment: %r" % seg)

    # ---------- branching ----------
    def write_label(self, label):
        self._emit("// label " + label)
        self._emit("(%s)" % self._scoped(label))

    def write_goto(self, label):
        self._emit("// goto " + label)
        self._emit("@" + self._scoped(label), "0;JMP")

    def write_if(self, label):
        self._emit("// if-goto " + label)
        self._emit("@SP", "AM=M-1", "D=M",
                   "@" + self._scoped(label), "D;JNE")

    # ---------- function ----------
    def write_function(self, name, n_vars):
        self._emit("// function %s %d" % (name, n_vars))
        self._func = name
        self._ret_counters.setdefault(name, 0)
        self._emit("(%s)" % name)
        for _ in range(n_vars):
            self._emit("@SP", "A=M", "M=0", "@SP", "M=M+1")

    def write_call(self, name, n_args):
        self._emit("// call %s %d" % (name, n_args))
        ret = self._new_ret_label()
        self._emit("@" + ret, "D=A", "@SP", "A=M",
                   "M=D", "@SP", "M=M+1")
        for r in ("LCL", "ARG", "THIS", "THAT"):
            self._emit("@" + r, "D=M", "@SP", "A=M",
                       "M=D", "@SP", "M=M+1")
        self._emit("@SP", "D=M", "@5", "D=D-A",
                   "@%d" % n_args, "D=D-A", "@ARG", "M=D",
                   "@SP", "D=M", "@LCL", "M=D",
                   "@" + name, "0;JMP", "(%s)" % ret)

    def write_return(self):
        self._emit("// return")
        self._emit("@LCL", "D=M", "@R13", "M=D",       # FRAME
                   "@5", "A=D-A", "D=M", "@R14", "M=D",  # RET
                   "@SP", "AM=M-1", "D=M", "@ARG",
                   "A=M", "M=D",                        # *ARG=pop
                   "@ARG", "D=M", "@SP", "M=D+1")       # SP=ARG+1
        for off, reg in ((1, "THAT"), (2, "THIS"),
                         (3, "ARG"), (4, "LCL")):
            self._emit("@R13", "D=M", "@%d" % off, "A=D-A",
                       "D=M", "@" + reg, "M=D")
        self._emit("@R14", "A=M", "0;JMP")

    # ---------- helpers ----------
    def _scoped(self, label):
        return ("%s$%s" % (self._func, label)) if self._func else label

    def _new_ret_label(self):
        base = self._func or "GLOBAL"
        n = self._ret_counters.get(base, 0)
        self._ret_counters[base] = n + 1
        return "%s$ret.%d" % (base, n)

    def _static(self, i):
        return "%s.%d" % (self._file, i)

    @staticmethod
    def _check_temp(i):
        if not 0 <= i <= 7:
            raise ValueError("temp index 0~7 only.")

    @staticmethod
    def _pointer(i):
        if i == 0:
            return "THIS"
        if i == 1:
            return "THAT"
        raise ValueError("pointer index 0/1 only.")

    def _emit(self, *lines):
        for ln in lines:
            self._out.write(ln + "\n")
