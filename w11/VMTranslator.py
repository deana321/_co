#!/usr/bin/env python3
"""nand2tetris VM Translator (Ch.7 + Ch.8).

Usage:
    python VMTranslator.py <source.vm | directory>
"""

import os
import sys

from parser import Parser
from code_writer import CodeWriter


def translate_one(vm_path, writer):
    parser = Parser(vm_path)
    writer.set_file_name(vm_path)
    while parser.has_more_lines():
        parser.advance()
        t = parser.command_type()
        if t == Parser.C_ARITHMETIC:
            writer.write_arithmetic(parser.arg1())
        elif t == Parser.C_PUSH:
            writer.write_push_pop("push", parser.arg1(), parser.arg2())
        elif t == Parser.C_POP:
            writer.write_push_pop("pop", parser.arg1(), parser.arg2())
        elif t == Parser.C_LABEL:
            writer.write_label(parser.arg1())
        elif t == Parser.C_GOTO:
            writer.write_goto(parser.arg1())
        elif t == Parser.C_IF:
            writer.write_if(parser.arg1())
        elif t == Parser.C_FUNCTION:
            writer.write_function(parser.arg1(), parser.arg2())
        elif t == Parser.C_CALL:
            writer.write_call(parser.arg1(), parser.arg2())
        elif t == Parser.C_RETURN:
            writer.write_return()


def main(argv=None):
    argv = argv if argv is not None else sys.argv
    if len(argv) != 2:
        print("Usage: python VMTranslator.py <source.vm|directory>")
        return 1
    src = os.path.normpath(argv[1])

    if os.path.isfile(src):
        if not src.lower().endswith(".vm"):
            print("Error: source must be .vm")
            return 1
        vm_files = [src]
        out_path = os.path.splitext(src)[0] + ".asm"
        bootstrap = False
    elif os.path.isdir(src):
        vm_files = sorted(
            os.path.join(src, e) for e in os.listdir(src)
            if e.lower().endswith(".vm")
            and os.path.isfile(os.path.join(src, e)))
        if not vm_files:
            print("Error: no .vm files in directory.")
            return 1
        out_path = os.path.join(
            src, os.path.basename(src) + ".asm")
        bootstrap = any(
            os.path.basename(p).lower() == "sys.vm" for p in vm_files)
    else:
        print("Error: source not found: %s" % src)
        return 1

    writer = CodeWriter(out_path)
    try:
        if bootstrap:
            writer.write_init()
        for vm in vm_files:
            translate_one(vm, writer)
    finally:
        writer.close()
    print("Translated to %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
