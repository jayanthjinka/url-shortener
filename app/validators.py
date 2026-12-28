from pydantic import HttpUrl, TypeAdapter, ValidationError

url_adapter = TypeAdapter(HttpUrl)


def is_valid_url(url):
    if not isinstance(url, str) or not url.strip():
        return False

    try:
        parsed_url = url_adapter.validate_python(url)

        if parsed_url.host is None or ".." in parsed_url.host:
            return False

        return True
    except ValidationError:
        return False
