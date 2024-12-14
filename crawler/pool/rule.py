import abc
import dataclasses
import datetime

from crawler.pool.object import Object


class Rule:
    """Lifecycle rules."""

    class Base:
        """Condition after which objects in a pool are recycled."""

        @abc.abstractmethod
        def is_expired(
            self,
            object: Object,
        ) -> bool:
            """Whether or not the ``object`` is considered expired by this lifecycle rule.

            :param object: Object to evaluate.
            :return: Whether or not ``object`` is expired.
            """

    @dataclasses.dataclass(frozen=True)
    class Age(Base):
        """Recycle objects are they have existed longer than ``max``.

        :param max: Maximum age of objects in a pool.
        """

        max: datetime.timedelta

        def is_expired(
            self,
            object: Object,
        ) -> bool:
            return datetime.datetime.now() - object.created_at >= self.max

    @dataclasses.dataclass(frozen=True)
    class Error(Base):
        """Recycle objects after they encounter ``count`` errors.

        :param count: Maximum number of errors that can be raised while using objects in a pool.
        """

        count: int

        def is_expired(
            self,
            object: Object,
        ) -> bool:
            return object.errors >= self.count

    @dataclasses.dataclass(frozen=True)
    class Usage(Base):
        """Recycle objects after they are used ``count`` times.

        :param count: Maximum number of times objects in a pool can be used.
        """

        count: int

        def is_expired(
            self,
            object: Object,
        ) -> bool:
            return object.usages >= self.count