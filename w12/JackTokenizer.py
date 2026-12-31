KEYWORDS = {'class', 'constructor', 'function', 'method', 'field', 'static', 'var', 'int', 'char', 'boolean', 'void', 'true', 'false', 'null', 'this', 'let', 'do', 'if', 'else', 'while', 'return'}
SYMBOLS = set('{}()[].,;+-*/&|<>=~')
KEYWORD, SYMBOL, IDENTIFIER, INT_CONST, STRING_CONST = 'keyword', 'symbol', 'identifier', 'integerConstant', 'stringConstant'


class JackTokenizer:
    def __init__(self, input_path):
        with open(input_path, encoding='utf-8-sig') as source:
            text = source.read()
        self._tokens = self._tokenize(self._remove_comments(text))
        self._index = -1
        self._current = None

    @staticmethod
    def _remove_comments(source):
        result, i = [], 0
        while i < len(source):
            if source.startswith('//', i):
                i = source.find('\n', i)
                i = len(source) if i < 0 else i
            elif source.startswith('/*', i):
                end = source.find('*/', i + 2)
                i = len(source) if end < 0 else end + 2
            else:
                result.append(source[i]); i += 1
        return ''.join(result)

    @staticmethod
    def _tokenize(source):
        tokens, i = [], 0
        while i < len(source):
            c = source[i]
            if c.isspace(): i += 1; continue
            if c in SYMBOLS: tokens.append((SYMBOL, c)); i += 1; continue
            if c == '"':
                end = source.find('"', i + 1)
                if end < 0: raise ValueError('Unterminated string constant')
                tokens.append((STRING_CONST, source[i + 1:end])); i = end + 1; continue
            if c.isdigit():
                end = i
                while end < len(source) and source[end].isdigit(): end += 1
                tokens.append((INT_CONST, source[i:end])); i = end; continue
            if c.isalpha() or c == '_':
                end = i
                while end < len(source) and (source[end].isalnum() or source[end] == '_'): end += 1
                word = source[i:end]
                tokens.append((KEYWORD if word in KEYWORDS else IDENTIFIER, word)); i = end; continue
            raise ValueError(f'Unexpected character: {c!r}')
        return tokens

    def hasMoreTokens(self): return self._index + 1 < len(self._tokens)
    def advance(self):
        if not self.hasMoreTokens(): raise StopIteration('No more tokens')
        self._index += 1; self._current = self._tokens[self._index]
    def tokenType(self): return self._current[0]
    def keyword(self): return self._current[1]
    def symbol(self): return self._current[1]
    def identifier(self): return self._current[1]
    def intVal(self): return int(self._current[1])
    def stringVal(self): return self._current[1]
    def current_token(self): return self._current
    def peek_token(self): return self._tokens[self._index + 1] if self._index + 1 < len(self._tokens) else None
