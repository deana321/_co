import os
import sys
from CompilationEngine import CompilationEngine


def compile_file(input_path):
    base = os.path.splitext(input_path)[0]
    output_path = base + '.vm'
    engine = CompilationEngine(input_path, output_path)
    engine.compileClass()
    print(f'Compiled: {input_path} -> {output_path}')


def main():
    if len(sys.argv) < 2:
        print('Usage: python Main.py <input.jack or directory>')
        sys.exit(1)

    target = sys.argv[1]
    if os.path.isdir(target):
        for fname in sorted(os.listdir(target)):
            if fname.endswith('.jack'):
                compile_file(os.path.join(target, fname))
    elif os.path.isfile(target) and target.endswith('.jack'):
        compile_file(target)
    else:
        print(f'Invalid target: {target}')
        sys.exit(1)


if __name__ == '__main__':
    main()
