"""UR-C14N-1 JSON decoding and UTF-8 byte encoding."""

import json

PROFILE = "UR-C14N-1"
MAX_INTEGER = 2**63 - 1


class WorkflowError(ValueError):
    """A deterministic validation failure with its location."""

    def __init__(self, code, path=()):
        self.code = code
        self.path = tuple(path)
        super().__init__(f"{code} at {self.path!r}")


def check_json(value, path=()):
    """Validate the supported JSON value domain before encoding or schema use."""
    kind = type(value)
    if kind is dict:
        if any(type(key) is not str for key in value):
            raise WorkflowError("non_string_key", path)
        for key in sorted(value):
            check_json(key, (*path, key))
            check_json(value[key], (*path, key))
    elif kind is list:
        for index, item in enumerate(value):
            check_json(item, (*path, index))
    elif kind is str:
        if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise WorkflowError("surrogate", path)
    elif kind is int:
        if not -MAX_INTEGER - 1 <= value <= MAX_INTEGER:
            raise WorkflowError("integer_range", path)
    elif value is not None and kind is not bool:
        raise WorkflowError("unsupported_json_type", path)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise WorkflowError("duplicate_json_key", (key,))
        result[key] = value
    return result


def _integer(literal):
    if len(literal.lstrip("-")) > 19:
        raise WorkflowError("integer_range")
    return int(literal)


def _invalid_number(_literal):
    raise WorkflowError("unsupported_json_number")


def parse_json(data):
    """Parse strict UTF-8 JSON without losing duplicate key information."""
    if type(data) not in (str, bytes):
        raise WorkflowError("unsupported_json_input")
    try:
        value = json.loads(
            data.decode("utf-8") if isinstance(data, bytes) else data,
            object_pairs_hook=_object,
            parse_int=_integer,
            parse_float=_invalid_number,
            parse_constant=_invalid_number,
        )
    except (UnicodeError, json.JSONDecodeError) as error:
        raise WorkflowError("invalid_json") from error
    check_json(value)
    return value


def canonical_bytes(value, *, contract=None):
    """Encode a JSON value, sorting only the designated sets of a named contract."""
    if contract is not None:
        from .validation import _normalized_record

        value = _normalized_record(contract, value)
    check_json(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
