import React from 'react';
import { 
  Box, 
  CircularProgress, 
  Typography,
  useTheme,
  Paper,
  Stack,
  Step,
  StepLabel,
  Stepper,
  Collapse
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ScienceIcon from '@mui/icons-material/Science';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';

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
  boxShadow: `0 8px 16px ${theme.palette.primary.main}40`,
}));

const ProgressWrapper = styled(Box)({
  position: 'relative',
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  marginTop: '16px',
});

const ProgressText = styled(Typography)(({ theme }) => ({
  position: 'absolute',
  fontSize: '0.8rem',
  fontWeight: 'bold',
}));

export interface AnalysisProgress {
  stage: string;
  message: string;
  progress: number;
}

interface AnalysisLoadingScreenProps {
  progress?: AnalysisProgress | null;
  onLoadingComplete?: () => void;
}

const analysisSteps = [
  'Initializing Analysis',
  'Advanced Diagnosis',
  'Treatment Plan',
  'Interactive Follow-up',
      'Preparing Results',
];

const stageToStep: { [key: string]: number } = {
  init: 0,
        ai_setup: 1,
      ai_diagnosis: 1,
      ai_treatment: 2,
  chatbot_questions: 3,
  compiling: 4,
  complete: 5
};

const AnalysisLoadingScreen: React.FC<AnalysisLoadingScreenProps> = ({ progress, onLoadingComplete }) => {
  const theme = useTheme();
  
  // Simulate loading if no progress is provided, for camera loading screen
  React.useEffect(() => {
    if (!progress && onLoadingComplete) {
      const timer = setTimeout(() => {
        onLoadingComplete();
      }, 1500); // Simulate a 1.5 second loading time
      return () => clearTimeout(timer);
    }
  }, [progress, onLoadingComplete]);
  
  const activeStep = progress ? stageToStep[progress.stage] ?? 0 : 0;
  const progressValue = progress ? progress.progress : (onLoadingComplete ? 100 : 0);
  const message = progress ? progress.message : 'Initializing Camera...';

  return (
    <LoadingContainer elevation={4}>
      <AnimatedGradient />
      <Box sx={{ zIndex: 1, position: 'relative', width: '100%' }}>
        <Stack alignItems="center" spacing={3}>
          <IconContainer>
            {progressValue === 100 ? (
              <CheckCircleIcon fontSize="large" sx={{ color: 'white' }} />
            ) : (
              <ScienceIcon fontSize="large" sx={{ color: 'white' }} />
            )}
          </IconContainer>
          
          <Typography variant="h6" gutterBottom>
            {message}
          </Typography>
          
          <ProgressWrapper>
            <CircularProgress 
              variant="determinate" 
              value={progressValue} 
              size={80} 
              thickness={4} 
              sx={{ color: theme.palette.primary.main }}
            />
            <ProgressText variant="body2" sx={{ color: theme.palette.text.primary }}>
              {`${Math.round(progressValue)}%`}
            </ProgressText>
          </ProgressWrapper>
          
          <Box sx={{ width: '100%', mt: 4 }}>
            <Collapse in={true}>
              <Stepper activeStep={activeStep} alternativeLabel>
                {analysisSteps.map((label) => (
                  <Step key={label}>
                    <StepLabel>{label}</StepLabel>
                  </Step>
                ))}
              </Stepper>
            </Collapse>
          </Box>

        </Stack>
      </Box>
    </LoadingContainer>
  );
};

export default AnalysisLoadingScreen; 