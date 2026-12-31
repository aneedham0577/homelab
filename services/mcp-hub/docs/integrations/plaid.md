# Plaid (Wells Fargo & Vanguard — Read-Only)

Uses Plaid's free **Trial / Limited Production** tier so bank credentials never touch the homelab.

1. Create an account at [dashboard.plaid.com](https://dashboard.plaid.com/) and request **Limited Production** (free for personal use).
2. Enable products:
   - **Transactions** (Wells Fargo checking/credit)
   - **Investments** (Vanguard holdings & transactions)
3. Run `./setup.py --service mcp-hub` to store:
   - **Client ID** → `PLAID_CLIENT_ID` in root `.env`
   - **Production Secret** → `volumes/secrets/plaid_secret` (`0600`)
4. Run a one-time **Plaid Link** flow in your browser to link Wells Fargo and Vanguard, then re-run `./setup.py --service mcp-hub` to store:
   - **Wells Fargo `access_token`** → `volumes/secrets/plaid_wells_fargo_token` (`0600`)
   - **Vanguard `access_token`** → `volumes/secrets/plaid_vanguard_token` (`0600`)
5. Venmo note: Venmo has no public API; use **Gmail** receipt parsing and/or bank-side transactions in Plaid.
