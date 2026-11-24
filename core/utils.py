"""Small helpers shared by the API apps."""


def parse_int_param(params, name):
    """Return a query parameter as an integer, or None if it is missing or not numeric."""
    value = params.get(name, '')
    return int(value) if value.isdigit() else None


def parse_ordering(value, allowed, default):
    """Turn a sort parameter such as '-rating' into an order_by field, or return the default if unsupported."""
    field = allowed.get(value.lstrip('-'))
    if field is None:
        return default
    return f'-{field}' if value.startswith('-') else field
