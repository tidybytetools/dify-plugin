import importlib
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import apify_client_lite as lite  # noqa: E402


class FakeResp:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data
        self.ok = 200 <= status < 300

    def json(self):
        if isinstance(self._data, Exception):
            raise self._data
        return self._data


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def post(self, url, **kw):
        self.calls.append((url, kw))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(lite.time, "sleep", lambda s: None)


def test_ok_and_cost_cap_sent():
    s = FakeSession([FakeResp(200, [{"a": 1}])])
    out = lite.run_actor("tok", "json-repair", {"jsonText": "{}"}, 0.5, session=s)
    assert out == [{"a": 1}]
    url, kw = s.calls[0]
    assert url.endswith("/acts/tidybytetools~json-repair/run-sync-get-dataset-items")
    assert kw["params"]["maxTotalChargeUsd"] == "0.50" and kw["timeout"] > 120


def test_retry_once_on_429_then_ok():
    s = FakeSession([FakeResp(429), FakeResp(200, [])])
    assert lite.run_actor("tok", "json-repair", {}, 0.5, session=s) == []
    assert len(s.calls) == 2


def test_gives_up_after_two_5xx():
    s = FakeSession([FakeResp(502), FakeResp(503)])
    with pytest.raises(lite.ToolInputError, match="busy"):
        lite.run_actor("tok", "json-repair", {}, 0.5, session=s)


def test_network_error_message_has_no_token():
    s = FakeSession([requests.ConnectionError("boom SECRET"), requests.ConnectionError("x")])
    with pytest.raises(lite.ToolInputError) as e:
        lite.run_actor("SECRET-TOKEN", "json-repair", {}, 0.5, session=s)
    assert "SECRET" not in str(e.value)


@pytest.mark.parametrize("status,msg", [(401, "rejected"), (402, "credit"), (408, "longer")])
def test_clear_errors(status, msg):
    with pytest.raises(lite.ToolInputError, match=msg):
        lite.run_actor("tok", "json-repair", {}, 0.5, session=FakeSession([FakeResp(status)]))


def test_unknown_actor_and_missing_token():
    with pytest.raises(lite.ToolInputError):
        lite.run_actor("tok", "someone-else~actor", {}, 0.5, session=FakeSession([]))
    with pytest.raises(lite.ToolInputError, match="token"):
        lite.run_actor("", "json-repair", {}, 0.5, session=FakeSession([]))


def test_non_json_and_non_list():
    with pytest.raises(lite.ToolInputError):
        lite.run_actor("t", "json-repair", {}, 0.5, session=FakeSession([FakeResp(200, ValueError())]))
    with pytest.raises(lite.ToolInputError):
        lite.run_actor("t", "json-repair", {}, 0.5, session=FakeSession([FakeResp(200, {"x": 1})]))


def test_input_validation():
    assert lite.clamp_cost("abc") == 0.5 and lite.clamp_cost(99) == 5.0 and lite.clamp_cost(0) == 0.01
    with pytest.raises(lite.ToolInputError):
        lite.clean_urls("ftp://x.com/a.pdf", "u")
    with pytest.raises(lite.ToolInputError):
        lite.clean_urls("\n".join(f"https://x.com/{i}" for i in range(21)), "u")
    with pytest.raises(lite.ToolInputError):
        lite.clean_text("x" * 200_001, "t")
    assert lite.clean_urls("https://a.com/x.pdf, https://b.com/y.pdf", "u") == ["https://a.com/x.pdf", "https://b.com/y.pdf"]


def _tool(name):
    return importlib.import_module(f"tools.{name}")


def test_build_inputs():
    assert _tool("verify_emails").build_input({"emails": "a@b.com, c@d.com"})["emailsText"] == "a@b.com\nc@d.com"
    with pytest.raises(lite.ToolInputError):
        _tool("verify_emails").build_input({"emails": "\n".join(f"a{i}@b.com" for i in range(1001))})
    assert _tool("pdf_tables").build_input({"pdf_urls": "https://x.com/a.pdf", "pages": "1-3,5"})["pages"] == "1-3,5"
    with pytest.raises(lite.ToolInputError):
        _tool("pdf_tables").build_input({"pdf_urls": "https://x.com/a.pdf", "pages": "1; rm -rf"})
    assert _tool("chunk_markdown").build_input({"markdown": "# a", "max_chars": 99999})["maxChars"] == 8000
    assert _tool("doc_to_markdown").build_input({"file_urls": "https://x.com/a.pdf"})["fileUrls"] == [{"url": "https://x.com/a.pdf"}]
    assert _tool("repair_json").build_input({"json_text": "{a:1}"}) == {"jsonText": "{a:1}"}
