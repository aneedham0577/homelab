import React, { useCallback, useEffect, useState } from 'react';
import {
    Alert,
    Box,
    Button,
    Card,
    CardContent,
    CircularProgress,
    Divider,
    IconButton,
    List,
    ListItem,
    ListItemText,
    Stack,
    Typography,
} from '@mui/material';
import { AccountBalance as BankIcon, Delete as DeleteIcon } from '@mui/icons-material';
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

interface PlaidItem {
    item_id: string;
    institution: string;
    added_at: string;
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
    const [itemsLoading, setItemsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [success, setSuccess] = useState<string | null>(null);
    const [items, setItems] = useState<PlaidItem[]>([]);

    const loadItems = useCallback(async () => {
        setItemsLoading(true);
        const res = await tryApiCall<{ items: PlaidItem[] }>('/plaid/items');
        if (res.data?.items) {
            setItems(res.data.items);
        }
        setItemsLoading(false);
    }, []);

    useEffect(() => {
        void loadItems();
    }, [loadItems]);

    const handleConnect = async () => {
        setLoading(true);
        setError(null);
        setSuccess(null);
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
                    const institution = metadata.institution?.name || 'Linked Account';
                    const exRes = await tryApiCall<{ item_id?: string }>('/plaid/exchange', {
                        method: 'POST',
                        data: { public_token: publicToken, institution },
                    });
                    if (exRes.data?.item_id) {
                        setSuccess(`Connected ${institution}. It is now available in LibreChat's finance MCP server.`);
                        await loadItems();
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

    const handleDisconnect = async (item: PlaidItem) => {
        setError(null);
        setSuccess(null);
        const res = await tryApiCall<{ removed?: string }>(`/plaid/items/${encodeURIComponent(item.item_id)}`, {
            method: 'DELETE',
        });
        if (res.error) {
            setError(res.error);
        } else {
            setSuccess(`Disconnected ${item.institution}.`);
            await loadItems();
        }
    };

    return (
        <Box sx={{ maxWidth: 640, mx: 'auto', p: 2 }}>
            <Card>
                <CardContent>
                    <Stack spacing={2}>
                        <Stack direction="row" spacing={1} alignItems="center">
                            <BankIcon color="primary" />
                            <Typography variant="h5">Linked Financial Accounts (Plaid)</Typography>
                        </Stack>
                        <Typography variant="body2" color="text.secondary">
                            Connect any bank or brokerage account via Plaid. Linked accounts are stored per user and
                            automatically available to LibreChat&apos;s <code>finance</code> MCP server.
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
                        {success && <Alert severity="success">{success}</Alert>}
                        <Divider />
                        <Typography variant="subtitle1">Your Linked Accounts</Typography>
                        {itemsLoading ? (
                            <CircularProgress size={20} />
                        ) : items.length === 0 ? (
                            <Typography variant="body2" color="text.secondary">
                                No accounts linked yet.
                            </Typography>
                        ) : (
                            <List disablePadding>
                                {items.map((item) => (
                                    <ListItem
                                        key={item.item_id}
                                        secondaryAction={
                                            <IconButton
                                                edge="end"
                                                aria-label={`Disconnect ${item.institution}`}
                                                onClick={() => void handleDisconnect(item)}
                                            >
                                                <DeleteIcon />
                                            </IconButton>
                                        }
                                    >
                                        <ListItemText
                                            primary={item.institution}
                                            secondary={`Added ${new Date(item.added_at).toLocaleDateString()}`}
                                        />
                                    </ListItem>
                                ))}
                            </List>
                        )}
                    </Stack>
                </CardContent>
            </Card>
        </Box>
    );
};

export default PlaidPage;
