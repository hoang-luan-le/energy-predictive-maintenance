"""Bounded release downloads; credentials stay on GitHub API requests only."""

import json
import re
import urllib.request
from urllib.parse import quote, unquote, urlsplit


def download_release(url, limit, token=""):
    """Resolve private GitHub browser URLs through the release-assets API.

    Unredirected headers deliberately keep the bearer token off signed asset
    storage redirects. Public downloads retain their existing behavior.
    """
    token = token.strip()
    request = url
    if token:
        parsed = urlsplit(url)
        match = re.fullmatch(r"/([^/]+)/([^/]+)/releases/download/([^/]+)/([^/]+)", parsed.path)
        if (parsed.scheme != "https" or parsed.netloc != "github.com"
                or parsed.query or parsed.fragment or not match):
            raise ValueError("Authenticated downloads require a github.com release asset URL")
        owner, repo, tag, filename = [quote(unquote(value), safe="") for value in match.groups()]
        base = f"https://api.github.com/repos/{owner}/{repo}/releases"

        def api_request(endpoint, accept):
            req = urllib.request.Request(endpoint, headers={"Accept": accept})
            req.add_unredirected_header("Authorization", "Bearer " + token)
            return req

        metadata_limit = 2 * 1024 * 1024
        with urllib.request.urlopen(api_request(base + "/tags/" + tag,
                                               "application/vnd.github+json"), timeout=60) as response:
            metadata = response.read(metadata_limit + 1)
        if len(metadata) > metadata_limit:
            raise ValueError("Release metadata exceeds size limit")
        assets = json.loads(metadata).get("assets", [])
        selected = next((asset for asset in assets if asset.get("name") == unquote(filename)), None)
        if selected is None or type(selected.get("id")) is not int:
            raise ValueError("Requested asset was not found in the configured GitHub release")
        # Construct the API URL ourselves; never send credentials to a metadata URL.
        request = api_request(base + "/assets/" + str(selected["id"]), "application/octet-stream")
    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read(limit + 1)
    return content
