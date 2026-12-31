# Slack App (OAuth)

1. Go to [Slack API Apps](https://api.slack.com/apps) → **Create New App → From scratch**.
2. Under **OAuth & Permissions**:
   - **Redirect URL:** `https://ai.<domain>/api/mcp/slack/oauth/callback`
   - **User Token Scopes (Read-only first):** `channels:read`, `channels:history`, `groups:read`, `groups:history`, `im:read`, `im:history`, `search:read`, `users:read`
3. Copy **Client ID** and **Client Secret** from *Basic Information*.
4. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `SLACK_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/slack_oauth_client_secret` (`0600`)
