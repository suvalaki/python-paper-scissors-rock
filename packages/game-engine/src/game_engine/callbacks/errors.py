"""Diagnostic formatting must not introduce another exception."""


def exception_text(error: BaseException, limit: int = 512) -> str:
    try:
        message = str(error).strip()
    except BaseException:
        return type(error).__name__[:limit]
    return (message or type(error).__name__)[:limit]
