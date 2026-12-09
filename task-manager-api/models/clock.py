from datetime import datetime, timezone


def utcnow():
    """UTC sem tzinfo, compatível com os valores já gravados no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
