import pytest

from modules.usie import evidence as E
from modules.usie import http as H


@pytest.fixture(autouse=True)
def _data(tmp_path, monkeypatch):
    monkeypatch.setenv("USIE_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("USIE_CERT_DIR", str(tmp_path / "certs"))


def rec(native="3yyr4m", provider="arctic_shift", method="posts/ids", query="", **kw):
    base = dict(platform="reddit", kind="post", native_id=native, url=f"https://reddit.com/comments/{native}", provider=provider,
                method=method, query=query, author="someuser", title="When and how", text="body", raw={"id": native, "t": kw.get("text", "body")})
    base.update(kw)
    return E.make(**base)
