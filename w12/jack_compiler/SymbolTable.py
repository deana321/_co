class SymbolTable:
    def __init__(self):
        self._class_table = {}
        self._subroutine_table = {}
        self._counters = {
            'static': 0,
            'field': 0,
            'argument': 0,
            'local': 0,
        }

    def startSubroutine(self):
        self._subroutine_table = {}
        self._counters['argument'] = 0
        self._counters['local'] = 0

    def define(self, name, type_, kind):
        kind_lower = kind.lower()
        if kind_lower not in self._counters:
            raise ValueError(f'Unknown kind: {kind}')
        index = self._counters[kind_lower]
        entry = {
            'name': name,
            'type': type_,
            'kind': kind_lower,
            'index': index,
        }
        if kind_lower in ('static', 'field'):
            self._class_table[name] = entry
        else:
            self._subroutine_table[name] = entry
        self._counters[kind_lower] += 1

    def varCount(self, kind):
        kind_lower = kind.lower()
        if kind_lower not in self._counters:
            raise ValueError(f'Unknown kind: {kind}')
        return self._counters[kind_lower]

    def kindOf(self, name):
        if name in self._subroutine_table:
            return self._subroutine_table[name]['kind']
        if name in self._class_table:
            return self._class_table[name]['kind']
        return 'NONE'

    def typeOf(self, name):
        if name in self._subroutine_table:
            return self._subroutine_table[name]['type']
        if name in self._class_table:
            return self._class_table[name]['type']
        return None

    def indexOf(self, name):
        if name in self._subroutine_table:
            return self._subroutine_table[name]['index']
        if name in self._class_table:
            return self._class_table[name]['index']
        return -1
