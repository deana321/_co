class VMWriter:
    def __init__(self, output_path):
        self._out = open(output_path, 'w', encoding='utf-8')

    def writePush(self, segment, index):
        self._out.write(f'push {segment} {index}\n')

    def writePop(self, segment, index):
        self._out.write(f'pop {segment} {index}\n')

    def writeArithmetic(self, command):
        self._out.write(f'{command}\n')

    def writeLabel(self, label):
        self._out.write(f'label {label}\n')

    def writeGoto(self, label):
        self._out.write(f'goto {label}\n')

    def writeIf(self, label):
        self._out.write(f'if-goto {label}\n')

    def writeCall(self, name, nArgs):
        self._out.write(f'call {name} {nArgs}\n')

    def writeFunction(self, name, nLocals):
        self._out.write(f'function {name} {nLocals}\n')

    def writeReturn(self):
        self._out.write('return\n')

    def close(self):
        self._out.close()
