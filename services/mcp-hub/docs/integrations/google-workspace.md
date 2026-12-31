# Google Workspace (Gmail, Calendar, Drive, Maps)

One Google Cloud project and OAuth 2.0 Client can cover Gmail, Calendar, Drive, and Maps.

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a project (e.g. `homelab-mcp`).
2. Enable APIs:
   - **Gmail API**
   - **Google Calendar API**
   - **Google Drive API**
   - **Places API / Routes API** (for Maps)
3. Configure **OAuth consent screen** (*External*, add your Google account as a test user).
4. Create **Credentials → OAuth client ID → Web application**:
   - **Authorized redirect URIs:**
     - `https://ai.<domain>/api/mcp/gmail/oauth/callback`
     - `https://ai.<domain>/api/mcp/gcal/oauth/callback`
     - `https://ai.<domain>/api/mcp/gdrive/oauth/callback`
5. Recommended scopes (least privilege):
   - Gmail: `https://www.googleapis.com/auth/gmail.readonly`, `https://www.googleapis.com/auth/gmail.compose` *(drafts only—no auto-send)*
   - Calendar: `https://www.googleapis.com/auth/calendar.readonly`
   - Drive: `https://www.googleapis.com/auth/drive.readonly`
6. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `GOOGLE_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/google_oauth_client_secret` (`0600`)
