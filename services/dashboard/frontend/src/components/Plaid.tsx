import React, { useState } from 'react';
import {
    Alert,
    Box,
    Button,
    Card,
    CardContent,
    CircularProgress,
    Stack,
    TextField,
    Typography,
} from '@mui/material';
import { ContentCopy as CopyIcon, AccountBalance as BankIcon } from '@mui/icons-material';
import { tryApiCall } from '../utils/api';

declare global {
    interface Window {
        Plaid?: {
            create: (config: {
                token: string;
                onSuccess: (publicToken: string, metadata: { institution?: { name?: string } }) => void;
                onExit: (err: unknown) => void;
            }) => { open: () => void };
        };
    }
}

function loadPlaidScript(): Promise<void> {
    if (window.Plaid) return Promise.resolve();
    return new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = 'https://cdn.plaid.com/link/v2/stable/link-initialize.js';
        script.async = true;
        script.onload = () => resolve();
        script.onerror = () => reject(new Error('Failed to load Plaid Link script'));
        document.head.appendChild(script);
    });
}

const PlaidPage: React.FC = () => {
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [result, setResult] = useState<{ institution: string; accessToken: string } | null>(null);
    const [copied, setCopied] = useState(false);

    const handleConnect = async () => {
        setLoading(true);
        setError(null);
        setResult(null);
        setCopied(false);
        try {
            await loadPlaidScript();
            const tokenRes = await tryApiCall<{ link_token: string }>('/plaid/link-token', { method: 'POST' });
            const linkToken = tokenRes.data?.link_token;
            if (!linkToken || !window.Plaid) {
                throw new Error(tokenRes.error || 'Could not create Plaid link token.');
            }
            const handler = window.Plaid.create({
                token: linkToken,
                onSuccess: async (publicToken, metadata) => {
                    const exRes = await tryApiCall<{ access_token: string }>('/plaid/exchange', {
                        method: 'POST',
                        data: { public_token: publicToken },
                    });
                    if (exRes.data?.access_token) {
                        setResult({
                            institution: metadata.institution?.name || 'Connected account',
                            accessToken: exRes.data.access_token,
                        });
                    } else {
                        setError(exRes.error || 'Failed to exchange public_token.');
                    }
                    setLoading(false);
                },
                onExit: (err) => {
                    if (err) {
                        setError(typeof err === 'object' ? JSON.stringify(err) : String(err));
                    }
                    setLoading(false);
                },
            });
            handler.open();
        } catch (err) {
            setError(err instanceof Error ? err.message : String(err));
            setLoading(false);
        }
    };

    const handleCopy = async () => {
        if (!result) return;
        await navigator.clipboard.writeText(result.accessToken);
        setCopied(true);
    };

    return (
        <Box sx={{ maxWidth: 640, mx: 'auto', p: 2 }}>
            <Card>
                <CardContent>
                    <Stack spacing={2}>
                        <Stack direction="row" spacing={1} alignItems="center">
                            <BankIcon color="primary" />
                            <Typography variant="h5">Plaid Link</Typography>
                        </Stack>
                        <Typography variant="body2" color="text.secondary">
                            Connect your Wells Fargo or Vanguard account via Plaid to generate a personal read-only
                            access token for LibreChat&apos;s <code>finance</code> MCP server.
                        </Typography>
                        <Button
                            variant="contained"
                            onClick={handleConnect}
                            disabled={loading}
                            startIcon={loading ? <CircularProgress size={18} /> : <BankIcon />}
                        >
                            {loading ? 'Connecting…' : 'Connect Bank / Brokerage'}
                        </Button>
                        {error && <Alert severity="error">{error}</Alert>}
                        {result && (
                            <Stack spacing={1.5}>
                                <Alert severity="success">
                                    Connected <strong>{result.institution}</strong>. Copy this token into LibreChat&apos;s{' '}
                                    <code>finance</code> MCP settings.
                                </Alert>
                                <TextField
                                    label="Plaid Access Token"
                                    value={result.accessToken}
                                    fullWidth
                                    InputProps={{ readOnly: true }}
                                />
                                <Button variant="outlined" startIcon={<CopyIcon />} onClick={handleCopy}>
                                    {copied ? 'Copied!' : 'Copy Access Token'}
                                </Button>
                            </Stack>
                        )}
                    </Stack>
                </CardContent>
            </Card>
        </Box>
    );
};

export default PlaidPage;
