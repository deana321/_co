#!/usr/bin/env python3
"""Translate nand2tetris VM code (Chapters 7 and 8) to Hack assembly."""

import os
import sys

from parser import Parser
from code_writer import CodeWriter


def translate_one(vm_path, writer):
    parser = Parser(vm_path)
    writer.set_file_name(vm_path)
    while parser.has_more_lines():
        parser.advance()
        command_type = parser.command_type()
        if command_type == Parser.C_ARITHMETIC:
            writer.write_arithmetic(parser.arg1())
        elif command_type == Parser.C_PUSH:
            writer.write_push_pop("push", parser.arg1(), parser.arg2())
        elif command_type == Parser.C_POP:
            writer.write_push_pop("pop", parser.arg1(), parser.arg2())
        elif command_type == Parser.C_LABEL:
            writer.write_label(parser.arg1())
        elif command_type == Parser.C_GOTO:
            writer.write_goto(parser.arg1())
        elif command_type == Parser.C_IF:
            writer.write_if(parser.arg1())
        elif command_type == Parser.C_FUNCTION:
            writer.write_function(parser.arg1(), parser.arg2())
        elif command_type == Parser.C_CALL:
            writer.write_call(parser.arg1(), parser.arg2())
        elif command_type == Parser.C_RETURN:
            writer.write_return()


def main(argv=None):
    argv = argv if argv is not None else sys.argv
    if len(argv) != 2:
        print("Usage: python VMTranslator.py <source.vm|directory>")
        return 1

    source = os.path.normpath(argv[1])
    if os.path.isfile(source):
        if not source.lower().endswith(".vm"):
            print("Error: source must be a .vm file")
            return 1
        vm_files = [source]
        output = os.path.splitext(source)[0] + ".asm"
        bootstrap = False
    elif os.path.isdir(source):
        vm_files = sorted(
            os.path.join(source, entry)
            for entry in os.listdir(source)
            if entry.lower().endswith(".vm")
            and os.path.isfile(os.path.join(source, entry))
        )
        if not vm_files:
            print("Error: directory contains no .vm files")
            return 1
        output = os.path.join(source, os.path.basename(source) + ".asm")
        bootstrap = any(os.path.basename(path).lower() == "sys.vm"
                        for path in vm_files)
    else:
        print("Error: source not found: %s" % source)
        return 1

    writer = CodeWriter(output)
    try:
        if bootstrap:
            writer.write_init()
        for vm_file in vm_files:
            translate_one(vm_file, writer)
    finally:
        writer.close()
    print("Translated to %s" % output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
