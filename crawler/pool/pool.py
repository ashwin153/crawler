import asyncio
import contextlib
from typing import AsyncIterator, Generic, TypeVar

from crawler.pool.factory import Factory
from crawler.pool.object import Object
from crawler.pool.rule import Rule


T = TypeVar("T")


class Pool(Generic[T]):
    """An object pool.

    :param factory: Factory for creating and destroying objects.
    :param rules: Lifecycle rules of objects in the pool.
    :param max_size: Maximum number of objects that can be created at a time.
    """

    def __init__(
        self,
        *,
        factory: Factory[T],
        rules: list[Rule.Base] | None = None,
        max_size: int,
    ) -> None:
        self._factory = factory
        self._rules = rules or []
        self._max_size = max_size

        self._closed = False
        self._lock = asyncio.Lock()
        self._queue = asyncio.Queue[Object]()
        self._size = 0

    @contextlib.asynccontextmanager
    async def get(
        self,
    ) -> AsyncIterator[T]:
        """Get an from the pool on enter and return it on exit.

        :return: Resource.
        """
        assert not self._closed, "get was called after the pool was closed"

        object = await self._get_or_create()

        try:
            yield object.value
        except BaseException:
            object.errors += 1
            await self._put_or_destroy(object)
            raise
        else:
            object.usages += 1
            await self._put_or_destroy(object)

    async def _get_or_create(
        self,
    ) -> Object[T]:
        async with self._lock:
            if self._queue.empty() and self._size < self._max_size:
                object = Object(value=await self._factory.create())
                self._size += 1
            else:
                object = await self._queue.get()

        if any(rule.is_expired(object) for rule in self._rules):
            try:
                self._factory.destroy(object.value)
                object = Object(value=await self._factory.create())
            except Exception:
                await self._put_or_destroy(object)
                raise

        return object

    async def _put_or_destroy(
        self,
        object: Object[T],
    ) -> None:
        if self._closed:
            self._factory.destroy(object.value)
        else:
            await self._queue.put(object)

    def close(
        self,
    ) -> None:
        """Close the pool and destroy all created resources."""
        self._closed = True

        while True:
            try:
                object = self._queue.get_nowait()
                self._factory.destroy(object.value)
            except asyncio.QueueEmpty:
                return