import React, { useCallback, useEffect, useState } from 'react';
import {
    Alert,
    Box,
    Button,
    Card,
    CardContent,
    Chip,
    Divider,
    Stack,
    TextField,
    Typography,
} from '@mui/material';
import { ContentCopy as CopyIcon, DeleteOutline as ClearIcon, Save as SaveIcon } from '@mui/icons-material';
import { tryApiCall } from '../utils/api';
import { useConfig } from '../contexts/useConfig';

const FIELDS: Array<{ key: string; label: string; helper: string; secret?: boolean }> = [
    { key: 'immich_api_key', label: 'Immich API Key', helper: 'Immich → Account Settings → API Keys', secret: true },
    { key: 'nextcloud_username', label: 'Nextcloud Username', helper: 'Your Nextcloud username' },
    { key: 'nextcloud_app_password', label: 'Nextcloud App Password', helper: 'Nextcloud → Settings → Security → App passwords', secret: true },
    { key: 'canvas_base_url', label: 'Canvas Base URL', helper: 'e.g. https://canvas.example.edu' },
    { key: 'canvas_session_cookie', label: 'Canvas Session Cookie', helper: 'Session cookie from browser DevTools', secret: true },
    { key: 'dockhand_api_token', label: 'Dockhand API Token', helper: 'Dockhand → /profile', secret: true },
    { key: 'gotify_client_token', label: 'Gotify Client Token', helper: 'Gotify → Clients → Create Client', secret: true },
    { key: 'pihole_admin_password', label: 'Pi-hole Admin Password', helper: 'Same password as the Pi-hole web UI', secret: true },
];

const ConnectedIntegrations: React.FC = () => {
    const { config } = useConfig();
    const [configured, setConfigured] = useState<Record<string, boolean>>({});
    const [drafts, setDrafts] = useState<Record<string, string>>({});
    const [savingKey, setSavingKey] = useState<string | null>(null);
    const [message, setMessage] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [copied, setCopied] = useState(false);

    const loadStatus = useCallback(async () => {
        const res = await tryApiCall<{ configured: Record<string, boolean> }>('/integrations');
        if (res.data?.configured) {
            setConfigured(res.data.configured);
        }
    }, []);

    useEffect(() => {
        void loadStatus();
    }, [loadStatus]);

    const updateKey = async (key: string, value: string, actionLabel: string) => {
        setSavingKey(key);
        setMessage(null);
        setError(null);
        const res = await tryApiCall<{ configured: Record<string, boolean> }>('/integrations', {
            method: 'PUT',
            data: { [key]: value },
        });
        if (res.data?.configured) {
            setConfigured(res.data.configured);
            setDrafts((prev) => ({ ...prev, [key]: '' }));
            setMessage(`${actionLabel} ${key}.`);
        } else {
            setError(res.error || `Failed to update ${key}.`);
        }
        setSavingKey(null);
    };

    const inferredDomain =
        config?.hostnames?.homelabHostname ||
        config?.homelabHostname ||
        (typeof window !== 'undefined' ? window.location.hostname.replace(/^[^.]+\./, '') : '');
    const mcpUrl = inferredDomain ? `https://mcp.${inferredDomain}/mcp/` : 'https://mcp.<domain>/mcp/';
    const snippet = JSON.stringify({ mcpServers: { homelab: { type: 'streamable-http', url: mcpUrl } } }, null, 2);

    const handleCopy = async () => {
        await navigator.clipboard.writeText(snippet);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    return (
        <Card variant="outlined" sx={{ mt: 2 }}>
            <CardContent>
                <Typography variant="h6" sx={{ mb: 1, fontWeight: 600 }}>
                    MCP Integrations
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                    Store your personal API tokens once here — any MCP client signed in with Authentik can use them
                    automatically via the unified <code>homelab</code> MCP endpoint.
                </Typography>
                {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
                {message && <Alert severity="success" sx={{ mb: 2 }}>{message}</Alert>}
                <Stack divider={<Divider flexItem />} spacing={2}>
                    {FIELDS.map((field) => {
                        const isSet = Boolean(configured[field.key]);
                        const draft = drafts[field.key] ?? '';
                        const isBusy = savingKey === field.key;
                        return (
                            <Box key={field.key}>
                                <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 0.75 }}>
                                    <Box>
                                        <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                                            {field.label}
                                        </Typography>
                                        <Typography variant="caption" color="text.secondary">
                                            {field.helper}
                                        </Typography>
                                    </Box>
                                    <Chip
                                        size="small"
                                        label={isSet ? 'Set' : 'Unset'}
                                        color={isSet ? 'success' : 'default'}
                                        variant="outlined"
                                    />
                                </Stack>
                                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems="stretch">
                                    <TextField
                                        size="small"
                                        fullWidth
                                        type={field.secret ? 'password' : 'text'}
                                        value={draft}
                                        placeholder={isSet ? '•••••••• (enter new value to replace)' : 'Enter value…'}
                                        onChange={(e) => setDrafts((prev) => ({ ...prev, [field.key]: e.target.value }))}
                                    />
                                    <Button
                                        size="small"
                                        variant="contained"
                                        disabled={isBusy || !draft.trim()}
                                        startIcon={<SaveIcon />}
                                        onClick={() => void updateKey(field.key, draft.trim(), 'Saved')}
                                        sx={{ minWidth: 92 }}
                                    >
                                        Save
                                    </Button>
                                    <Button
                                        size="small"
                                        variant="outlined"
                                        color="error"
                                        disabled={isBusy || !isSet}
                                        startIcon={<ClearIcon />}
                                        onClick={() => void updateKey(field.key, '', 'Cleared')}
                                        sx={{ minWidth: 92 }}
                                    >
                                        Clear
                                    </Button>
                                </Stack>
                            </Box>
                        );
                    })}
                </Stack>
                <Divider sx={{ my: 3 }} />
                <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                        Copy-paste MCP Client Config
                    </Typography>
                    <Button size="small" startIcon={<CopyIcon />} onClick={() => void handleCopy()}>
                        {copied ? 'Copied!' : 'Copy'}
                    </Button>
                </Stack>
                <TextField
                    fullWidth
                    multiline
                    minRows={4}
                    value={snippet}
                    InputProps={{ readOnly: true, sx: { fontFamily: 'monospace', fontSize: 12 } }}
                />
            </CardContent>
        </Card>
    );
};

export default ConnectedIntegrations;
