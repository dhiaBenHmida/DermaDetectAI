import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  TextField,
  Button,
  Typography,
  Container,
  Alert,
  useTheme
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import apiService from '../services/api';

const LoginPage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isLoggingIn, setIsLoggingIn] = useState(false);

  // Check if already logged in
  useEffect(() => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      // Redirect based on role
      if (apiService.isSuperAdmin()) {
        navigate('/super-admin');
      } else if (apiService.isAdmin()) {
        navigate('/admin');
      } else if (apiService.isDoctor()) {
        navigate('/doctor');
      } else {
        navigate('/history');
      }
    }
  }, [navigate]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsLoggingIn(true);

    try {
      // Call the API login method
      const response = await apiService.login(username, password);
      
      if (response.success) {
        // Redirect based on user role
        const userRole = response.data.role;
        
        if (userRole === 'super_admin') {
          navigate('/super-admin');
        } else if (userRole === 'admin') {
          navigate('/admin');
        } else if (userRole === 'doctor') {
          navigate('/doctor');
        } else {
          navigate('/history');
        }
      } else {
        // Handle API error response
        setError(response.error || 'Login failed. Please try again.');
      }
    } catch (err) {
      console.error('Login error:', err);
      setError('An error occurred during login. Please try again.');
    } finally {
      setIsLoggingIn(false);
    }
  };

  return (
    <Container maxWidth="sm" sx={{ mt: 8 }}>
      <Paper 
        elevation={3} 
        sx={{ 
          p: 4, 
          display: 'flex', 
          flexDirection: 'column', 
          alignItems: 'center',
          borderRadius: theme.shape.borderRadius * 2,
          background: `linear-gradient(145deg, ${theme.palette.background.paper} 0%, ${theme.palette.primary.dark}10 100%)`,
        }}
      >
        <Typography 
          component="h1" 
          variant="h4" 
          fontWeight="bold"
          color="primary"
          sx={{ mb: 4 }}
        >
          Login
        </Typography>

        {error && (
          <Alert severity="error" sx={{ width: '100%', mb: 3 }}>
            {error}
          </Alert>
        )}

        <Box component="form" onSubmit={handleLogin} sx={{ width: '100%' }}>
          <TextField
            margin="normal"
            required
            fullWidth
            id="username"
            label="Username"
            name="username"
            autoComplete="username"
            autoFocus
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="normal"
            required
            fullWidth
            name="password"
            label="Password"
            type="password"
            id="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            sx={{ mb: 3 }}
          />
          <Button
            type="submit"
            fullWidth
            variant="contained"
            size="large"
            disabled={isLoggingIn}
            sx={{ 
              mt: 2, 
              mb: 2, 
              py: 1.5,
              fontWeight: 'bold',
              borderRadius: theme.shape.borderRadius * 3
            }}
          >
            {isLoggingIn ? 'Logging in...' : 'Login'}
          </Button>
        </Box>
      </Paper>
    </Container>
  );
};

export { LoginPage }; 