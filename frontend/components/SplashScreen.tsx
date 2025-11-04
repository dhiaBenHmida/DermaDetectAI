import React, { useEffect, useState } from 'react';
import { 
  Box, 
  CircularProgress, 
  Typography,
  LinearProgress,
  useTheme
} from '@mui/material';
import { styled } from '@mui/material/styles';
import { useModelLoading } from '../contexts/ModelLoadingContext';

const SplashContainer = styled(Box)(({ theme }) => ({
  position: 'fixed',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  backgroundColor: theme.palette.background.paper,
  display: 'flex',
  flexDirection: 'column',
  justifyContent: 'center',
  alignItems: 'center',
  zIndex: 9999,
  transition: 'opacity 0.5s ease-out',
}));

const Logo = styled('img')({
  width: 120,
  height: 120,
  marginBottom: 24,
});

const ProgressContainer = styled(Box)(({ theme }) => ({
  width: '80%',
  maxWidth: 300,
  marginTop: theme.spacing(2),
}));

interface SplashScreenProps {
  minDisplayTime?: number; // Minimum time to show splash screen in ms
  onFinished?: () => void;
}

const SplashScreen: React.FC<SplashScreenProps> = ({ 
  minDisplayTime = 1500,
  onFinished = () => {} 
}) => {
  const [visible, setVisible] = useState(true);
  const [timeElapsed, setTimeElapsed] = useState(false);
  const theme = useTheme();
  const { isModelLoaded, loadingProgress, loadingError, loadModel } = useModelLoading();

  // Start loading the model as soon as component mounts
  useEffect(() => {
    loadModel();
  }, [loadModel]);

  // Handle minimum display time
  useEffect(() => {
    const timer = setTimeout(() => {
      setTimeElapsed(true);
    }, minDisplayTime);

    return () => clearTimeout(timer);
  }, [minDisplayTime]);

  // Handle completion and transition
  useEffect(() => {
    if (timeElapsed && isModelLoaded) {
      // Add a small delay for smoother transition
      const transitionTimer = setTimeout(() => {
        setVisible(false);
        onFinished();
      }, 500);
      
      return () => clearTimeout(transitionTimer);
    }
  }, [timeElapsed, isModelLoaded, onFinished]);

  // Don't render anything if not visible
  if (!visible) return null;

  return (
    <SplashContainer sx={{ opacity: visible ? 1 : 0 }}>
      <Logo src="/DermaDetectAIskinai/icons/logo-192x192.png" alt="DermaDetectAI Logo" />
      <Typography variant="h4" color="primary" fontWeight="bold" gutterBottom>
        DermaDetectAI
      </Typography>
      <Typography variant="subtitle1" color="text.secondary" gutterBottom>
        Advanced Skin Analysis
      </Typography>
      
      <ProgressContainer>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
          <Typography variant="body2" color="text.secondary">
            {loadingError ? 'Error loading resources' : 'Loading resources...'}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {loadingProgress}%
          </Typography>
        </Box>
        <LinearProgress 
          variant="determinate" 
          value={loadingProgress} 
          color={loadingError ? "error" : "primary"}
          sx={{ 
            height: 8, 
            borderRadius: 4,
            mb: 3
          }}
        />
      </ProgressContainer>
      
      {loadingError ? (
        <Typography variant="caption" color="error" sx={{ mt: 2 }}>
          {loadingError} - App will continue with limited functionality
        </Typography>
      ) : (
        <CircularProgress color="primary" size={36} />
      )}
    </SplashContainer>
  );
};

export { SplashScreen }; 