"""Retain process control as primary even when construction cleanup also fails."""

from contextlib import ExitStack
from types import TracebackType
from typing import Literal, override


class ConstructionCleanup(ExitStack):
    @override
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> Literal[False]:
        try:
            super().__exit__(exc_type, exc_value, traceback)
        except BaseException as cleanup_error:
            if exc_value is not None and not isinstance(exc_value, Exception):
                raise exc_value.with_traceback(traceback) from cleanup_error
            raise
        return False
