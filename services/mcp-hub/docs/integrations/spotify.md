# Spotify App (OAuth)

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) → **Create app**.
2. Set **Redirect URI:**
   - `https://ai.<domain>/api/mcp/spotify/oauth/callback`
3. Recommended scopes:
   - `user-read-playback-state`, `user-modify-playback-state`, `user-read-currently-playing`, `playlist-read-private`, `playlist-modify-private`
4. Copy **Client ID** and **Client Secret**.
5. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `SPOTIFY_OAUTH_CLIENT_ID` in root `.env`
   - **Client Secret** → `volumes/secrets/spotify_oauth_client_secret` (`0600`)
