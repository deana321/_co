import os
import sys
from CompilationEngine import CompilationEngine


def compile_file(path):
    output = os.path.splitext(path)[0] + '.vm'
    engine = CompilationEngine(path, output)
    engine.compileClass()
    print(f'Compiled: {path} -> {output}')


def main():
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python Main.py <input.jack or directory>')
    target = sys.argv[1]
    if os.path.isdir(target):
        for name in sorted(os.listdir(target)):
            if name.endswith('.jack'):
                compile_file(os.path.join(target, name))
    elif os.path.isfile(target) and target.endswith('.jack'):
        compile_file(target)
    else:
        raise SystemExit(f'Invalid target: {target}')


if __name__ == '__main__':
    main()
