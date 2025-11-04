import React from 'react';
import {
  Box,
  Typography,
  Button,
  Container,
  Grid,
  Card,
  CardContent,
  Avatar,
  Chip,
  Fade,
  Slide,
  useTheme,
  alpha,
  Stack
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  CameraAlt as CameraIcon,
  AutoAwesome as AutoAwesomeIcon,
  MedicalServices as MedicalServicesIcon,
  Speed as SpeedIcon,
  Security as SecurityIcon,
  Chat as ChatIcon,
  Healing as HealingIcon,
  Memory as MemoryIcon,
  Computer as ComputerIcon,
  Timer as TimerIcon,
  CheckCircle as CheckCircleIcon,
  ElectricBolt as ElectricBoltIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { useSystemMetrics } from '../hooks/useSystemMetrics';

// Modern styled components
const HeroSection = styled(Box)(({ theme }) => ({
  minHeight: '100vh',
  display: 'flex',
  alignItems: 'center',
  background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.1)} 0%, ${alpha(theme.palette.secondary.main, 0.1)} 50%, ${alpha(theme.palette.primary.main, 0.05)} 100%)`,
  position: 'relative',
  overflow: 'hidden',
  '&::before': {
    content: '""',
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    background: `radial-gradient(circle at 20% 80%, ${alpha(theme.palette.primary.main, 0.1)} 0%, transparent 50%),
                 radial-gradient(circle at 80% 20%, ${alpha(theme.palette.secondary.main, 0.1)} 0%, transparent 50%)`,
    pointerEvents: 'none',
  }
}));

const FeatureCard = styled(Card)(({ theme }) => ({
  height: '100%',
  borderRadius: theme.spacing(3),
  boxShadow: '0 8px 40px rgba(0,0,0,0.12)',
  border: `1px solid ${alpha(theme.palette.primary.main, 0.1)}`,
  background: `linear-gradient(135deg, ${alpha(theme.palette.background.paper, 0.9)} 0%, ${alpha(theme.palette.background.paper, 0.95)} 100%)`,
  backdropFilter: 'blur(20px)',
  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
  '&:hover': {
    transform: 'translateY(-8px)',
    boxShadow: '0 16px 60px rgba(0,0,0,0.15)',
  }
}));

const GradientAvatar = styled(Avatar)(({ theme }) => ({
  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  width: 72,
  height: 72,
  fontSize: '2rem',
  boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
  marginBottom: theme.spacing(2),
}));

const ActionButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.spacing(4),
  padding: theme.spacing(2, 6),
  textTransform: 'none',
  fontWeight: 700,
  fontSize: '1.1rem',
  boxShadow: '0 6px 20px rgba(0,0,0,0.15)',
  transition: 'all 0.3s ease',
  '&:hover': {
    transform: 'translateY(-3px)',
    boxShadow: '0 8px 30px rgba(0,0,0,0.2)',
  }
}));

const StatsCard = styled(Box)(({ theme }) => ({
  textAlign: 'center',
  padding: theme.spacing(3),
  borderRadius: theme.spacing(2),
  background: alpha(theme.palette.background.paper, 0.8),
  backdropFilter: 'blur(10px)',
  border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
}));

export const HomePage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const { metrics } = useSystemMetrics();

  const features = [
    {
      icon: <AutoAwesomeIcon fontSize="large" />,
      title: 'AI-Powered Analysis',
      description: 'Advanced machine learning algorithms analyze your skin with medical-grade precision, providing accurate diagnoses in seconds.',
      delay: 200
    },
    {
      icon: <MedicalServicesIcon fontSize="large" />,
      title: 'Medical-Grade Accuracy',
      description: 'Our advanced AI model is trained on extensive dermatological datasets, ensuring professional-level diagnostic accuracy.',
      delay: 400
    },
    {
      icon: <ChatIcon fontSize="large" />,
      title: 'Interactive Consultation',
      description: 'Engage with our AI chatbot for personalized follow-up questions that confirm your diagnosis through targeted medical history.',
      delay: 600
    },
    {
      icon: <HealingIcon fontSize="large" />,
      title: 'Treatment Recommendations',
      description: 'Receive personalized treatment plans with topical and systemic therapy options tailored to your specific condition.',
      delay: 800
    },
    {
      icon: <SecurityIcon fontSize="large" />,
      title: 'Privacy & Security',
      description: 'Your data is processed securely with end-to-end encryption. No images are stored permanently on our servers.',
      delay: 1000
    },
    {
      icon: <SpeedIcon fontSize="large" />,
      title: 'Instant Results',
      description: 'Get comprehensive skin analysis results in under 30 seconds, with detailed explanations and next steps.',
      delay: 1200
    }
  ];

  // Real-time system metrics instead of fake stats
  const getDisplayMetrics = () => {
    if (!metrics) {
      return [
        { value: '...', label: 'System Status', icon: <ComputerIcon />, color: 'text.secondary' },
        { value: '...', label: 'Analyses Today', icon: <CheckCircleIcon />, color: 'text.secondary' },
        { value: '...', label: 'Response Time', icon: <TimerIcon />, color: 'text.secondary' },
        { value: '...', label: 'AI Status', icon: <AutoAwesomeIcon />, color: 'text.secondary' }
      ];
    }

    return [
      { 
        value: metrics.real_time_stats.availability, 
        label: 'System Status',
        icon: <ComputerIcon />,
        color: metrics.real_time_stats.availability === 'Online' ? 'success.main' : 'warning.main'
    },
    {
        value: metrics.real_time_stats.analyses_today.toString(), 
        label: 'Analyses Today',
        icon: <CheckCircleIcon />,
        color: 'primary.main'
      },
      { 
        value: metrics.real_time_stats.response_time, 
        label: 'Avg Response Time',
        icon: <TimerIcon />,
        color: 'secondary.main'
      },
      { 
        value: getCapacity(parseInt(metrics.ai_performance.worker_threads, 10)), 
        label: 'AI Capacity',
        icon: <ElectricBoltIcon />,
        color: 'info.main'
      }
    ];
  };

  const getCapacity = (workers: number): string => {
    if (workers <= 2) return 'Standard';
    if (workers <= 4) return 'Enhanced';
    if (workers <= 6) return 'High';
    return 'Maximum';
  };

  return (
    <Box>
      {/* Hero Section */}
      <HeroSection>
        <Container maxWidth="lg" sx={{ position: 'relative', zIndex: 1 }}>
          <Grid container spacing={6} alignItems="center">
            <Grid item xs={12} md={6} sx={{ textAlign: { xs: 'center', md: 'left' } }}>
              <Fade in timeout={800}>
                <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: { xs: 'center', md: 'flex-start' } }}>
                  <Typography
                    variant="h1"
                    sx={{
                      fontSize: { xs: '2.5rem', md: '3.5rem', lg: '4rem' },
                      fontWeight: 800,
                      background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                      backgroundClip: 'text',
                      WebkitBackgroundClip: 'text',
                      WebkitTextFillColor: 'transparent',
                      mb: 3,
                      lineHeight: 1.2
                    }}
                  >
                    Advanced AI Skin Analysis
                  </Typography>
                  
                  <Typography 
                    variant="h5"
                    sx={{
                      color: 'text.secondary',
                      mb: 4,
                      fontWeight: 400,
                      lineHeight: 1.6
                    }}
                  >
                    Get professional-grade skin condition analysis powered by medical AI. 
                    Initial assessment, diagnostic confirmation through interaction, and personalized treatment plans.
                  </Typography>
                
                  <Stack direction={{ xs: 'column', sm: 'row' }} spacing={3} sx={{ mb: 4 }}>
                  <ActionButton
                    variant="contained"
                    size="large"
                      startIcon={<CameraIcon />}
                    onClick={() => navigate('/analysis')}
                      sx={{ 
                        background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                        '&:hover': {
                          background: `linear-gradient(135deg, ${theme.palette.primary.dark} 0%, ${theme.palette.secondary.dark} 100%)`,
                        }
                      }}
                    >
                      Start Analysis
                  </ActionButton>
                  </Stack>


                </Box>
              </Fade>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <Slide direction="left" in timeout={1000}>
                <Box sx={{ textAlign: 'center' }}>
              <Box 
                sx={{ 
                      width: { xs: 280, md: 400 },
                      height: { xs: 280, md: 400 },
                      mx: 'auto',
                      borderRadius: '50%',
                      background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.2)} 0%, ${alpha(theme.palette.secondary.main, 0.2)} 100%)`,
                  display: 'flex',
                      alignItems: 'center',
                  justifyContent: 'center',
                  position: 'relative',
                      '&::before': {
                        content: '""',
                    position: 'absolute',
                        inset: 20,
                    borderRadius: '50%',
                        background: `linear-gradient(135deg, ${alpha(theme.palette.background.paper, 0.9)} 0%, ${alpha(theme.palette.background.paper, 0.7)} 100%)`,
                        backdropFilter: 'blur(20px)',
                      }
                  }} 
                  >
                    <GradientAvatar sx={{ width: 120, height: 120, position: 'relative', zIndex: 1 }}>
                      <AutoAwesomeIcon sx={{ fontSize: '3rem' }} />
                    </GradientAvatar>
                  </Box>
              </Box>
              </Slide>
            </Grid>
          </Grid>
        </Container>
      </HeroSection>

      {/* Stats Section */}
      <Box sx={{ py: 8, background: alpha(theme.palette.primary.main, 0.02) }}>
        <Container maxWidth="lg">
          <Grid container spacing={4}>
            {getDisplayMetrics().map((stat, index) => (
              <Grid item xs={6} md={3} key={index}>
                <Fade in timeout={800 + index * 200}>
                  <StatsCard>
                    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 1 }}>
                      <Avatar sx={{ bgcolor: stat.color, width: 40, height: 40, mr: 1 }}>
                        {stat.icon}
                      </Avatar>
                    </Box>
                    <Typography variant="h4" sx={{ fontWeight: 800, color: stat.color, mb: 1 }}>
                      {stat.value}
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 500 }}>
                      {stat.label}
                    </Typography>
                  </StatsCard>
                </Fade>
              </Grid>
            ))}
          </Grid>
        </Container>
      </Box>

      {/* Features Section */}
      <Box sx={{ py: 12 }}>
        <Container maxWidth="lg">
          <Fade in timeout={600}>
            <Box sx={{ textAlign: 'center', mb: 8 }}>
              <Typography 
                variant="h2"
                sx={{ 
                  fontWeight: 700,
                  mb: 3,
                  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                  backgroundClip: 'text',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                }}
              >
                Why Choose DermaDetectAISkinAI?
              </Typography>
              <Typography variant="h6" color="text.secondary" sx={{ maxWidth: 800, mx: 'auto' }}>
                Experience the future of dermatological care with our cutting-edge AI technology
              </Typography>
            </Box>
          </Fade>

          <Grid container spacing={4}>
            {features.map((feature, index) => (
              <Grid item xs={12} md={6} lg={4} key={index}>
                <Slide direction="up" in timeout={feature.delay}>
                  <FeatureCard>
                    <CardContent sx={{ p: 4, textAlign: 'center', height: '100%', display: 'flex', flexDirection: 'column' }}>
                      <GradientAvatar sx={{ mx: 'auto' }}>
                        {feature.icon}
                      </GradientAvatar>
                      
                      <Typography variant="h5" sx={{ fontWeight: 600, mb: 2, flex: 0 }}>
                        {feature.title}
                    </Typography>
                      
                      <Typography variant="body1" color="text.secondary" sx={{ flex: 1, lineHeight: 1.7 }}>
                        {feature.description}
                    </Typography>
                    </CardContent>
                  </FeatureCard>
                </Slide>
                </Grid>
              ))}
            </Grid>
        </Container>
          </Box>

      {/* CTA Section */}
      <Box sx={{ 
        py: 12,
        background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.05)} 0%, ${alpha(theme.palette.secondary.main, 0.05)} 100%)`,
      }}>
        <Container maxWidth="md">
          <Fade in timeout={800}>
            <Box sx={{ textAlign: 'center' }}>
              <Typography 
                variant="h3"
                sx={{ 
                  fontWeight: 700,
                  mb: 3,
                  color: 'primary.main'
                }}
              >
                Ready to Analyze Your Skin?
              </Typography>
              
              <Typography variant="h6" color="text.secondary" sx={{ mb: 4, maxWidth: 600, mx: 'auto' }}>
                Join thousands of users who trust DermaDetectAISkinAI for accurate, instant skin condition analysis
              </Typography>

                <ActionButton
                  variant="contained"
                  size="large"
                startIcon={<CameraIcon />}
                  onClick={() => navigate('/analysis')}
                  sx={{ 
                  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                  px: 6,
                  py: 2,
                  fontSize: '1.2rem',
                    '&:hover': {
                    background: `linear-gradient(135deg, ${theme.palette.primary.dark} 0%, ${theme.palette.secondary.dark} 100%)`,
                    }
                  }}
                >
                Get Started Now
                </ActionButton>
            </Box>
          </Fade>
          </Container>
      </Box>
    </Box>
  );
}; 