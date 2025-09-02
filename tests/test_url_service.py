import pytest

import mongomock

from url_shortener.app.services.url_service import UrlService
from url_shortener.app.models.url import URLDocument
from url_shortener.app.utils import base62


# ---- Fake asynchronous wrappers over mongomock and redis ------------------------------------


class FakeAsyncCursor:
    def __init__(self, cursor):
        self._cursor = cursor
        self._iter = None

    def sort(self, key, direction):
        self._cursor = self._cursor.sort(key, direction)
        return self

    def limit(self, n):
        self._cursor = self._cursor.limit(n)
        return self

    def __aiter__(self):
        self._iter = iter(self._cursor)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


class FakeAsyncCollection:
    def __init__(self, coll):
        self._coll = coll

    async def find_one_and_update(self, filter, update, upsert=False, return_document=False):
        return self._coll.find_one_and_update(filter, update, upsert=upsert, return_document=return_document)

    async def update_one(self, filter, update, upsert=False):
        return self._coll.update_one(filter, update, upsert=upsert)

    async def find_one(self, filter, projection=None):
        return self._coll.find_one(filter, projection)

    async def insert_one(self, document):
        return self._coll.insert_one(document)

    async def delete_one(self, filter):
        return self._coll.delete_one(filter)

    async def create_index(self, key, **kwargs):
        # mongomock ignores index creation; return a dummy name
        return f"{key}_idx"

    def find(self, filter):
        cursor = self._coll.find(filter)
        return FakeAsyncCursor(cursor)


class FakeAsyncDatabase:
    def __init__(self, db):
        self._db = db

    def __getitem__(self, name):
        return FakeAsyncCollection(self._db[name])


class FakeRedis:
    def __init__(self):
        self.store = {}

    async def get(self, key):
        return self.store.get(key)

    async def setex(self, key, ttl, value):
        self.store[key] = value

    async def delete(self, key):
        self.store.pop(key, None)

    async def close(self):
        pass


# ---- Tests -----------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_and_resolve_urls():
    # Setup fake database and cache
    mongo = mongomock.MongoClient()
    async_db = FakeAsyncDatabase(mongo["test_db"])
    cache = FakeRedis()
    service = UrlService(async_db, cache)
    # Create first URL
    res1 = await service.create_short_url("https://example.com/first")
    assert res1["slug"]
    assert res1["short_url"].endswith(res1["slug"])
    # Create second URL and ensure unique slug
    res2 = await service.create_short_url("https://example.com/second")
    assert res2["slug"] != res1["slug"]
    # Resolve slug
    target = await service.resolve_slug(res1["slug"])
    assert target == "https://example.com/first"
    # Custom alias
    res_custom = await service.create_short_url("https://example.com/custom", custom_alias="myalias")
    assert res_custom["slug"] == "myalias"
    with pytest.raises(Exception):
        # Duplicate alias should raise HTTPException
        await service.create_short_url("https://example.com/custom2", custom_alias="myalias")