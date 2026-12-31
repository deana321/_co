class SymbolTable:
    def __init__(self):
        self._class = {}
        self._subroutine = {}
        self._counts = {'static': 0, 'field': 0, 'argument': 0, 'local': 0}

    def startSubroutine(self):
        self._subroutine = {}
        self._counts['argument'] = self._counts['local'] = 0

    def define(self, name, type_, kind):
        kind = kind.lower()
        if kind not in self._counts: raise ValueError(f'Unknown kind: {kind}')
        entry = (type_, kind, self._counts[kind])
        (self._class if kind in ('static', 'field') else self._subroutine)[name] = entry
        self._counts[kind] += 1

    def varCount(self, kind): return self._counts[kind.lower()]
    def _entry(self, name): return self._subroutine.get(name, self._class.get(name))
    def kindOf(self, name): return self._entry(name)[1] if self._entry(name) else 'NONE'
    def typeOf(self, name): return self._entry(name)[0] if self._entry(name) else None
    def indexOf(self, name): return self._entry(name)[2] if self._entry(name) else -1
