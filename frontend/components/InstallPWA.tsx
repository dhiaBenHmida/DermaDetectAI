import React, { useEffect, useState } from 'react';
import { 
  Button, 
  Dialog, 
  DialogActions, 
  DialogContent, 
  DialogTitle, 
  Typography, 
  Box,
  Paper,
  Snackbar,
  Alert,
  styled,
  Slide,
  IconButton
} from '@mui/material';
import { TransitionProps } from '@mui/material/transitions';
import { Add as AddIcon, Close as CloseIcon, GetApp as GetAppIcon } from '@mui/icons-material';

// Animation for the dialog
const Transition = React.forwardRef(function Transition(
  props: TransitionProps & {
    children: React.ReactElement;
  },
  ref: React.Ref<unknown>,
) {
  return <Slide direction="up" ref={ref} {...props} />;
});

// Styled components
const InstallButton = styled(Button)(({ theme }) => ({
  marginTop: theme.spacing(2),
  fontWeight: 'bold',
  borderRadius: theme.shape.borderRadius * 2,
  boxShadow: '0 4px 8px rgba(0,0,0,0.1)',
  padding: theme.spacing(1, 3),
}));

const InstallCard = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(2),
  borderRadius: theme.shape.borderRadius * 2,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  marginTop: theme.spacing(2),
  marginBottom: theme.spacing(2),
  boxShadow: '0 2px 8px rgba(0,0,0,0.08)',
  position: 'relative',
  overflow: 'hidden',
}));

const AppIconContainer = styled(Box)(({ theme }) => ({
  backgroundColor: theme.palette.primary.main,
  width: 50,
  height: 50,
  borderRadius: '12px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: 'white',
  marginRight: theme.spacing(2),
}));

// Logic for handling PWA installation
export const InstallPWA: React.FC = () => {
  // State for PWA installation dialog
  const [isOpen, setIsOpen] = useState(false);
  // State for deferral notification
  const [showDeferral, setShowDeferral] = useState(false);
  // State to track if app is installed
  const [isInstalled, setIsInstalled] = useState(false);
  // Event for install
  const [deferredPrompt, setDeferredPrompt] = useState<any>(null);
  // State to track if the app is already running as a PWA
  const [isPWA, setIsPWA] = useState(false);

  // Check if the app is already running as a PWA
  useEffect(() => {
    // If in standalone mode or display-mode is standalone, it's already a PWA
    const isInStandaloneMode = window.matchMedia('(display-mode: standalone)').matches || 
                              (window.navigator as any).standalone || 
                              document.referrer.includes('android-app://');
    
    setIsPWA(isInStandaloneMode);
    
    // Also check for installed apps
    if ('getInstalledRelatedApps' in navigator) {
      (navigator as any).getInstalledRelatedApps().then((apps: any[]) => {
        if (apps && apps.length > 0) {
          setIsInstalled(true);
        }
      }).catch((err: Error) => {
        console.log('Error checking installed apps:', err);
      });
    }
  }, []);

  // Listen for the beforeinstallprompt event
  useEffect(() => {
    const handleBeforeInstallPrompt = (e: Event) => {
      // Prevent Chrome 67 and earlier from automatically showing the prompt
      e.preventDefault();
      // Stash the event so it can be triggered later.
      setDeferredPrompt(e);
      // Update UI to notify the user they can add to home screen
      setIsOpen(true);
    };

    window.addEventListener('beforeinstallprompt', handleBeforeInstallPrompt);

    // Check if the app was recently installed
    window.addEventListener('appinstalled', () => {
      // Log install to analytics
      console.log('PWA was installed');
      setIsInstalled(true);
      setIsOpen(false);
    });

    return () => {
      window.removeEventListener('beforeinstallprompt', handleBeforeInstallPrompt);
      window.removeEventListener('appinstalled', () => console.log('PWA was installed'));
    };
  }, []);

  // Handle install action
  const handleInstallClick = () => {
    if (!deferredPrompt) {
      console.log('No installation prompt available');
      return;
    }

    // Show the install prompt
    deferredPrompt.prompt();
    
    // Wait for the user to respond to the prompt
    deferredPrompt.userChoice.then((choiceResult: { outcome: string }) => {
      if (choiceResult.outcome === 'accepted') {
        console.log('User accepted the install prompt');
        setIsInstalled(true);
      } else {
        console.log('User dismissed the install prompt');
      }
      // Clear the saved prompt since it can't be used again
      setDeferredPrompt(null);
      setIsOpen(false);
    });
  };

  // Handle dialog close
  const handleClose = () => {
    setIsOpen(false);
    setShowDeferral(true);
  };

  // Don't show if already a PWA or installed
  if (isPWA || isInstalled) {
    return null;
  }

  return (
    <>
      <Dialog
        open={isOpen}
        TransitionComponent={Transition}
        keepMounted
        onClose={handleClose}
        aria-labelledby="install-pwa-dialog-title"
        aria-describedby="install-pwa-dialog-description"
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle id="install-pwa-dialog-title">
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <Typography variant="h6">Install DermaDetectAI App</Typography>
            <IconButton edge="end" aria-label="close" onClick={handleClose} size="large">
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        
        <DialogContent>
          <InstallCard>
            <Box display="flex" alignItems="center">
              <AppIconContainer>
                <GetAppIcon />
              </AppIconContainer>
              <Box>
                <Typography variant="subtitle1" fontWeight="bold">DermaDetectAI</Typography>
                <Typography variant="body2" color="textSecondary">Skin AI</Typography>
              </Box>
            </Box>
            <AddIcon color="primary" />
          </InstallCard>
          
          <Typography variant="body2" id="install-pwa-dialog-description" gutterBottom>
            Install DermaDetectAI Skin AI on your device for faster access and offline use. No app store required!
          </Typography>
          
          <Box sx={{ mt: 2 }}>
            <Typography variant="body2">
              <b>Benefits:</b>
            </Typography>
            <Typography variant="body2" component="ul" sx={{ pl: 2 }}>
              <li>Use without internet connection</li>
              <li>Faster loading experience</li>
              <li>Full-screen experience without browser UI</li>
              <li>Desktop shortcut for instant access</li>
            </Typography>
          </Box>
        </DialogContent>
        
        <DialogActions sx={{ flexDirection: 'column', p: 2 }}>
          <InstallButton 
            variant="contained" 
            color="primary" 
            fullWidth 
            startIcon={<GetAppIcon />}
            onClick={handleInstallClick}
          >
            Install Now
          </InstallButton>
          <Button 
            variant="text" 
            color="inherit"
            fullWidth 
            onClick={handleClose}
            sx={{ mt: 1 }}
          >
            Not Now
          </Button>
        </DialogActions>
      </Dialog>
      
      <Snackbar 
        open={showDeferral} 
        autoHideDuration={6000} 
        onClose={() => setShowDeferral(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={() => setShowDeferral(false)} severity="info" sx={{ width: '100%' }}>
          You can install DermaDetectAI later from the browser menu
        </Alert>
      </Snackbar>
    </>
  );
}; 