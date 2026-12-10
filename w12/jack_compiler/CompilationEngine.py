from JackTokenizer import (
    KEYWORD, SYMBOL, IDENTIFIER, INT_CONST, STRING_CONST,
    JackTokenizer
)
from SymbolTable import SymbolTable
from VMWriter import VMWriter

OPS = {'+', '-', '*', '/', '&', '|', '<', '>', '='}
UNARY_OPS = {'-', '~'}
KEYWORD_CONSTANTS = {'true', 'false', 'null', 'this'}
VM_OPS = {
    '+': 'add',
    '-': 'sub',
    '&': 'and',
    '|': 'or',
    '<': 'lt',
    '>': 'gt',
    '=': 'eq',
}
CLASS_SUBROUTINES = {'Math.multiply', 'Math.divide', 'Array.new', 'String.new', 'String.appendChar'}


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

        while self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() in ('static', 'field'):
            self.compileClassVarDec()

        while self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() in ('constructor', 'function', 'method'):
            self.compileSubroutine()

        self._expect_symbol('}')
        self._vm_writer.close()

    def compileClassVarDec(self):
        kind = self._tokenizer.keyword()
        self._tokenizer.advance()
        type_ = self._tokenizer.keyword() if self._tokenizer.tokenType() == KEYWORD else self._tokenizer.identifier()
        self._tokenizer.advance()
        self._symbol_table.define(self._tokenizer.identifier(), type_, kind)
        self._tokenizer.advance()
        while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ',':
            self._tokenizer.advance()
            self._symbol_table.define(self._tokenizer.identifier(), type_, kind)
            self._tokenizer.advance()
        self._expect_symbol(';')
        self._tokenizer.advance()

    def compileSubroutine(self):
        self._subroutine_kind = self._tokenizer.keyword()
        self._tokenizer.advance()  # return type (void or type)
        self._tokenizer.advance()  # subroutine name
        subroutine_name = f'{self._class_name}.{self._tokenizer.identifier()}'
        self._tokenizer.advance()  # (
        self._expect_symbol('(')
        self._symbol_table.startSubroutine()
        self._tokenizer.advance()  # first parameter or )
        self.compileParameterList()
        self._expect_symbol(')')
        self._tokenizer.advance()  # {
        self._tokenizer.advance()  # first varDec or statement

        n_locals = 0
        while self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() == 'var':
            n_locals += self.compileVarDec()

        self._vm_writer.writeFunction(subroutine_name, n_locals)

        if self._subroutine_kind == 'method':
            self._vm_writer.writePush('argument', 0)
            self._vm_writer.writePop('pointer', 0)
        elif self._subroutine_kind == 'constructor':
            n_fields = self._symbol_table.varCount('field')
            self._vm_writer.writePush('constant', n_fields)
            self._vm_writer.writeCall('Memory.alloc', 1)
            self._vm_writer.writePop('pointer', 0)

        self.compileStatements()
        self._expect_symbol('}')
        self._tokenizer.advance()

    def compileParameterList(self):
        if self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ')':
            return
        type_ = self._tokenizer.keyword() if self._tokenizer.tokenType() == KEYWORD else self._tokenizer.identifier()
        self._tokenizer.advance()
        self._symbol_table.define(self._tokenizer.identifier(), type_, 'argument')
        self._tokenizer.advance()
        while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ',':
            self._tokenizer.advance()
            type_ = self._tokenizer.keyword() if self._tokenizer.tokenType() == KEYWORD else self._tokenizer.identifier()
            self._tokenizer.advance()
            self._symbol_table.define(self._tokenizer.identifier(), type_, 'argument')
            self._tokenizer.advance()

    def compileVarDec(self):
        self._expect_keyword('var')
        self._tokenizer.advance()
        type_ = self._tokenizer.keyword() if self._tokenizer.tokenType() == KEYWORD else self._tokenizer.identifier()
        self._tokenizer.advance()
        count = 0
        self._symbol_table.define(self._tokenizer.identifier(), type_, 'local')
        count += 1
        self._tokenizer.advance()
        while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ',':
            self._tokenizer.advance()
            self._symbol_table.define(self._tokenizer.identifier(), type_, 'local')
            count += 1
            self._tokenizer.advance()
        self._expect_symbol(';')
        self._tokenizer.advance()
        return count

    def compileStatements(self):
        while self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() in ('let', 'if', 'while', 'do', 'return'):
            keyword = self._tokenizer.keyword()
            if keyword == 'let':
                self.compileLet()
            elif keyword == 'if':
                self.compileIf()
            elif keyword == 'while':
                self.compileWhile()
            elif keyword == 'do':
                self.compileDo()
            elif keyword == 'return':
                self.compileReturn()

    def compileLet(self):
        self._expect_keyword('let')
        self._tokenizer.advance()
        var_name = self._tokenizer.identifier()
        kind = self._symbol_table.kindOf(var_name)
        index = self._symbol_table.indexOf(var_name)
        segment = kind
        self._tokenizer.advance()
        is_array = False
        if self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == '[':
            is_array = True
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
        if is_array:
            self._vm_writer.writePop('that', 0)
        else:
            self._vm_writer.writePop(segment, index)

    def compileIf(self):
        self._expect_keyword('if')
        self._tokenizer.advance()
        self._expect_symbol('(')
        self._tokenizer.advance()
        self.compileExpression()
        self._expect_symbol(')')
        self._tokenizer.advance()
        self._vm_writer.writeArithmetic('not')
        label1 = self._new_label('IF_TRUE')
        label2 = self._new_label('IF_FALSE')
        self._vm_writer.writeIf(label1)
        self._expect_symbol('{')
        self._tokenizer.advance()
        self.compileStatements()
        self._expect_symbol('}')
        self._tokenizer.advance()
        self._vm_writer.writeGoto(label2)
        self._vm_writer.writeLabel(label1)
        if self._tokenizer.tokenType() == KEYWORD and self._tokenizer.keyword() == 'else':
            self._tokenizer.advance()
            self._expect_symbol('{')
            self._tokenizer.advance()
            self.compileStatements()
            self._expect_symbol('}')
            self._tokenizer.advance()
        self._vm_writer.writeLabel(label2)

    def compileWhile(self):
        self._expect_keyword('while')
        self._tokenizer.advance()
        self._expect_symbol('(')
        self._tokenizer.advance()
        label1 = self._new_label('WHILE_EXP')
        label2 = self._new_label('WHILE_END')
        self._vm_writer.writeLabel(label1)
        self.compileExpression()
        self._expect_symbol(')')
        self._tokenizer.advance()
        self._vm_writer.writeArithmetic('not')
        self._vm_writer.writeIf(label2)
        self._expect_symbol('{')
        self._tokenizer.advance()
        self.compileStatements()
        self._expect_symbol('}')
        self._tokenizer.advance()
        self._vm_writer.writeGoto(label1)
        self._vm_writer.writeLabel(label2)

    def compileDo(self):
        self._expect_keyword('do')
        self._tokenizer.advance()
        n_args = self.compileSubroutineCall()
        self._expect_symbol(';')
        self._tokenizer.advance()
        self._vm_writer.writePop('temp', 0)

    def compileReturn(self):
        self._expect_keyword('return')
        self._tokenizer.advance()
        if self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ';':
            self._vm_writer.writePush('constant', 0)
            self._vm_writer.writeReturn()
            self._tokenizer.advance()
        else:
            self.compileExpression()
            self._expect_symbol(';')
            self._vm_writer.writeReturn()
            self._tokenizer.advance()

    def compileExpression(self):
        self.compileTerm()
        while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() in OPS:
            op = self._tokenizer.symbol()
            self._tokenizer.advance()
            self.compileTerm()
            if op == '*':
                self._vm_writer.writeCall('Math.multiply', 2)
            elif op == '/':
                self._vm_writer.writeCall('Math.divide', 2)
            else:
                self._vm_writer.writeArithmetic(VM_OPS[op])

    def compileTerm(self):
        token_type = self._tokenizer.tokenType()
        if token_type == INT_CONST:
            self._vm_writer.writePush('constant', self._tokenizer.intVal())
            self._tokenizer.advance()
        elif token_type == STRING_CONST:
            s = self._tokenizer.stringVal()
            self._vm_writer.writePush('constant', len(s))
            self._vm_writer.writeCall('String.new', 1)
            for ch in s:
                self._vm_writer.writePush('constant', ord(ch))
                self._vm_writer.writeCall('String.appendChar', 2)
            self._tokenizer.advance()
        elif token_type == KEYWORD:
            kw = self._tokenizer.keyword()
            if kw == 'true':
                self._vm_writer.writePush('constant', 0)
                self._vm_writer.writeArithmetic('not')
            elif kw in ('false', 'null'):
                self._vm_writer.writePush('constant', 0)
            elif kw == 'this':
                self._vm_writer.writePush('pointer', 0)
            self._tokenizer.advance()
        elif token_type == IDENTIFIER:
            var_name = self._tokenizer.identifier()
            peek = self._tokenizer.peek_token()
            if peek and peek[0] == SYMBOL and peek[1] == '[':
                self._tokenizer.advance()
                self._vm_writer.writePush(self._symbol_table.kindOf(var_name), self._symbol_table.indexOf(var_name))
                self._tokenizer.advance()
                self.compileExpression()
                self._expect_symbol(']')
                self._tokenizer.advance()
                self._vm_writer.writeArithmetic('add')
                self._vm_writer.writePop('pointer', 1)
                self._vm_writer.writePush('that', 0)
            elif peek and peek[0] == SYMBOL and peek[1] in ('(', '.'):
                self.compileSubroutineCall()
            else:
                self._tokenizer.advance()
                kind = self._symbol_table.kindOf(var_name)
                index = self._symbol_table.indexOf(var_name)
                self._vm_writer.writePush(kind, index)
        elif token_type == SYMBOL and self._tokenizer.symbol() == '(':
            self._tokenizer.advance()
            self.compileExpression()
            self._expect_symbol(')')
            self._tokenizer.advance()
        elif token_type == SYMBOL and self._tokenizer.symbol() in UNARY_OPS:
            op = self._tokenizer.symbol()
            self._tokenizer.advance()
            self.compileTerm()
            if op == '-':
                self._vm_writer.writeArithmetic('neg')
            elif op == '~':
                self._vm_writer.writeArithmetic('not')
        else:
            raise ValueError(f'Unexpected term: {token_type} {self._tokenizer.current_token()}')

    def compileSubroutineCall(self):
        first = self._tokenizer.identifier()
        self._tokenizer.advance()
        n_args = 0
        if self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == '(':
            subroutine_name = f'{self._class_name}.{first}'
            if self._subroutine_kind == 'method':
                self._vm_writer.writePush('pointer', 0)
                n_args += 1
            self._tokenizer.advance()
            n_args += self.compileExpressionList()
            self._expect_symbol(')')
            self._tokenizer.advance()
            self._vm_writer.writeCall(subroutine_name, n_args)
        elif self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == '.':
            self._tokenizer.advance()
            subroutine_name_part = self._tokenizer.identifier()
            self._tokenizer.advance()
            self._expect_symbol('(')
            self._tokenizer.advance()
            kind = self._symbol_table.kindOf(first)
            if kind != 'NONE':
                self._vm_writer.writePush(kind, self._symbol_table.indexOf(first))
                n_args += 1
                subroutine_name = f'{self._symbol_table.typeOf(first)}.{subroutine_name_part}'
            else:
                subroutine_name = f'{first}.{subroutine_name_part}'
            n_args += self.compileExpressionList()
            self._expect_symbol(')')
            self._tokenizer.advance()
            self._vm_writer.writeCall(subroutine_name, n_args)
        else:
            raise ValueError(f'Unexpected token after identifier: {self._tokenizer.tokenType()}')
        return n_args

    def compileExpressionList(self):
        n_args = 0
        if not (self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ')'):
            self.compileExpression()
            n_args += 1
            while self._tokenizer.tokenType() == SYMBOL and self._tokenizer.symbol() == ',':
                self._tokenizer.advance()
                self.compileExpression()
                n_args += 1
        return n_args

    def _new_label(self, prefix):
        self._label_counter += 1
        return f'{prefix}${self._label_counter}'

    def _expect_keyword(self, kw):
        if self._tokenizer.tokenType() != KEYWORD or self._tokenizer.keyword() != kw:
            raise ValueError(f'Expected keyword {kw}, got {self._tokenizer.current_token()}')

    def _expect_symbol(self, sym):
        if self._tokenizer.tokenType() != SYMBOL or self._tokenizer.symbol() != sym:
            raise ValueError(f'Expected symbol {sym}, got {self._tokenizer.current_token()}')
