"""Parser for the nand2tetris VM language."""


class Parser:
    C_ARITHMETIC = "C_ARITHMETIC"
    C_PUSH = "C_PUSH"
    C_POP = "C_POP"
    C_LABEL = "C_LABEL"
    C_GOTO = "C_GOTO"
    C_IF = "C_IF"
    C_FUNCTION = "C_FUNCTION"
    C_RETURN = "C_RETURN"
    C_CALL = "C_CALL"

    _ARITHMETIC = {"add", "sub", "neg", "eq", "gt", "lt", "and", "or", "not"}
    _TYPES = {
        "push": C_PUSH,
        "pop": C_POP,
        "label": C_LABEL,
        "goto": C_GOTO,
        "if-goto": C_IF,
        "function": C_FUNCTION,
        "return": C_RETURN,
        "call": C_CALL,
    }

    def __init__(self, file_name):
        self._commands = []
        with open(file_name, "r", encoding="utf-8-sig") as source:
            for raw_line in source:
                command = raw_line.split("//", 1)[0].strip()
                if command:
                    self._commands.append(command)
        self._index = -1
        self._current = None

    def has_more_lines(self):
        return self._index + 1 < len(self._commands)

    def advance(self):
        if not self.has_more_lines():
            raise StopIteration("No more VM commands")
        self._index += 1
        self._current = self._commands[self._index]

    def _tokens(self):
        if self._current is None:
            raise RuntimeError("Call advance() first")
        return self._current.split()

    def command_type(self):
        command = self._tokens()[0]
        if command in self._ARITHMETIC:
            return self.C_ARITHMETIC
        if command in self._TYPES:
            return self._TYPES[command]
        raise ValueError("Unknown VM command: %r" % command)

    def arg1(self):
        command_type = self.command_type()
        tokens = self._tokens()
        if command_type == self.C_ARITHMETIC:
            return tokens[0]
        if command_type == self.C_RETURN:
            raise ValueError("return has no arg1")
        if len(tokens) < 2:
            raise ValueError("Missing arg1: %r" % self._current)
        return tokens[1]

    def arg2(self):
        tokens = self._tokens()
        if len(tokens) < 3:
            raise ValueError("Missing arg2: %r" % self._current)
        try:
            return int(tokens[2])
        except ValueError as error:
            raise ValueError("arg2 must be an integer: %r" % tokens[2]) from error
