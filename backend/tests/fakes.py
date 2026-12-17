"""A tiny in-memory stand-in for the database, enough to test content and SEO without a server."""
import copy


class Cursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, key, direction):
        self.docs.sort(key=lambda d: d.get(key) or '', reverse=direction < 0)
        return self

    async def to_list(self, limit):
        return self.docs[:limit]


class Collection:
    def __init__(self):
        self.docs = []

    @staticmethod
    def matches(doc, query):
        for key, want in query.items():
            value = doc.get(key)
            if isinstance(want, dict):
                if '$in' in want and value not in want['$in']:
                    return False
                if '$nin' in want and value in want['$nin']:
                    return False
                if '$lte' in want and not (value is not None and value <= want['$lte']):
                    return False
                if '$gt' in want and not (value is not None and value > want['$gt']):
                    return False
            elif value != want:
                return False
        return True

    def find(self, query=None, fields=None):
        return Cursor([copy.deepcopy(d) for d in self.docs if self.matches(d, query or {})])

    async def find_one(self, query, fields=None):
        return next((copy.deepcopy(d) for d in self.docs if self.matches(d, query)), None)

    async def update_one(self, query, change, upsert=False):
        doc = next((d for d in self.docs if self.matches(d, query)), None)
        if doc is None:
            if not upsert:
                return
            doc = {**query, **copy.deepcopy(change.get('$setOnInsert', {}))}
            self.docs.append(doc)
        doc.update(copy.deepcopy(change.get('$set', {})))

    async def update_many(self, query, change):
        for doc in self.docs:
            if self.matches(doc, query):
                doc.update(copy.deepcopy(change['$set']))

    async def create_index(self, *args, **kwargs):
        return None


class Database:
    def __init__(self):
        for name in ('pages', 'meta', 'settings', 'leads', 'admins', 'sessions', 'rate_limits', 'geography'):
            setattr(self, name, Collection())
