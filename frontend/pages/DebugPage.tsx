import React from 'react';
import { Container, Typography, Box } from '@mui/material';
import DebugFileViewer from '../components/DebugFileViewer';

const DebugPage: React.FC = () => {
  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      <Box mb={4}>
        <Typography variant="h3" component="h1" gutterBottom>
          🔧 Debug Console
        </Typography>
        <Typography variant="body1" color="text.secondary">
          View and manage debug files from the DermaDetectAISkinAI backend server.
        </Typography>
      </Box>
      
      <DebugFileViewer />
    </Container>
  );
};

export default DebugPage; 