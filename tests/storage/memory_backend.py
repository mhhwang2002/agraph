"""Transactional test double, not an emulator or production storage backend."""
from copy import deepcopy
from threading import RLock


class Unit:
    def __init__(self, tables, fail_after):
        self.tables, self.remaining = tables, fail_after

    def _write(self):
        if self.remaining is not None:
            if self.remaining == 0:
                raise OSError("Injected write failure")
            self.remaining -= 1

    @staticmethod
    def _match(record, query):
        def matches(k, value):
            if k == "$or":
                return any(Unit._match(record, q) for q in value)
            current = record
            for part in k.split("."):
                if not isinstance(current, dict) or part not in current:
                    return False
                current = current[part]
            if isinstance(value, dict) and set(value) == {"$in"}:
                return current in value["$in"]
            # Scalar equality can match elements of a MongoDB array.
            return current == value or (isinstance(current, list) and value in current)
        return all(matches(k, v) for k, v in query.items())

    def find(self, name, query):
        return [deepcopy(r) for r in self.tables.get(name, []) if self._match(r, query)]

    def find_one(self, name, query):
        return next(iter(self.find(name, query)), None)

    def insert_one(self, name, document):
        self._write()
        assert self.find_one(name, {"_id": document["_id"]}) is None
        self.tables.setdefault(name, []).append(deepcopy(document))

    def replace_one(self, name, query, document):
        self._write()
        rows = self.tables.get(name, [])
        for i, r in enumerate(rows):
            if self._match(r, query):
                rows[i] = deepcopy(document)
                return True
        return False

    def delete_one(self, name, query):
        self._write()
        rows = self.tables.get(name, [])
        for i, r in enumerate(rows):
            if self._match(r, query):
                rows.pop(i)
                return
        raise AssertionError("missing record")


class MemoryBackend:
    def __init__(self):
        self.tables = {}
        self.fail_after = None
        self.lock = RLock()

    def transact(self, work, *, write=False):
        with self.lock:
            candidate = deepcopy(self.tables)
            result = work(Unit(candidate, self.fail_after))
            if write:
                self.tables = candidate
            return result
