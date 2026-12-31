# Microsoft Graph (Outlook & Teams)

One Entra ID (Azure AD) App Registration covers both Outlook and Microsoft Teams.

1. Go to [Microsoft Entra admin center](https://entra.microsoft.com/) → **App registrations → New registration**.
2. Set **Redirect URI** (Web):
   - `https://ai.<domain>/api/mcp/outlook/oauth/callback`
   - `https://ai.<domain>/api/mcp/teams/oauth/callback`
3. Under **API permissions → Add a permission → Microsoft Graph → Delegated permissions**:
   - Outlook: `Mail.Read`, `Mail.ReadWrite` *(drafts only—no send)*, `Calendars.Read`
   - Teams: `Chat.Read`, `ChannelMessage.Read.All`
4. Create a **Client secret** under *Certificates & secrets*.
5. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `MS_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/ms_oauth_client_secret` (`0600`)
