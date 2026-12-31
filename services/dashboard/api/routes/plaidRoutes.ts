import express, { Request, Response } from 'express';
import fs from 'fs';
import { requireAuth } from '../middleware/authMiddleware';

const router = express.Router();

function getPlaidConfig() {
    const clientId = (process.env.PLAID_CLIENT_ID || '').trim();
    const secretPath = `${process.env.SECRETS_DIR || '/app/secrets'}/plaid_secret`;
    const secret = fs.existsSync(secretPath) ? fs.readFileSync(secretPath, 'utf8').trim() : '';
    const env = (process.env.PLAID_ENV || 'production').toLowerCase();
    const baseUrl = env === 'sandbox' ? 'https://sandbox.plaid.com' : 'https://production.plaid.com';
    return { clientId, secret, baseUrl };
}

/**
 * @openapi
 * /api/plaid/link-token:
 *   post:
 *     x-mcp-exclude: true
 *     summary: Create a Plaid Link token for connecting a bank or brokerage account
 *     tags: [Plaid]
 *     responses:
 *       200:
 *         description: Link token payload
 */
router.post('/plaid/link-token', requireAuth(), async (req: Request, res: Response) => {
    const { clientId, secret, baseUrl } = getPlaidConfig();
    if (!clientId || !secret) {
        return res.status(503).json({ error: 'Plaid credentials are not configured on the server.' });
    }
    const hostname = process.env.DASHBOARD_SERVICE_NAME && process.env.HOMELAB_HOSTNAME
        ? `https://${process.env.DASHBOARD_SERVICE_NAME}.${process.env.HOMELAB_HOSTNAME}/plaid`
        : undefined;
    const payload: Record<string, unknown> = {
        client_id: clientId,
        secret,
        client_name: 'Homelab Dashboard',
        user: { client_user_id: req.user?.username || 'homelab-user' },
        products: ['transactions', 'investments'],
        country_codes: ['US'],
        language: 'en',
    };
    if (hostname) {
        payload.redirect_uri = hostname;
    }
    try {
        const resp = await fetch(`${baseUrl}/link/token/create`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await resp.json();
        return res.status(resp.status).json(data);
    } catch (err) {
        return res.status(502).json({ error: String(err) });
    }
});

/**
 * @openapi
 * /api/plaid/exchange:
 *   post:
 *     x-mcp-exclude: true
 *     summary: Exchange a Plaid public_token for a permanent access_token
 *     tags: [Plaid]
 *     responses:
 *       200:
 *         description: Access token payload
 */
router.post('/plaid/exchange', requireAuth(), async (req: Request, res: Response) => {
    const { clientId, secret, baseUrl } = getPlaidConfig();
    const publicToken = typeof req.body?.public_token === 'string' ? req.body.public_token : '';
    if (!clientId || !secret) {
        return res.status(503).json({ error: 'Plaid credentials are not configured on the server.' });
    }
    if (!publicToken) {
        return res.status(400).json({ error: 'public_token is required.' });
    }
    try {
        const resp = await fetch(`${baseUrl}/item/public_token/exchange`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_id: clientId, secret, public_token: publicToken }),
        });
        const data = await resp.json();
        return res.status(resp.status).json(data);
    } catch (err) {
        return res.status(502).json({ error: String(err) });
    }
});

export default router;
