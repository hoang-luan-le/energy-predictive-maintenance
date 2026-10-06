"""Private asset downloads without live credentials or network calls."""
import io
import json
import urllib.request
from unittest.mock import patch

import pytest

from src.release_download import download_release

URL = "https://github.com/owner/repo/releases/download/v1/train_FD001.txt"


def test_private_asset_lookup_and_redirect_strip_credentials():
    metadata = json.dumps({"assets": [{"name": "train_FD001.txt", "id": 123,
                                      "url": "https://untrusted.example/asset"}]}).encode()
    with patch("src.release_download.urllib.request.urlopen",
               side_effect=[io.BytesIO(metadata), io.BytesIO(b"exact bytes")]) as opened:
        assert download_release(URL, 100, "test-token") == b"exact bytes"
    lookup, asset = [call.args[0] for call in opened.call_args_list]
    assert lookup.full_url == "https://api.github.com/repos/owner/repo/releases/tags/v1"
    assert asset.full_url == "https://api.github.com/repos/owner/repo/releases/assets/123"
    assert asset.get_header("Accept") == "application/octet-stream"
    for request in [lookup, asset]:
        assert request.get_header("Authorization") == "Bearer test-token"
        redirected = urllib.request.HTTPRedirectHandler().redirect_request(
            request, None, 302, "Found", {}, "https://release-assets.githubusercontent.com/signed")
        assert redirected.get_header("Authorization") is None


@pytest.mark.parametrize("url", ["https://example.com/file", URL.replace("github.com", "github.com.evil"),
                                URL.replace("https:", "http:"), URL + "?token=bad"])
def test_token_is_never_sent_to_other_urls(url):
    with patch("src.release_download.urllib.request.urlopen") as opened:
        with pytest.raises(ValueError, match="github.com release"):
            download_release(url, 100, "test-token")
        opened.assert_not_called()


def test_missing_asset_stops_before_download():
    with patch("src.release_download.urllib.request.urlopen", return_value=io.BytesIO(b'{"assets": []}')) as opened:
        with pytest.raises(ValueError, match="not found"):
            download_release(URL, 100, "test-token")
        assert opened.call_count == 1


def test_public_download_is_unchanged_and_bounded():
    with patch("src.release_download.urllib.request.urlopen", return_value=io.BytesIO(b"123456")) as opened:
        assert download_release(URL, 3) == b"1234"
        opened.assert_called_once_with(URL, timeout=60)


def test_model_forwards_token_and_checks_bytes(tmp_path):
    import hashlib
    from src.api.render_start import prepare_model
    destination = tmp_path / "model"
    data = b"model bytes"
    env = {"MODEL_URL": URL, "MODEL_PATH": str(destination),
           "MODEL_SHA256": hashlib.sha256(data).hexdigest(), "RELEASE_DOWNLOAD_TOKEN": "test-token"}
    with patch("src.api.render_start.download_release", return_value=data) as download:
        prepare_model(env)
    assert download.call_args.args[2] == "test-token"
    assert destination.read_bytes() == data


def test_demo_forwards_token_and_checks_bytes(monkeypatch):
    import hashlib
    from app.ui.demo import download_demo_source
    monkeypatch.setenv("RELEASE_DOWNLOAD_TOKEN", "test-token")
    download_demo_source.cache_clear()
    try:
        with patch("app.ui.demo.download_release", return_value=b"demo") as download:
            assert download_demo_source(URL, hashlib.sha256(b"demo").hexdigest()) == b"demo"
        assert download.call_args.args[2] == "test-token"
    finally:
        download_demo_source.cache_clear()
