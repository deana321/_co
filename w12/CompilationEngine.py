from JackTokenizer import KEYWORD, SYMBOL, IDENTIFIER, INT_CONST, STRING_CONST, JackTokenizer
from SymbolTable import SymbolTable
from VMWriter import VMWriter

OPS = {'+', '-', '*', '/', '&', '|', '<', '>', '='}
UNARY_OPS = {'-', '~'}
VM_OPS = {'+': 'add', '-': 'sub', '&': 'and', '|': 'or', '<': 'lt', '>': 'gt', '=': 'eq'}


class CompilationEngine:
    def __init__(self, input_path, output_path):
        self._tokenizer = JackTokenizer(input_path)
        self._symbol_table = SymbolTable()
        self._vm_writer = VMWriter(output_path)
        self._class_name = None
        self._subroutine_kind = None
        self._label_counter = 0

    def compileClass(self):
        self._tokenizer.advance()
        self._expect_keyword('class')
        self._tokenizer.advance()
        self._class_name = self._tokenizer.identifier()
        self._tokenizer.advance()
        self._expect_symbol('{')
        self._tokenizer.advance()
        while self._is_keyword('static', 'field'):
            self.compileClassVarDec()
        while self._is_keyword('constructor', 'function', 'method'):
            self.compileSubroutine()
        self._expect_symbol('}')
        self._vm_writer.close()

    def compileClassVarDec(self):
        kind = self._tokenizer.keyword()
        self._tokenizer.advance()
        type_ = self._read_type()
        while True:
            self._symbol_table.define(self._tokenizer.identifier(), type_, kind)
            self._tokenizer.advance()
            if not self._is_symbol(','):
                break
            self._tokenizer.advance()
        self._expect_symbol(';')
        self._tokenizer.advance()

    def compileSubroutine(self):
        self._subroutine_kind = self._tokenizer.keyword()
        self._symbol_table.startSubroutine()
        self._tokenizer.advance()
        self._read_type_or_void()
        name = f'{self._class_name}.{self._tokenizer.identifier()}'
        self._tokenizer.advance()
        self._expect_symbol('(')
        self._tokenizer.advance()
        if self._subroutine_kind == 'method':
            self._symbol_table.define('this', self._class_name, 'argument')
        self.compileParameterList()
        self._expect_symbol(')')
        self._tokenizer.advance()
        self._expect_symbol('{')
        self._tokenizer.advance()
        n_locals = 0
        while self._is_keyword('var'):
            n_locals += self.compileVarDec()
        self._vm_writer.writeFunction(name, n_locals)
        if self._subroutine_kind == 'method':
            self._vm_writer.writePush('argument', 0)
            self._vm_writer.writePop('pointer', 0)
        elif self._subroutine_kind == 'constructor':
            self._vm_writer.writePush('constant', self._symbol_table.varCount('field'))
            self._vm_writer.writeCall('Memory.alloc', 1)
            self._vm_writer.writePop('pointer', 0)
        self.compileStatements()
        self._expect_symbol('}')
        self._tokenizer.advance()

    def compileParameterList(self):
        if self._is_symbol(')'):
            return
        while True:
            type_ = self._read_type()
            name = self._tokenizer.identifier()
            self._symbol_table.define(name, type_, 'argument')
            self._tokenizer.advance()
            if not self._is_symbol(','):
                return
            self._tokenizer.advance()

    def compileVarDec(self):
        self._expect_keyword('var')
        self._tokenizer.advance()
        type_ = self._read_type()
        count = 0
        while True:
            self._symbol_table.define(self._tokenizer.identifier(), type_, 'local')
            count += 1
            self._tokenizer.advance()
            if not self._is_symbol(','):
                break
            self._tokenizer.advance()
        self._expect_symbol(';')
        self._tokenizer.advance()
        return count

    def compileStatements(self):
        while self._tokenizer.tokenType() == KEYWORD:
            keyword = self._tokenizer.keyword()
            if keyword == 'let': self.compileLet()
            elif keyword == 'if': self.compileIf()
            elif keyword == 'while': self.compileWhile()
            elif keyword == 'do': self.compileDo()
            elif keyword == 'return': self.compileReturn()
            else: break

    def compileLet(self):
        self._expect_keyword('let')
        self._tokenizer.advance()
        name = self._tokenizer.identifier()
        segment, index = self._segment_index(name)
        self._tokenizer.advance()
        array = self._is_symbol('[')
        if array:
            self._vm_writer.writePush(segment, index)
            self._tokenizer.advance()
            self.compileExpression()
            self._expect_symbol(']')
            self._tokenizer.advance()
            self._vm_writer.writeArithmetic('add')
            self._vm_writer.writePop('pointer', 1)
        self._expect_symbol('=')
        self._tokenizer.advance()
        self.compileExpression()
        self._expect_symbol(';')
        self._tokenizer.advance()
        self._vm_writer.writePop('that', 0) if array else self._vm_writer.writePop(segment, index)

    def compileIf(self):
        self._expect_keyword('if')
        self._tokenizer.advance()
        self._expect_symbol('(')
        self._tokenizer.advance()
        self.compileExpression()
        self._expect_symbol(')')
        self._tokenizer.advance()
        false_label = self._new_label('IF_FALSE')
        end_label = self._new_label('IF_END')
        self._vm_writer.writeArithmetic('not')
        self._vm_writer.writeIf(false_label)
        self._compile_block()
        if self._is_keyword('else'):
            self._vm_writer.writeGoto(end_label)
            self._vm_writer.writeLabel(false_label)
            self._tokenizer.advance()
            self._compile_block()
            self._vm_writer.writeLabel(end_label)
        else:
            self._vm_writer.writeLabel(false_label)

    def compileWhile(self):
        self._expect_keyword('while')
        self._tokenizer.advance()
        start = self._new_label('WHILE_EXP')
        end = self._new_label('WHILE_END')
        self._vm_writer.writeLabel(start)
        self._expect_symbol('(')
        self._tokenizer.advance()
        self.compileExpression()
        self._expect_symbol(')')
        self._tokenizer.advance()
        self._vm_writer.writeArithmetic('not')
        self._vm_writer.writeIf(end)
        self._compile_block()
        self._vm_writer.writeGoto(start)
        self._vm_writer.writeLabel(end)

    def compileDo(self):
        self._expect_keyword('do')
        self._tokenizer.advance()
        self.compileSubroutineCall()
        self._expect_symbol(';')
        self._tokenizer.advance()
        self._vm_writer.writePop('temp', 0)

    def compileReturn(self):
        self._expect_keyword('return')
        self._tokenizer.advance()
        if self._is_symbol(';'):
            self._vm_writer.writePush('constant', 0)
        else:
            self.compileExpression()
        self._vm_writer.writeReturn()
        self._expect_symbol(';')
        self._tokenizer.advance()

    def compileExpression(self):
        self.compileTerm()
        while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() in OPS:
            op = self._tokenizer.symbol()
            self._tokenizer.advance()
            self.compileTerm()
            self._vm_writer.writeCall('Math.multiply', 2) if op == '*' else self._vm_writer.writeCall('Math.divide', 2) if op == '/' else self._vm_writer.writeArithmetic(VM_OPS[op])

    def compileTerm(self):
        token_type = self._tokenizer.tokenType()
        if token_type == INT_CONST:
            self._vm_writer.writePush('constant', self._tokenizer.intVal())
            self._tokenizer.advance()
        elif token_type == STRING_CONST:
            value = self._tokenizer.stringVal()
            self._vm_writer.writePush('constant', len(value))
            self._vm_writer.writeCall('String.new', 1)
            for char in value:
                self._vm_writer.writePush('constant', ord(char))
                self._vm_writer.writeCall('String.appendChar', 2)
            self._tokenizer.advance()
        elif token_type == KEYWORD:
            value = self._tokenizer.keyword()
            if value == 'true':
                self._vm_writer.writePush('constant', 0)
                self._vm_writer.writeArithmetic('not')
            elif value in ('false', 'null'):
                self._vm_writer.writePush('constant', 0)
            elif value == 'this':
                self._vm_writer.writePush('pointer', 0)
            else:
                raise ValueError(f'Unexpected keyword term: {value}')
            self._tokenizer.advance()
        elif token_type == IDENTIFIER:
            name = self._tokenizer.identifier()
            next_token = self._tokenizer.peek_token()
            if next_token == (SYMBOL, '['):
                segment, index = self._segment_index(name)
                self._tokenizer.advance(); self._tokenizer.advance()
                self._vm_writer.writePush(segment, index)
                self.compileExpression()
                self._expect_symbol(']'); self._tokenizer.advance()
                self._vm_writer.writeArithmetic('add'); self._vm_writer.writePop('pointer', 1); self._vm_writer.writePush('that', 0)
            elif next_token in ((SYMBOL, '('), (SYMBOL, '.')):
                self.compileSubroutineCall()
            else:
                segment, index = self._segment_index(name)
                self._vm_writer.writePush(segment, index)
                self._tokenizer.advance()
        elif self._is_symbol('('):
            self._tokenizer.advance(); self.compileExpression(); self._expect_symbol(')'); self._tokenizer.advance()
        elif self._tokenizer.symbol() in UNARY_OPS:
            op = self._tokenizer.symbol()
            self._tokenizer.advance(); self.compileTerm(); self._vm_writer.writeArithmetic('neg' if op == '-' else 'not')
        else:
            raise ValueError(f'Unexpected term: {self._tokenizer.current_token()}')

    def compileSubroutineCall(self):
        first = self._tokenizer.identifier()
        self._tokenizer.advance()
        n_args = 0
        if self._is_symbol('('):
            # An unqualified call always targets the current object, including calls
            # made from a function. The VM calling convention still needs `this`.
            self._vm_writer.writePush('pointer', 0)
            n_args = 1
            name = f'{self._class_name}.{first}'
            self._tokenizer.advance()
        else:
            self._expect_symbol('.')
            self._tokenizer.advance()
            member = self._tokenizer.identifier()
            self._tokenizer.advance()
            self._expect_symbol('(')
            self._tokenizer.advance()
            kind = self._symbol_table.kindOf(first)
            if kind != 'NONE':
                self._vm_writer.writePush(kind, self._symbol_table.indexOf(first))
                n_args = 1
                name = f'{self._symbol_table.typeOf(first)}.{member}'
            else:
                name = f'{first}.{member}'
        n_args += self.compileExpressionList()
        self._expect_symbol(')')
        self._tokenizer.advance()
        self._vm_writer.writeCall(name, n_args)

    def compileExpressionList(self):
        count = 0
        if not self._is_symbol(')'):
            while True:
                self.compileExpression(); count += 1
                if not self._is_symbol(','):
                    break
                self._tokenizer.advance()
        return count

    def _compile_block(self):
        self._expect_symbol('{')
        self._tokenizer.advance(); self.compileStatements()
        self._expect_symbol('}')
        self._tokenizer.advance()

    def _read_type(self):
        if self._tokenizer.tokenType() not in (KEYWORD, IDENTIFIER):
            raise ValueError(f'Expected type, got {self._tokenizer.current_token()}')
        value = self._tokenizer.identifier() if self._tokenizer.tokenType() == IDENTIFIER else self._tokenizer.keyword()
        self._tokenizer.advance()
        return value

    def _read_type_or_void(self):
        if self._is_keyword('void'):
            self._tokenizer.advance()
        else:
            self._read_type()

    def _segment_index(self, name):
        kind = self._symbol_table.kindOf(name)
        if kind == 'NONE':
            raise ValueError(f'Undefined variable: {name}')
        return kind, self._symbol_table.indexOf(name)

    def _new_label(self, prefix):
        self._label_counter += 1
        return f'{prefix}${self._label_counter}'

    def _is_keyword(self, *values):
        return self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() in values

    def _is_symbol(self, value):
        return self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == value

    def _expect_keyword(self, value):
        if not self._is_keyword(value):
            raise ValueError(f'Expected keyword {value}, got {self._tokenizer.current_token()}')

    def _expect_symbol(self, value):
        if not self._is_symbol(value):
            raise ValueError(f'Expected symbol {value}, got {self._tokenizer.current_token()}')
