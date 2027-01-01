import express, { Request, Response } from 'express';
import SystemController from '../controllers/systemController';
import UserSettings from '../models/UserSettings';
import { requireAuth } from '../middleware/authMiddleware';
import { sendSuccess, sendError } from '../utils/response';

import { getErrorMessage } from '../utils/errors';

const router = express.Router();
const systemController = new SystemController();
const userSettings = new UserSettings();

/**
 * @openapi
 * tags:
 *   name: System
 *   description: System health, settings, and host package management
 */

// Health check (no auth required)
/**
 * @openapi
 * /api/health:
 *   get:
 *     summary: Verify api status and active health check
 *     tags: [System]
 *     responses:
 *       200:
 *         description: OK
 */
router.get('/health', (req: Request, res: Response) => systemController.healthCheck(req, res));

// Server settings endpoints
/**
 * @openapi
 * /api/settings:
 *   get:
 *     summary: Get dashboard preference settings
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Dashboard settings payload
 *       401:
 *         description: Unauthorized
 *   put:
 *     summary: Update global dashboard settings (Admin Only)
 *     description: Call GET /api/settings first to inspect the current keys and value formats.
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *     responses:
 *       200:
 *         description: Settings updated
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/settings', requireAuth(), (req: Request, res: Response) => systemController.getSettings(req, res));
router.put('/settings', requireAuth('dashboard-settings-user'), (req: Request, res: Response) => systemController.updateSettings(req, res));

// Release & Version endpoints
/**
 * @openapi
 * /api/system/version:
 *   get:
 *     summary: Get current homelab/dashboard version info
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Version info payload
 *       401:
 *         description: Unauthorized
 */
router.get('/system/version', requireAuth(), (req: Request, res: Response) => systemController.getVersionInfo(req, res));

/**
 * @openapi
 * /api/system/version-check:
 *   post:
 *     summary: Check for newer homelab/dashboard releases
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Release check result
 *       401:
 *         description: Unauthorized
 */
router.post('/system/version-check', requireAuth('dashboard-settings-user'), (req: Request, res: Response) => systemController.checkReleaseInfo(req, res));

// User settings endpoints (per-user key-value store)
/**
 * @openapi
 * /api/user-settings:
 *   get:
 *     summary: Retrieve current user preferences
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Preference store values
 *       401:
 *         description: Unauthorized
 *   put:
 *     summary: Save user preferences
 *     description: Call GET /api/user-settings first to inspect the current keys and value formats.
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     requestBody:
 *       required: true
 *       content:
 *         application/json:
 *           schema:
 *             type: object
 *     responses:
 *       200:
 *         description: Updated preferences payload
 *       401:
 *         description: Unauthorized
 */
router.get('/user-settings', requireAuth(), (req: Request, res: Response) => {
    try {
        const userId = req.user?.id;
        if (!userId) {
            return sendError(res, 401, 'Unauthorized');
        }
        const settings = userSettings.get(userId);
        return sendSuccess(res, { settings, defaults: userSettings.getDefaults() });
    } catch (error: unknown) {
        return sendError(res, 500, 'Failed to load user settings', getErrorMessage(error));
    }
});

router.put('/user-settings', requireAuth(), (req: Request, res: Response) => {
    try {
        const userId = req.user?.id;
        if (!userId) {
            return sendError(res, 401, 'Unauthorized');
        }
        const body = { ...(req.body || {}) } as Record<string, unknown>;
        // Only allow known dashboard page ids as default home.
        const allowedHomes = new Set([
            'home',
            'system',
            'devices',
            'chat',
            'wordgames',
            'packages',
            'files',
            'users',
            'secrets',
            'settings',
            'profile',
        ]);
        if (
            body.defaultHomePage !== undefined &&
            (typeof body.defaultHomePage !== 'string' || !allowedHomes.has(body.defaultHomePage))
        ) {
            body.defaultHomePage = 'home';
        }
        const updated = userSettings.setAll(userId, body);
        return sendSuccess(res, { settings: updated });
    } catch (error: unknown) {
        return sendError(res, 500, 'Failed to save user settings', getErrorMessage(error));
    }
});

/** Atomically prepend one id to homeRecentIds (avoids multi-tab PUT races). */
/**
 * @openapi
 * /api/user-settings/recent:
 *   post:
 *     x-mcp-exclude: true
 *     summary: Record a recently visited dashboard link for the current user
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Updated recents
 *       401:
 *         description: Unauthorized
 */
router.post('/user-settings/recent', requireAuth(), (req: Request, res: Response) => {
    try {
        const userId = req.user?.id;
        if (!userId) {
            return sendError(res, 401, 'Unauthorized');
        }
        const id = typeof req.body?.id === 'string' ? req.body.id.trim() : '';
        if (!id || id.length > 200) {
            return sendError(res, 400, 'Invalid recent id');
        }
        const homeRecentIds = userSettings.prependRecent(userId, id, 8);
        return sendSuccess(res, { homeRecentIds });
    } catch (error: unknown) {
        return sendError(res, 500, 'Failed to record recent', getErrorMessage(error));
    }
});

// System information endpoints
/**
 * @openapi
 * /api/system:
 *   get:
 *     summary: Get host system specs and metrics
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: System metrics JSON payload
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/system', requireAuth('dashboard-system-user'), (req: Request, res: Response) => systemController.getSystemInfo(req, res));

/**
 * @openapi
 * /api/packages:
 *   get:
 *     summary: Get lists of installed packages and pending updates
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Packages object list
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/packages', requireAuth('dashboard-packages-user'), (req: Request, res: Response) => systemController.getPackages(req, res));

/**
 * @openapi
 * /api/packages/summary:
 *   get:
 *     summary: Pending package update count (cached, for Home glance)
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: updatesAvailable count
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/packages/summary', requireAuth('dashboard-packages-user'), (req: Request, res: Response) =>
    systemController.getPackageUpdatesSummary(req, res)
);

/**
 * @openapi
 * /api/gatus/summary:
 *   get:
 *     summary: Gatus endpoint up/down counts for Home glance
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: up/down/total
 *       401:
 *         description: Unauthorized
 *       502:
 *         description: Gatus unreachable
 */
router.get('/gatus/summary', requireAuth(), (req: Request, res: Response) =>
    systemController.getGatusSummary(req, res)
);

/**
 * @openapi
 * /api/gatus/statuses:
 *   get:
 *     summary: Full Gatus endpoint health statuses (read-only)
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: List of Gatus endpoint statuses
 *       401:
 *         description: Unauthorized
 *       502:
 *         description: Gatus unreachable
 */
router.get('/gatus/statuses', requireAuth(), (req: Request, res: Response) =>
    systemController.getGatusStatuses(req, res)
);

/**
 * @openapi
 * /api/packages/sync:
 *   post:
 *     summary: Sync pacman package databases on the host
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Databases synced; returns refreshed package list
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.post('/packages/sync', requireAuth('dashboard-packages-user'), (req: Request, res: Response) => systemController.syncPackages(req, res));

/**
 * @openapi
 * /api/system/rustdesk-config:
 *   get:
 *     x-mcp-exclude: true
 *     summary: Get RustDesk configuration details
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: RustDesk settings
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/system/rustdesk-config', requireAuth('dashboard-system-user'), (req: Request, res: Response) => systemController.getRustDeskConfig(req, res));

/**
 * @openapi
 * /api/system/updates/check:
 *   get:
 *     summary: Trigger manual update check of host OS packages
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Success flag
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/system/updates/check', requireAuth('dashboard-system-user'), (req: Request, res: Response) => systemController.checkUpdates(req, res));

/**
 * @openapi
 * /api/system/secrets:
 *   get:
 *     x-mcp-exclude: true
 *     summary: List secret files and their values from SECRETS_DIR (Admin Only)
 *     tags: [System]
 *     security:
 *       - cookieAuth: []
 *     responses:
 *       200:
 *         description: Map/list of secrets including their values
 *       401:
 *         description: Unauthorized
 *       403:
 *         description: Forbidden
 */
router.get('/system/secrets', requireAuth('dashboard-secrets-user'), (req: Request, res: Response) => systemController.getSecrets(req, res));

export default router;
