import abc
from typing import Generic, TypeVar


T = TypeVar("T")


class Factory(abc.ABC, Generic[T]):
    """A factory for creating and destroying objects."""

    @abc.abstractmethod
    async def create(
        self,
    ) -> T:
        """Create an object.

        :return: Created object.
        """

    @abc.abstractmethod
    def destroy(
        self,
        object: T,
    ) -> None:
        """Destroy an object.

        :param object: Object to destroy.
        """