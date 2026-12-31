class VMWriter:
    def __init__(self, output_path):
        self._out = open(output_path, 'w', encoding='utf-8')
    def writePush(self, segment, index): self._out.write(f'push {segment} {index}\n')
    def writePop(self, segment, index): self._out.write(f'pop {segment} {index}\n')
    def writeArithmetic(self, command): self._out.write(f'{command}\n')
    def writeLabel(self, label): self._out.write(f'label {label}\n')
    def writeGoto(self, label): self._out.write(f'goto {label}\n')
    def writeIf(self, label): self._out.write(f'if-goto {label}\n')
    def writeCall(self, name, n_args): self._out.write(f'call {name} {n_args}\n')
    def writeFunction(self, name, n_locals): self._out.write(f'function {name} {n_locals}\n')
    def writeReturn(self): self._out.write('return\n')
    def close(self): self._out.close()
