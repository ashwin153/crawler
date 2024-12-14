import dataclasses
import datetime
from typing import Generic, TypeVar


T = TypeVar("T")


@dataclasses.dataclass
class Object(Generic[T]):
    """A pooled object.

    :param value: Value of the object.
    :param errors: Number of errors that occurred while using the object.
    :param created_at: Time that the object was created.
    :param usages: Number of times the object has been used.
    """

    value: T
    errors: int = 0
    created_at: datetime.datetime = dataclasses.field(default_factory=datetime.datetime.now)
    usages: int = 0