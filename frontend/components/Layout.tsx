import React, { ReactNode, useState } from 'react';
import {
  Box,
  Container,
  Typography,
  Button,
  AppBar,
  Toolbar,
  Stack,
  useMediaQuery,
  useTheme,
  IconButton,
  Drawer,
  List,
  ListItem,
  ListItemText,
  ListItemButton,
} from '@mui/material';
import { styled } from '@mui/material/styles';
import { Menu as MenuIcon, Brightness4, Brightness7 } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { ThemeToggle } from './ThemeToggle';
import apiService from '../services/api';

interface LayoutProps {
  children: ReactNode;
}

const Logo = styled('div')(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  gap: theme.spacing(1),
}));

const LogoImage = styled('img')({
  height: 40,
  width: 'auto',
});

const FooterContainer = styled(Box)(({ theme }) => ({
  padding: theme.spacing(3),
  textAlign: 'center',
  borderTop: `1px solid ${theme.palette.divider}`,
  backgroundColor: theme.palette.background.paper,
}));

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  const theme = useTheme();
  const navigate = useNavigate();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const [drawerOpen, setDrawerOpen] = useState(false);

  const toggleDrawer = () => {
    setDrawerOpen(!drawerOpen);
  };

  // Get authentication status and role
  const isAuthenticated = !!localStorage.getItem('auth_token');
  const isSuperAdmin = apiService.isSuperAdmin();
  const isAdmin = apiService.isAdmin();
  const isDoctor = apiService.isDoctor();

  // Build menu items based on authentication and role
  const getMenuItems = () => {
    const items = [];

    if (isAuthenticated) {
      if (isSuperAdmin) {
        items.push({ text: '👑 Super Admin Dashboard', path: '/super-admin' });
      } else if (isAdmin) {
        items.push({ text: 'Admin Dashboard', path: '/admin' });
      } else if (isDoctor) {
        items.push({ text: 'Doctor Dashboard', path: '/doctor' });
      }
      // History tab removed for doctors and admins as requested
    }

    return items;
  };

  const menuItems = getMenuItems();

  const handleLogout = () => {
    apiService.logout();
    navigate('/login');
    setDrawerOpen(false);
  };

  const drawer = (
    <Box sx={{ width: 250 }} role="presentation">
      <List>
        {menuItems.map((item) => (
          <ListItem key={item.text} disablePadding>
            <ListItemButton 
              onClick={() => {
                navigate(item.path);
                setDrawerOpen(false);
              }}
            >
              <ListItemText primary={item.text} />
            </ListItemButton>
          </ListItem>
        ))}
        {isAuthenticated && (
          <ListItem disablePadding>
            <ListItemButton onClick={handleLogout}>
              <ListItemText primary="Logout" />
            </ListItemButton>
          </ListItem>
        )}
        {!isAuthenticated && (
          <ListItem disablePadding>
            <ListItemButton onClick={() => { navigate('/login'); setDrawerOpen(false); }}>
              <ListItemText primary="Login" />
            </ListItemButton>
          </ListItem>
        )}
      </List>
    </Box>
  );

  return (
    <Box 
      sx={{ 
        minHeight: '100vh',
        width: '100vw',
        maxWidth: '100%',
        bgcolor: theme.palette.background.default,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden'
      }}
    >
      <AppBar position="fixed" color="default" elevation={1} sx={{ width: '100%' }}>
        <Toolbar sx={{ width: '100%', px: { xs: 2, sm: 3 } }}>
          <Box sx={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            {isMobile && (
              <IconButton
                color="inherit"
                aria-label="open drawer"
                edge="start"
                onClick={toggleDrawer}
                sx={{ mr: 1 }}
              >
                <MenuIcon />
              </IconButton>
            )}
            
            <Logo onClick={() => navigate('/')} sx={{ cursor: 'pointer' }}>
              <LogoImage src="/DermaDetectAIskinai/icons/logo-192x192.png" alt="DermaDetectAI Logo" />
              {!isMobile && (
                <Typography 
                  variant="h5" 
                  component="h1" 
                  sx={{ 
                    fontWeight: 600,
                    letterSpacing: '-0.5px',
                    color: theme.palette.primary.main 
                  }}
                >
                  DermaDetectAI
                </Typography>
              )}
            </Logo>

            <ThemeToggle />
            
            {!isMobile && (
              <Stack direction="row" spacing={2}>
                {menuItems.map((item) => (
                  <Button 
                    key={item.text}
                    color="inherit"
                    onClick={() => navigate(item.path)}
                  >
                    {item.text}
                  </Button>
                ))}
                
                {isAuthenticated ? (
                  <Button 
                    color="inherit"
                    onClick={handleLogout}
                  >
                    Logout
                  </Button>
                ) : (
                  <Button 
                    color="inherit"
                    onClick={() => navigate('/login')}
                  >
                    Login
                  </Button>
                )}
              </Stack>
            )}
          </Box>
        </Toolbar>
      </AppBar>

      <Drawer
        anchor="left"
        open={drawerOpen}
        onClose={toggleDrawer}
      >
        {drawer}
      </Drawer>

      <Box 
        component="main" 
        sx={{ 
          pt: { xs: '70px', sm: '84px' },
          pb: 4,
          flex: 1,
          width: '100%',
          px: 0,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'stretch'
        }}
      >
        {children}
      </Box>

      <FooterContainer component="footer">
        <Box sx={{ width: '100%', px: { xs: 2, sm: 3 }, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 1 }}>
          <LogoImage src="/DermaDetectAIskinai/icons/logo-192x192.png" alt="DermaDetectAI Logo" sx={{ height: 30 }} />
          <Typography variant="subtitle2" color="text.secondary">
            DermaDetectAI © {new Date().getFullYear()} - Advanced Skin Analysis Tool
          </Typography>
        </Box>
      </FooterContainer>
    </Box>
  );
}; 