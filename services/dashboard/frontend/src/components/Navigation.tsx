// src/components/Navigation.tsx
import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
    Box,
    Drawer,
    List,
    ListItem,
    ListItemButton,
    ListItemIcon,
    ListItemText,
    Typography,
    Divider,
    IconButton,
    AppBar,
    Toolbar,
    useMediaQuery,
    useTheme,
    Avatar,
    Menu,
    MenuItem
} from '@mui/material';
import {
    Dashboard as DashboardIcon,
    Devices as DevicesIcon,
    Inventory as PackagesIcon,
    Settings as SettingsIcon,
    Home as HomeIcon,
    Menu as MenuIcon,
    Person as PersonIcon,
    ExitToApp as LogoutIcon,
    Extension as ExtensionIcon,
    People as PeopleIcon,
    VpnKey as KeyIcon,
    FolderCopy as FilesIcon
} from '@mui/icons-material';
import { useThemeMode } from '../contexts/useThemeMode';
import { useAuth } from '../contexts/useAuth';
import { useNotification } from '../contexts/useNotification';
import { version as appVersion } from '../../package.json';

interface NavigationProps {
    activeTab: string;
    mobileOpen: boolean;
    setMobileOpen: (open: boolean) => void;
}

const Navigation = ({ activeTab, mobileOpen, setMobileOpen }: NavigationProps) => {
    const [anchorEl, setAnchorEl] = React.useState<HTMLElement | null>(null);
    const { user, logout, hasPermission } = useAuth();
    const { showSuccess } = useNotification();
    const navigate = useNavigate();

    const tabs = [
        { id: 'home', label: 'Home', icon: <HomeIcon />, path: '/home' },
        { id: 'system', label: 'System', icon: <DashboardIcon />, path: '/system', role: 'dashboard-system-user' },
        { id: 'devices', label: 'Devices', icon: <DevicesIcon />, path: '/devices', role: 'dashboard-devices-user' },
        { id: 'wordgames', label: 'Puzzle++', icon: <ExtensionIcon />, path: '/wordgames', role: 'dashboard-wordgames-user' },
        { id: 'packages', label: 'Packages', icon: <PackagesIcon />, path: '/packages', role: 'dashboard-packages-user' },
        { id: 'files', label: 'Sync & Files', icon: <FilesIcon />, path: '/files' },
        { id: 'users', label: 'Users', icon: <PeopleIcon />, path: '/users', role: 'dashboard-users-user' },
        { id: 'secrets', label: 'Secrets', icon: <KeyIcon />, path: '/secrets', role: 'dashboard-secrets-user' },
        { id: 'settings', label: 'Settings', icon: <SettingsIcon />, path: '/settings' }
    ].filter(tab => !tab.role || hasPermission(tab.role));

    const drawerWidth = 280;
    const theme = useTheme();
    const { actualMode } = useThemeMode();
    const isMobile = useMediaQuery(theme.breakpoints.down('md'));

    const closeMobileDrawer = () => {
        if (document.activeElement instanceof HTMLElement) {
            document.activeElement.blur();
        }
        setMobileOpen(false);
    };

    const handleDrawerToggle = () => {
        if (document.activeElement instanceof HTMLElement) {
            document.activeElement.blur();
        }
        setMobileOpen(!mobileOpen);
    };

    const handleMenuClick = (event: React.MouseEvent<HTMLElement>) => {
        setAnchorEl(event.currentTarget);
    };

    const handleMenuClose = () => {
        setAnchorEl(null);
    };

    const handleProfileClick = () => {
        handleMenuClose();
        closeMobileDrawer();
        navigate('/profile');
    };

    const handleLogout = async () => {
        handleMenuClose();
        closeMobileDrawer();
        try {
            const redirected = await logout();
            // Navigating to Authentik end-session — don't toast over that transition
            if (!redirected) {
                showSuccess('Logged out successfully');
            }
        } catch (error) {
            console.error('Logout error:', error);
        }
    };

    const drawerContent = (
        <Box sx={{ overflow: 'auto', height: '100%', display: 'flex', flexDirection: 'column' }}>
            {/* Header — the mobile AppBar already shows branding, so desktop only */}
            {!isMobile && (
                <>
                    <Box sx={{
                        p: 3,
                        display: 'flex',
                        alignItems: 'center',
                        gap: 1,
                        cursor: 'pointer',
                        '&:hover': {
                            backgroundColor: actualMode === 'dark' ? 'rgba(255, 255, 255, 0.08)' : 'rgba(0, 0, 0, 0.04)',
                        }
                    }}>
                        <Box
                            component={Link}
                            to="/home"
                            sx={{
                                textDecoration: 'none',
                                color: 'inherit',
                                display: 'flex',
                                alignItems: 'center',
                                gap: 1,
                                minWidth: 0
                            }}
                        >
                            <Box component="img" src="/homelab-icon.svg" alt="Logo" sx={{ width: 40, height: 40, flexShrink: 0 }} />
                            <Typography variant="h6" component="h2" sx={{
                                fontWeight: 600,
                                color: 'text.primary',
                                whiteSpace: 'normal',
                                overflowWrap: 'break-word',
                                lineHeight: 1.25
                            }}>
                                Homelab Dashboard
                            </Typography>
                        </Box>
                    </Box>

                    <Divider />
                </>
            )}

            {/* Navigation List */}
            <Box sx={{ flexGrow: 1 }}>
                <List sx={{ px: 1, py: 2 }}>
                    {tabs.map((tab) => (
                        <ListItem key={tab.id} disablePadding sx={{ mb: 0.5 }}>
                            <ListItemButton
                                component={Link}
                                to={tab.path}
                                selected={activeTab === tab.id}
                                onClick={() => {
                                    if (isMobile) {
                                        closeMobileDrawer();
                                    }
                                }}
                                sx={{
                                    borderRadius: '8px',
                                    mx: 1,
                                    color: 'inherit',
                                    textDecoration: 'none',
                                    '&.Mui-selected': {
                                        backgroundColor: 'primary.main',
                                        color: 'primary.contrastText',
                                        '&:hover': {
                                            backgroundColor: 'primary.dark',
                                        },
                                        '& .MuiListItemIcon-root': {
                                            color: 'primary.contrastText',
                                        },
                                    },
                                    '&:hover': {
                                        backgroundColor: actualMode === 'dark' ? 'rgba(255, 255, 255, 0.08)' : 'rgba(0, 0, 0, 0.04)',
                                    },
                                }}
                            >
                                <ListItemIcon sx={{ minWidth: 40 }}>
                                    {tab.icon}
                                </ListItemIcon>
                                <ListItemText
                                    primary={tab.label}
                                    primaryTypographyProps={{
                                        fontWeight: activeTab === tab.id ? 600 : 500
                                    }}
                                />
                            </ListItemButton>
                        </ListItem>
                    ))}
                </List>
            </Box>

            {/* User Section */}
            <Box sx={{ p: 2 }}>
                <Divider sx={{ mb: 2 }} />
                <Box
                    sx={{
                        display: 'flex',
                        alignItems: 'center',
                        p: 1,
                        borderRadius: 1,
                        backgroundColor: actualMode === 'dark' ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.03)',
                        cursor: 'pointer'
                    }}
                    onClick={handleMenuClick}
                >
                    <Avatar
                        sx={{
                            width: 32,
                            height: 32,
                            bgcolor: 'primary.main',
                            mr: 1.5,
                            fontSize: '0.875rem'
                        }}
                    >
                        {user?.username?.charAt(0).toUpperCase()}
                    </Avatar>
                    <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                            {user?.username}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                            {user?.roles?.includes('homelab-admin') ? 'Administrator' : 'User'}
                        </Typography>
                    </Box>
                </Box>
                <Box sx={{ mt: 1.5, display: 'flex', justifyContent: 'center' }}>
                    <Typography
                        variant="caption"
                        sx={{
                            color: 'text.secondary',
                            fontFamily: 'monospace',
                            fontSize: '0.725rem',
                            opacity: 0.7,
                            letterSpacing: '0.05em'
                        }}
                    >
                        Homelab v{appVersion}
                    </Typography>
                </Box>
            </Box>
        </Box>
    );

    return (
        <>
            {/* User Menu */}
            <Menu
                anchorEl={anchorEl}
                open={Boolean(anchorEl)}
                onClose={handleMenuClose}
                PaperProps={{
                    sx: { width: 200, mt: 1 }
                }}
            >
                <MenuItem onClick={handleProfileClick}>
                    <ListItemIcon>
                        <PersonIcon fontSize="small" />
                    </ListItemIcon>
                    <ListItemText>Profile</ListItemText>
                </MenuItem>
                <Divider />
                <MenuItem onClick={handleLogout}>
                    <ListItemIcon>
                        <LogoutIcon fontSize="small" />
                    </ListItemIcon>
                    <ListItemText>Logout</ListItemText>
                </MenuItem>
            </Menu>

            {/* Mobile App Bar */}
            {isMobile && (
                <AppBar
                    position="fixed"
                    sx={{
                        width: '100%',
                        backgroundColor: 'primary.main',
                        zIndex: (t) => t.zIndex.drawer + 1,
                    }}
                >
                    <Toolbar>
                        <IconButton
                            color="inherit"
                            aria-label="open drawer"
                            edge="start"
                            onClick={handleDrawerToggle}
                            sx={{ mr: 2 }}
                        >
                            <MenuIcon />
                        </IconButton>
                        <Box component="img" src="/homelab-icon.svg" alt="Logo" sx={{ width: 32, height: 32, mr: 1.5 }} />
                        <Typography variant="h6" noWrap component="div" sx={{ flexGrow: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            Homelab Dashboard
                        </Typography>
                    </Toolbar>
                </AppBar>
            )}

            {/* Desktop Drawer */}
            {!isMobile && (
                <Drawer
                    variant="permanent"
                    sx={{
                        width: drawerWidth,
                        flexShrink: 0,
                        '& .MuiDrawer-paper': {
                            width: drawerWidth,
                            boxSizing: 'border-box',
                            backgroundColor: 'background.paper',
                            borderRight: `1px solid ${actualMode === 'dark' ? 'rgba(255, 255, 255, 0.12)' : 'rgba(0, 0, 0, 0.12)'}`
                        },
                    }}
                >
                    {drawerContent}
                </Drawer>
            )}

            {/* Mobile Drawer */}
            {isMobile && (
                <Drawer
                    variant="temporary"
                    open={mobileOpen}
                    onClose={handleDrawerToggle}
                    ModalProps={{
                        keepMounted: true,
                        disableRestoreFocus: true,
                    }}
                    sx={{
                        '& .MuiDrawer-paper': {
                            width: drawerWidth,
                            boxSizing: 'border-box',
                            backgroundColor: 'background.paper',
                            borderRight: `1px solid ${actualMode === 'dark' ? 'rgba(255, 255, 255, 0.12)' : 'rgba(0, 0, 0, 0.12)'}`,
                            paddingTop: { xs: '56px', sm: '64px' }, // Height of mobile AppBar toolbar
                        },
                    }}
                >
                    {drawerContent}
                </Drawer>
            )}
        </>
    );
};

export default Navigation;
