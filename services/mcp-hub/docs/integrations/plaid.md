# Plaid (Wells Fargo & Vanguard — Read-Only)

Uses Plaid's free **Trial** plan (no time limit, up to 10 Production Items) so bank credentials never touch the homelab.

1. Create an account at [dashboard.plaid.com](https://dashboard.plaid.com/) and stay on the **free Trial** plan (do not upgrade to Pay As You Go).
2. Under **Financial Management**, enable these 4 products:
   - **Balance**
   - **Transactions**
   - **Recurring Transactions**
   - **Investments**
3. Under **Developers → API → Allowed redirect URIs**, add:
   ```text
   https://dashboard.<domain>/plaid
   ```
4. Run `./setup.py --service mcp-hub` to store app-level credentials:
   - **Client ID** → `PLAID_CLIENT_ID` in root `.env`
   - **Production Secret** → `volumes/secrets/plaid_secret` (`0600`)
5. Open **`https://dashboard.<domain>/plaid`**, click **Connect Bank / Brokerage** to link Wells Fargo and Vanguard, and paste the returned `access_token` values into LibreChat's **`finance`** MCP server settings (`customUserVars`):
   - **Plaid Wells Fargo Access Token**
   - **Plaid Vanguard Access Token**
6. Venmo note: Venmo has no public API; use **Gmail** receipt parsing and/or bank-side transactions in Plaid.
