import React, { useEffect, useState } from 'react';
import { 
  Box, 
  CircularProgress, 
  Typography,
  useTheme,
  Paper,
  Stack
} from '@mui/material';
import { styled } from '@mui/material/styles';
import CameraAltIcon from '@mui/icons-material/CameraAlt';

const LoadingContainer = styled(Paper)(({ theme }) => ({
  width: '100%',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  padding: theme.spacing(4),
  borderRadius: theme.shape.borderRadius * 2,
  aspectRatio: '4/3',
  position: 'relative',
  overflow: 'hidden',
}));

const AnimatedGradient = styled(Box)(({ theme }) => ({
  position: 'absolute',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  background: `linear-gradient(45deg, 
    ${theme.palette.primary.light}20, 
    ${theme.palette.primary.main}30,
    ${theme.palette.secondary.light}20)`,
  backgroundSize: '400% 400%',
  animation: 'gradient 3s ease infinite',
  '@keyframes gradient': {
    '0%': {
      backgroundPosition: '0% 50%'
    },
    '50%': {
      backgroundPosition: '100% 50%'
    },
    '100%': {
      backgroundPosition: '0% 50%'
    }
  },
  zIndex: 0,
}));

const IconContainer = styled(Box)(({ theme }) => ({
  width: 80,
  height: 80,
  borderRadius: '50%',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  backgroundColor: theme.palette.primary.main,
  marginBottom: theme.spacing(3),
  boxShadow: '0 8px 16px rgba(0,139,139,0.2)',
}));

const ProgressWrapper = styled(Box)(({ theme }) => ({
  position: 'relative',
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  marginTop: theme.spacing(2),
}));

const ProgressText = styled(Typography)(({ theme }) => ({
  position: 'absolute',
  fontSize: '0.8rem',
  fontWeight: 'bold',
}));

interface CameraLoadingScreenProps {
  onLoadingComplete: () => void;
  minDisplayTime?: number;
}

const loadingSteps = [
  { message: 'Initializing camera...', duration: 800 },
  { message: 'Processing face detection model...', duration: 1000 },
  { message: 'Calibrating face mesh...', duration: 900 },
  { message: 'Ready to analyze your skin', duration: 300 }
];

const CameraLoadingScreen: React.FC<CameraLoadingScreenProps> = ({ 
  onLoadingComplete,
  minDisplayTime = 3000
}) => {
  const theme = useTheme();
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState(0);
  const [message, setMessage] = useState(loadingSteps[0].message);

  useEffect(() => {
    let totalDuration = 0;
    loadingSteps.forEach(step => { totalDuration += step.duration });
    
    const incrementsPerStep = loadingSteps.map(step => 
      Math.floor((step.duration / totalDuration) * 100)
    );
    
    let stepIndex = 0;
    let currentProgress = 0;
    
    // Use setTimeout instead of setInterval for more accurate timing
    const runNextStep = () => {
      if (stepIndex >= loadingSteps.length) {
        // All steps complete
        setTimeout(() => {
          onLoadingComplete();
        }, 500); // Short delay after 100%
        return;
      }
      
      const step = loadingSteps[stepIndex];
      setMessage(step.message);
      
      // Update progress incrementally throughout the step duration
      const smallIncrements = 10; // Number of small increments per step
      const incrementSize = incrementsPerStep[stepIndex] / smallIncrements;
      const incrementDelay = step.duration / smallIncrements;
      
      let smallIncrementCount = 0;
      
      const incrementInterval = setInterval(() => {
        smallIncrementCount++;
        currentProgress = Math.min(
          currentProgress + incrementSize, 
          stepIndex < loadingSteps.length - 1 
            ? (incrementsPerStep.slice(0, stepIndex + 1).reduce((a, b) => a + b, 0)) 
            : 100
        );
        setProgress(currentProgress);
        
        if (smallIncrementCount >= smallIncrements) {
          clearInterval(incrementInterval);
          stepIndex++;
          setCurrentStep(stepIndex);
          runNextStep();
        }
      }, incrementDelay);
    };
    
    // Ensure we wait at least the minDisplayTime
    const timer = setTimeout(() => {
      runNextStep();
    }, 300); // Short initial delay
    
    return () => {
      clearTimeout(timer);
    };
  }, [onLoadingComplete, minDisplayTime]);
  
  return (
    <LoadingContainer elevation={4}>
      <AnimatedGradient />
      <Box sx={{ zIndex: 1, position: 'relative' }}>
        <Stack alignItems="center" spacing={3}>
          <IconContainer>
            <CameraAltIcon fontSize="large" sx={{ color: 'white' }} />
          </IconContainer>
          
          <Typography variant="h6" gutterBottom>
            {message}
          </Typography>
          
          <ProgressWrapper>
            <CircularProgress 
              variant="determinate" 
              value={progress} 
              size={60} 
              thickness={4} 
              color="primary" 
            />
            <ProgressText variant="body2">
              {`${Math.round(progress)}%`}
            </ProgressText>
          </ProgressWrapper>
          
          <Typography variant="caption" color="text.secondary" sx={{ maxWidth: 300, textAlign: 'center' }}>
            This may take a moment. We're setting up everything for preliminary skin assessment.
          </Typography>
        </Stack>
      </Box>
    </LoadingContainer>
  );
};

export default CameraLoadingScreen; 