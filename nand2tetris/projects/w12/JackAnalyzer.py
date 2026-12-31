import html
import os
import sys

from JackTokenizer import KEYWORD, SYMBOL, IDENTIFIER, INT_CONST, STRING_CONST, JackTokenizer


class Analyzer:
    def __init__(self, input_path):
        self.tokenizer = JackTokenizer(input_path)
        self.lines = []
        self.indent = 0

    def emit(self, text):
        self.lines.append('  ' * self.indent + text)

    def open(self, tag):
        self.emit(f'<{tag}>')
        self.indent += 1

    def close(self, tag):
        self.indent -= 1
        self.emit(f'</{tag}>')

    def token(self):
        kind, value = self.tokenizer.current_token()
        tag = {
            KEYWORD: 'keyword',
            SYMBOL: 'symbol',
            IDENTIFIER: 'identifier',
            INT_CONST: 'integerConstant',
            STRING_CONST: 'stringConstant',
        }[kind]
        self.emit(f'<{tag}> {html.escape(value, quote=True)} </{tag}>')

    def advance(self):
        self.tokenizer.advance()

    def is_value(self, value):
        current = self.tokenizer.current_token()
        return current is not None and current[1] == value

    def eat(self, value):
        if not self.is_value(value):
            raise ValueError(f'expected {value!r}, got {self.tokenizer.current_token()!r}')
        self.token()
        self.advance()

    def compile_class(self):
        self.open('class')
        self.eat('class')
        self.token()
        self.advance()
        self.eat('{')
        while self.is_value('static') or self.is_value('field'):
            self.compile_class_var_dec()
        while self.is_value('constructor') or self.is_value('function') or self.is_value('method'):
            self.compile_subroutine()
        self.eat('}')
        self.close('class')

    def compile_class_var_dec(self):
        self.open('classVarDec')
        self.token(); self.advance()
        self.compile_type()
        self.token(); self.advance()
        while self.is_value(','):
            self.token(); self.advance()
            self.token(); self.advance()
        self.eat(';')
        self.close('classVarDec')

    def compile_type(self):
        self.token(); self.advance()

    def compile_subroutine(self):
        self.open('subroutineDec')
        self.token(); self.advance()
        self.token(); self.advance()
        self.token(); self.advance()
        self.eat('(')
        self.compile_parameter_list()
        self.eat(')')
        self.compile_subroutine_body()
        self.close('subroutineDec')

    def compile_parameter_list(self):
        self.open('parameterList')
        if not self.is_value(')'):
            self.compile_type()
            self.token(); self.advance()
            while self.is_value(','):
                self.token(); self.advance()
                self.compile_type()
                self.token(); self.advance()
        self.close('parameterList')

    def compile_subroutine_body(self):
        self.open('subroutineBody')
        self.eat('{')
        while self.is_value('var'):
            self.compile_var_dec()
        self.compile_statements()
        self.eat('}')
        self.close('subroutineBody')

    def compile_var_dec(self):
        self.open('varDec')
        self.eat('var')
        self.compile_type()
        self.token(); self.advance()
        while self.is_value(','):
            self.token(); self.advance()
            self.token(); self.advance()
        self.eat(';')
        self.close('varDec')

    def compile_statements(self):
        self.open('statements')
        while self.tokenizer.current_token() and self.tokenizer.current_token()[1] in {'let', 'if', 'while', 'do', 'return'}:
            statement = self.tokenizer.current_token()[1]
            getattr(self, f'compile_{statement}')()
        self.close('statements')

    def compile_let(self):
        self.open('letStatement')
        self.eat('let')
        self.token(); self.advance()
        if self.is_value('['):
            self.eat('['); self.compile_expression(); self.eat(']')
        self.eat('='); self.compile_expression(); self.eat(';')
        self.close('letStatement')

    def compile_if(self):
        self.open('ifStatement')
        self.eat('if'); self.eat('('); self.compile_expression(); self.eat(')')
        self.compile_block()
        if self.is_value('else'):
            self.eat('else'); self.compile_block()
        self.close('ifStatement')

    def compile_while(self):
        self.open('whileStatement')
        self.eat('while'); self.eat('('); self.compile_expression(); self.eat(')'); self.compile_block()
        self.close('whileStatement')

    def compile_do(self):
        self.open('doStatement')
        self.eat('do'); self.compile_subroutine_call(); self.eat(';')
        self.close('doStatement')

    def compile_return(self):
        self.open('returnStatement')
        self.eat('return')
        if not self.is_value(';'):
            self.compile_expression()
        self.eat(';')
        self.close('returnStatement')

    def compile_block(self):
        self.eat('{'); self.compile_statements(); self.eat('}')

    def compile_expression(self):
        self.open('expression')
        self.compile_term()
        while self.tokenizer.current_token() and self.tokenizer.current_token()[1] in {'+', '-', '*', '/', '&', '|', '<', '>', '='}:
            self.token(); self.advance(); self.compile_term()
        self.close('expression')

    def compile_term(self):
        self.open('term')
        kind, value = self.tokenizer.current_token()
        if kind in {INT_CONST, STRING_CONST} or (kind == KEYWORD and value in {'true', 'false', 'null', 'this'}):
            self.token(); self.advance()
        elif kind == IDENTIFIER:
            self.token(); self.advance()
            if self.is_value('['):
                self.eat('['); self.compile_expression(); self.eat(']')
            elif self.is_value('(') or self.is_value('.'):
                self.compile_subroutine_call_tail()
        elif value == '(':
            self.eat('('); self.compile_expression(); self.eat(')')
        elif value in {'-', '~'}:
            self.token(); self.advance(); self.compile_term()
        else:
            raise ValueError(f'invalid term: {self.tokenizer.current_token()!r}')
        self.close('term')

    def compile_subroutine_call(self):
        self.token(); self.advance()
        self.compile_subroutine_call_tail()

    def compile_subroutine_call_tail(self):
        if self.is_value('.'):
            self.eat('.'); self.token(); self.advance()
        self.eat('(')
        self.compile_expression_list()
        self.eat(')')

    def compile_expression_list(self):
        self.open('expressionList')
        if not self.is_value(')'):
            self.compile_expression()
            while self.is_value(','):
                self.eat(','); self.compile_expression()
        self.close('expressionList')

    def run(self):
        self.advance()
        self.compile_class()
        return '\n'.join(self.lines) + '\n'


def write_tokens(input_path, output_path):
    tokenizer = JackTokenizer(input_path)
    lines = ['<tokens>']
    while tokenizer.hasMoreTokens():
        tokenizer.advance()
        kind, value = tokenizer.current_token()
        tag = {KEYWORD: 'keyword', SYMBOL: 'symbol', IDENTIFIER: 'identifier',
               INT_CONST: 'integerConstant', STRING_CONST: 'stringConstant'}[kind]
        lines.append(f'<{tag}> {html.escape(value, quote=True)} </{tag}>')
    lines.append('</tokens>')
    with open(output_path, 'w', encoding='utf-8', newline='\n') as output:
        output.write('\n'.join(lines) + '\n')


def main(argv):
    if len(argv) != 2:
        print('Usage: python JackAnalyzer.py source')
        return 2
    source = argv[1]
    paths = [source] if os.path.isfile(source) else [
        os.path.join(source, name) for name in sorted(os.listdir(source)) if name.endswith('.jack')
    ]
    for path in paths:
        base, _ = os.path.splitext(path)
        write_tokens(path, base + 'T.xml')
        with open(base + '.xml', 'w', encoding='utf-8', newline='\n') as output:
            output.write(Analyzer(path).run())
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
