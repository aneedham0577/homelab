# GitHub App (Official GitHub MCP)

LibreChat connects directly to GitHub's official remote MCP server (`https://api.githubcopilot.com/mcp/`) using per-user OAuth.

1. Create a GitHub App (*GitHub → Settings → Developer settings → GitHub Apps → New GitHub App*):
   - **Homepage URL:** `https://ai.<domain>`
   - **Callback / Redirect URI:** `https://ai.<domain>/api/mcp/github/oauth/callback`
   - **Expire user authorization tokens:** Checked
   - **Request user authorization (OAuth) during installation:** Checked
   - **Webhook → Active:** Unchecked
   - **Repository permissions (Read-only):** `Metadata`, `Contents`, `Issues`, `Pull requests`, `Actions`
2. **Install the App** on your account (required for private repos): *App settings → Install App → All repositories* or selected repos.
3. Run `./setup.py --service librechat` to store:
   - **Client ID** → `GITHUB_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/github_oauth_client_secret` (`0600`)
4. Inside LibreChat, click **`github` → Authenticate / Connect**.
