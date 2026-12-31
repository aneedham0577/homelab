import { Request, Response, NextFunction } from 'express';

export interface AuthenticatedUser {
    id: number;
    username: string;
    groups: string[];
    roles: string[];
    email: string | null;
    is_sso_user: boolean;
    [key: string]: unknown;
}

declare module 'express-session' {
    interface SessionData {
        userId: number;
        user: AuthenticatedUser;
        oidc_code_verifier?: string;
        oidc_state?: string;
        oidc_id_token?: string;
    }
}

declare module 'express-serve-static-core' {
    interface Request {
        user?: AuthenticatedUser;
    }
}

async function resolveBearerUser(token: string): Promise<AuthenticatedUser | null> {
    const authHost = process.env.AUTHENTIK_SERVICE_NAME && process.env.HOMELAB_HOSTNAME
        ? `https://${process.env.AUTHENTIK_SERVICE_NAME}.${process.env.HOMELAB_HOSTNAME}`
        : null;
    if (!authHost) return null;

    try {
        const resp = await fetch(`${authHost}/application/o/userinfo/`, {
            headers: { Authorization: `Bearer ${token}` },
        });
        if (!resp.ok) {
            console.warn(`[auth] Authentik userinfo returned ${resp.status}`);
            return null;
        }
        const profile = (await resp.json()) as {
            preferred_username?: string;
            sub?: string;
            email?: string;
            groups?: string[];
            roles?: string[];
        };
        const username = profile.preferred_username || profile.sub;
        if (!username) return null;
        const groups = Array.isArray(profile.groups) ? profile.groups : [];
        const roles = Array.isArray(profile.roles) ? [...profile.roles] : [];
        if (groups.includes('homelab-admins') && !roles.includes('homelab-admin')) {
            roles.push('homelab-admin');
        }
        return {
            id: 1,
            username,
            groups,
            roles,
            email: profile.email ?? null,
            is_sso_user: true,
        };
    } catch (err) {
        console.warn('[auth] Authentik userinfo fetch failed:', err);
        return null;
    }
}

// Authentication middleware (supports session cookies and Authentik Bearer tokens)
export const requireAuth = (requiredRole: string | null = null) => {
    return async (req: Request, res: Response, next: NextFunction) => {
        let user: AuthenticatedUser | undefined;

        if (req.session.userId && req.session.user) {
            user = req.session.user;
        } else {
            const authHeader = req.get('Authorization') || '';
            const bearer = authHeader.startsWith('Bearer ')
                ? authHeader.slice('Bearer '.length).trim()
                : '';
            if (bearer) {
                user = (await resolveBearerUser(bearer)) ?? undefined;
            }
        }

        if (!user) {
            const hasAuth = Boolean(req.get('Authorization'));
            console.warn(`[auth] 401 on ${req.method} ${req.path} (hasAuthHeader=${hasAuth})`);
            return res.status(401).json({ error: 'Authentication required' });
        }

        const roles = user.roles || [];
        const hasAdmin = roles.includes('homelab-admin');

        if (requiredRole && !hasAdmin && !roles.includes(requiredRole)) {
            console.warn(`[auth] 403 on ${req.method} ${req.path} (user=${user.username}, required=${requiredRole}, roles=${JSON.stringify(roles)})`);
            return res.status(403).json({ error: 'Insufficient permissions' });
        }

        req.user = user;
        if (!req.session.userId) {
            req.session.userId = user.id || 1;
            req.session.user = user;
        }
        next();
    };
};
