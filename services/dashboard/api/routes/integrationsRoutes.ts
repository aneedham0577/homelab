import express, { Request, Response } from 'express';
import fs from 'fs';
import path from 'path';
import { requireAuth } from '../middleware/authMiddleware';

const router = express.Router();

const ALLOWED_KEYS = [
    'immich_api_key',
    'nextcloud_username',
    'nextcloud_app_password',
    'canvas_base_url',
    'canvas_session_cookie',
    'dockhand_api_token',
    'gotify_client_token',
    'pihole_admin_password',
] as const;

type IntegrationKey = (typeof ALLOWED_KEYS)[number];
type UserIntegrations = Partial<Record<IntegrationKey, string>>;

function getStorePath(): string {
    return path.join(process.env.DATA_DIR || '/app/api/data', 'user_integrations.json');
}

function readAll(): Record<string, UserIntegrations> {
    const p = getStorePath();
    if (!fs.existsSync(p)) return {};
    try {
        const parsed = JSON.parse(fs.readFileSync(p, 'utf8'));
        return parsed && typeof parsed === 'object' ? parsed : {};
    } catch {
        return {};
    }
}

function writeAll(data: Record<string, UserIntegrations>): void {
    const p = getStorePath();
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, JSON.stringify(data, null, 2) + '\n', { mode: 0o600 });
    try {
        fs.chmodSync(p, 0o600);
    } catch {
        // ignore if unsupported
    }
}

/**
 * @openapi
 * /api/integrations:
 *   get:
 *     x-mcp-exclude: true
 *     summary: Return masked status for the current user's MCP integration credentials
 *     tags: [Integrations]
 *     responses:
 *       200:
 *         description: Key presence map
 */
router.get('/integrations', requireAuth(), (req: Request, res: Response) => {
    const username = req.user?.username || 'homelab-user';
    const current = readAll()[username] || {};
    const status: Record<string, boolean> = {};
    for (const key of ALLOWED_KEYS) {
        status[key] = Boolean(current[key]?.trim());
    }
    return res.json({ username, configured: status });
});

/**
 * @openapi
 * /api/integrations:
 *   put:
 *     x-mcp-exclude: true
 *     summary: Update one or more MCP integration credentials for the current user (blank value clears, omitted leaves unchanged)
 *     tags: [Integrations]
 *     responses:
 *       200:
 *         description: Updated status
 */
router.put('/integrations', requireAuth(), (req: Request, res: Response) => {
    const username = req.user?.username || 'homelab-user';
    const body = (req.body && typeof req.body === 'object' ? req.body : {}) as Record<string, unknown>;
    const all = readAll();
    const current: UserIntegrations = { ...(all[username] || {}) };
    for (const key of ALLOWED_KEYS) {
        if (!(key in body)) continue;
        const val = typeof body[key] === 'string' ? (body[key] as string).trim() : '';
        if (val) {
            current[key] = val;
        } else {
            delete current[key];
        }
    }
    all[username] = current;
    writeAll(all);
    const status: Record<string, boolean> = {};
    for (const key of ALLOWED_KEYS) {
        status[key] = Boolean(current[key]?.trim());
    }
    return res.json({ username, configured: status });
});

/**
 * @openapi
 * /api/integrations/resolve:
 *   get:
 *     x-mcp-exclude: true
 *     summary: Resolve raw MCP integration credentials for the authenticated user (used internally by mcp-hub)
 *     tags: [Integrations]
 *     responses:
 *       200:
 *         description: Resolved user credentials
 */
router.get('/integrations/resolve', requireAuth(), (req: Request, res: Response) => {
    const username = req.user?.username || 'homelab-user';
    const current = readAll()[username] || {};
    return res.json({ username, credentials: current });
});

export default router;
