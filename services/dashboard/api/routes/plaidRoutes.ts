import express, { Request, Response } from 'express';
import fs from 'fs';
import path from 'path';
import { requireAuth } from '../middleware/authMiddleware';

const router = express.Router();

interface StoredPlaidItem {
    item_id: string;
    institution: string;
    access_token: string;
    added_at: string;
}

function getTokensPath(): string {
    return path.join(process.env.DATA_DIR || '/app/api/data', 'plaid_tokens.json');
}

function readAllTokens(): Record<string, StoredPlaidItem[]> {
    const p = getTokensPath();
    if (!fs.existsSync(p)) return {};
    try {
        const parsed = JSON.parse(fs.readFileSync(p, 'utf8'));
        return parsed && typeof parsed === 'object' ? parsed : {};
    } catch {
        return {};
    }
}

function writeAllTokens(data: Record<string, StoredPlaidItem[]>): void {
    const p = getTokensPath();
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, JSON.stringify(data, null, 2) + '\n', { mode: 0o600 });
    try {
        fs.chmodSync(p, 0o600);
    } catch {
        // ignore if unsupported
    }
}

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
        const data = (await resp.json()) as { access_token?: string; item_id?: string };
        if (resp.ok && data.access_token && data.item_id) {
            const username = req.user?.username || 'homelab-user';
            const institution =
                typeof req.body?.institution === 'string' && req.body.institution.trim()
                    ? req.body.institution.trim()
                    : 'Linked Account';
            const all = readAllTokens();
            const list = Array.isArray(all[username]) ? all[username] : [];
            const filtered = list.filter((item) => item.item_id !== data.item_id);
            filtered.push({
                item_id: data.item_id,
                institution,
                access_token: data.access_token,
                added_at: new Date().toISOString(),
            });
            all[username] = filtered;
            writeAllTokens(all);
        }
        return res.status(resp.status).json(data);
    } catch (err) {
        return res.status(502).json({ error: String(err) });
    }
});

/**
 * @openapi
 * /api/plaid/items:
 *   get:
 *     x-mcp-exclude: true
 *     summary: List the current user's linked Plaid institutions (tokens omitted)
 *     tags: [Plaid]
 *     responses:
 *       200:
 *         description: Linked institutions
 */
router.get('/plaid/items', requireAuth(), (req: Request, res: Response) => {
    const username = req.user?.username || 'homelab-user';
    const all = readAllTokens();
    const list = Array.isArray(all[username]) ? all[username] : [];
    return res.json({
        items: list.map(({ item_id, institution, added_at }) => ({ item_id, institution, added_at })),
    });
});

/**
 * @openapi
 * /api/plaid/items/{itemId}:
 *   delete:
 *     x-mcp-exclude: true
 *     summary: Remove a linked Plaid institution for the current user
 *     tags: [Plaid]
 *     responses:
 *       200:
 *         description: Removed
 */
router.delete('/plaid/items/:itemId', requireAuth(), (req: Request, res: Response) => {
    const username = req.user?.username || 'homelab-user';
    const itemId = req.params.itemId;
    const all = readAllTokens();
    const list = Array.isArray(all[username]) ? all[username] : [];
    all[username] = list.filter((item) => item.item_id !== itemId);
    writeAllTokens(all);
    return res.json({ removed: itemId });
});

export default router;
