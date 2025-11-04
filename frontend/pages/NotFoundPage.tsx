import React from 'react';
import {
  Box,
  Typography,
  Button,
  Stack,
  Container,
  Paper,
  useTheme
} from '@mui/material';
import { useNavigate } from 'react-router-dom';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();
  const theme = useTheme();

  return (
    <Container maxWidth="md" sx={{ py: 10 }}>
      <Paper
        elevation={10}
        sx={{
          p: 6,
          borderRadius: 4,
          textAlign: 'center'
        }}
      >
        <Stack spacing={4} alignItems="center">
          <Typography variant="h1" color="primary" sx={{ fontSize: '6rem' }}>
            404
          </Typography>
          <Typography variant="h3">
            Page Not Found
          </Typography>
          <Typography variant="body1" color="text.secondary">
            The page you're looking for doesn't exist or has been moved.
          </Typography>
          <Button
            variant="contained"
            color="primary"
            size="large"
            onClick={() => navigate('/')}
            sx={{ px: 4, borderRadius: 28 }}
          >
            Return Home
          </Button>
        </Stack>
      </Paper>
    </Container>
  );
}; 