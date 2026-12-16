"""UWSRE fixture (intentionally vulnerable, CWE-79): reflected input reaches HTML unescaped."""
from urllib.parse import parse_qs


def app(environ, start_response):
    q = parse_qs(environ.get("QUERY_STRING", ""))
    name = q.get("name", ["world"])[0]
    body = "<html><body><h1>Hello " + name + "</h1></body></html>"
    start_response("200 OK", [("Content-Type", "text/html")])
    return [body.encode("utf-8")]
