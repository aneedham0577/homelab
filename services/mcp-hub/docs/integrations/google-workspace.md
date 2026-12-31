# Google Workspace (Gmail, Drive, Maps)

One Google Cloud project and OAuth 2.0 Client covers Gmail, Drive, and Maps via Google's official remote MCP server (`https://workspacemcp.googleapis.com/mcp/v1`).

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a project (e.g. `homelab-mcp`).
2. Enable APIs:
   - **Workspace MCP API** (for Gmail + Drive)
   - **Maps Experience agent tools** (for Maps)
3. Configure **OAuth consent screen** (*External*, add your Google account as a test user).
4. Create **Credentials → OAuth client ID → Web application**:
   - **Authorized redirect URI:** `https://ai.<domain>/api/mcp/google-workspace/oauth/callback`
5. Set scopes under **Google Auth Platform** (or **OAuth consent screen**) → **Data Access** → **Add or Remove Scopes**:
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `https://www.googleapis.com/auth/gmail.compose` *(drafts only—no auto-send)*
   - `https://www.googleapis.com/auth/drive.readonly`
   - `https://www.googleapis.com/auth/maps-platform.mapstools` *(for Google Maps MCP)*
6. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `GOOGLE_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/google_oauth_client_secret` (`0600`)
