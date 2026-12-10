KEYWORDS = {
    'class', 'constructor', 'function', 'method', 'field', 'static', 'var',
    'int', 'char', 'boolean', 'void', 'true', 'false', 'null', 'this',
    'let', 'do', 'if', 'else', 'while', 'return'
}

SYMBOLS = set('{}()[].,;+-*/&|<>=~')

KEYWORD = 'keyword'
SYMBOL = 'symbol'
IDENTIFIER = 'identifier'
INT_CONST = 'integerConstant'
STRING_CONST = 'stringConstant'


class JackTokenizer:
    def __init__(self, input_path):
        with open(input_path, 'r', encoding='utf-8') as f:
            source = f.read()
        source = self._remove_comments(source)
        self._tokens = self._tokenize(source)
        self._index = -1
        self._current = None

    @staticmethod
    def _remove_comments(source):
        result = []
        i = 0
        n = len(source)
        while i < n:
            if source[i:i+2] == '//':
                j = source.find('\n', i)
                if j == -1:
                    j = n
                i = j
            elif source[i:i+2] == '/*':
                j = source.find('*/', i + 2)
                if j == -1:
                    j = n
                else:
                    j += 2
                i = j
            else:
                result.append(source[i])
                i += 1
        return ''.join(result)

    @staticmethod
    def _tokenize(source):
        tokens = []
        i = 0
        n = len(source)
        while i < n:
            c = source[i]
            if c.isspace():
                i += 1
                continue
            if c in SYMBOLS:
                tokens.append((SYMBOL, c))
                i += 1
                continue
            if c == '"':
                j = source.find('"', i + 1)
                if j == -1:
                    raise ValueError(f'Unterminated string at pos {i}')
                tokens.append((STRING_CONST, source[i+1:j]))
                i = j + 1
                continue
            if c.isdigit():
                j = i
                while j < n and source[j].isdigit():
                    j += 1
                tokens.append((INT_CONST, source[i:j]))
                i = j
                continue
            if c.isalpha() or c == '_':
                j = i
                while j < n and (source[j].isalnum() or source[j] == '_'):
                    j += 1
                word = source[i:j]
                if word in KEYWORDS:
                    tokens.append((KEYWORD, word))
                else:
                    tokens.append((IDENTIFIER, word))
                i = j
                continue
            raise ValueError(f'Unexpected character: {c!r} at pos {i}')
        return tokens

    def hasMoreTokens(self):
        return self._index + 1 < len(self._tokens)

    def advance(self):
        if not self.hasMoreTokens():
            raise StopIteration('No more tokens')
        self._index += 1
        self._current = self._tokens[self._index]

    def tokenType(self):
        return self._current[0]

    def keyword(self):
        return self._current[1]

    def symbol(self):
        return self._current[1]

    def identifier(self):
        return self._current[1]

    def intVal(self):
        return int(self._current[1])

    def stringVal(self):
        return self._current[1]

    def current_token(self):
        if self._current is None:
            return None
        return self._tokens[self._index]

    def peek_token(self):
        if self._index + 1 >= len(self._tokens):
            return None
        return self._tokens[self._index + 1]
