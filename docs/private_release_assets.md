# Private release assets

Keep the repository and its release private. Streamlit's GitHub source-control
authorization permits cloning; runtime asset downloads need their own credential.

1. In GitHub Settings → Developer settings → Personal access tokens → Fine-grained
   tokens, create an expiring token owned by `luanhoangle05`. Select only
   `energy-predictive-maintenance`, with repository **Contents: Read-only**.
   No write permission is needed. Set a reminder to rotate it before expiration.
2. Publish the authenticated-download code before restarting either service.
3. Add this top-level entry in Streamlit Secrets, replacing the placeholder there:

   ```toml
   RELEASE_DOWNLOAD_TOKEN = "YOUR_TOKEN"
   ```

4. In Render's environment settings, add `RELEASE_DOWNLOAD_TOKEN` with the token
   as the value (no surrounding quotes). Save and redeploy the updated code.
5. Keep `DEMO_SOURCE_URL`, `MODEL_URL`, and both SHA-256 values unchanged. The
   downloader resolves the existing release URLs through GitHub's API.
6. Reboot Streamlit, check Render `/ready`, and run **Try demo fleet**.

Enter credentials only in the hosting secret settings, never in chat, Git,
URLs, screenshots, or committed `.env` files. Separate read-only tokens per
service can be used for independent rotation. Tokens are sent only to the
GitHub API and stripped on asset-storage redirects. Checksums and download
size limits remain enforced before data parsing or model loading.

An expired/revoked token or missing repository permission stops downloads.
Restore the secret and reboot; model refitting is unnecessary.

This protects the source and release downloads. It does not change who can
visit the dashboard or API; application access controls are a separate setting.

Reference: [GitHub release asset permissions and downloads](https://docs.github.com/en/rest/releases/assets#get-a-release-asset).
