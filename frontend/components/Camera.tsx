import React, { useEffect, useState, useRef } from 'react';
import Webcam from 'react-webcam';
import { useCamera } from '../hooks/useCamera';
import { useVisionFaceLandmarker } from '../hooks/useVisionFaceLandmarker';
import { DrawingUtils, FaceLandmarker } from '@mediapipe/tasks-vision';
import { 
  Box, 
  Button, 
  CircularProgress, 
  Typography, 
  Paper,
  Stack,
  Container,
  useTheme 
} from '@mui/material';
import { styled } from '@mui/material/styles';
import { CameraAlt, Replay } from '@mui/icons-material';

interface CameraProps {
  onImageCapture: (imageData: string) => void;
}

const CameraContainer = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(2),
  maxWidth: '100%',
  width: '100%',
  margin: '0 auto',
  overflow: 'hidden',
  borderRadius: theme.shape.borderRadius * 3,
  boxShadow: '0 8px 24px rgba(0,0,0,0.12)',
  background: theme.palette.background.paper,
  
  // Responsive padding
  [theme.breakpoints.down('sm')]: {
    padding: theme.spacing(1.5),
    borderRadius: theme.shape.borderRadius * 2,
  },
  [theme.breakpoints.down('xs')]: {
    padding: theme.spacing(1),
    borderRadius: theme.shape.borderRadius,
  },
}));

const CameraViewport = styled(Box)(({ theme }) => ({
  position: 'relative',
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  borderRadius: theme.shape.borderRadius * 2,
  overflow: 'hidden',
  backgroundColor: '#000',
  aspectRatio: '4/3', // Default aspect ratio
  border: `2px solid ${theme.palette.primary.main}`,
  boxShadow: 'inset 0 0 10px rgba(0,0,0,0.2)',
  margin: '0 auto',
  width: '100%',
  height: '100%',
  maxWidth: '800px', // Increased for better quality
  maxHeight: '600px',
  
  [theme.breakpoints.down('md')]: {
    maxWidth: '640px',
    maxHeight: '480px',
    border: `2px solid ${theme.palette.primary.main}`,
    borderRadius: theme.shape.borderRadius * 1.5,
  },
  [theme.breakpoints.down('sm')]: {
    maxWidth: '480px',
    maxHeight: '360px',
    border: `2px solid ${theme.palette.primary.main}`,
    borderRadius: theme.shape.borderRadius,
  },
  [theme.breakpoints.down('xs')]: {
    maxWidth: '320px',
    maxHeight: '240px',
    border: `1px solid ${theme.palette.primary.main}`,
  },
}));

const CapturedImage = styled('img')({
  width: '100%',
  height: '100%',
  objectFit: 'cover', // Changed from 'contain' to 'cover' for better scaling
});

const FaceMeshCanvas = styled('canvas')({
  position: 'absolute',
  top: '50%',
  left: '50%',
  transform: 'translate(-50%, -50%)',
  pointerEvents: 'none',
  zIndex: 10,
});

const LoadingOverlay = styled(Box)(({ theme }) => ({
  position: 'absolute',
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  backgroundColor: 'rgba(0,0,0,0.7)',
  display: 'flex',
  flexDirection: 'column',
  justifyContent: 'center',
  alignItems: 'center',
}));

const ActionButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.shape.borderRadius * 4,
  padding: theme.spacing(1.2, 4),
  fontWeight: 'bold',
  textTransform: 'none',
  boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
  transition: 'transform 0.2s ease',
  minWidth: '140px', // Ensure consistent button sizes
  
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 6px 12px rgba(0,0,0,0.2)',
  },
  
  // Responsive button sizing
  [theme.breakpoints.down('sm')]: {
    padding: theme.spacing(1, 3),
    minWidth: '120px',
    fontSize: '0.875rem',
  },
  [theme.breakpoints.down('xs')]: {
    padding: theme.spacing(0.8, 2.5),
    minWidth: '100px',
    fontSize: '0.75rem',
  },
}));

const PageTitle = styled(Typography)(({ theme }) => ({
  textAlign: 'center',
  margin: theme.spacing(0, 0, 3),
  color: theme.palette.primary.main,
  fontWeight: 'bold',
  
  // Responsive font sizes
  fontSize: '2rem', // Default desktop size
  [theme.breakpoints.down('md')]: {
    fontSize: '1.75rem',
    margin: theme.spacing(0, 0, 2.5),
  },
  [theme.breakpoints.down('sm')]: {
    fontSize: '1.5rem',
    margin: theme.spacing(0, 0, 2),
  },
  [theme.breakpoints.down('xs')]: {
    fontSize: '1.25rem',
    margin: theme.spacing(0, 0, 1.5),
  },
}));

export const Camera: React.FC<CameraProps> = ({ onImageCapture }) => {
  const {
    webcamRef,
    capturedImage,
    isCameraReady,
    capturePhoto,
    retakePhoto,
    handleUserMedia,
  } = useCamera();
  const theme = useTheme();
  
  // Canvas for rendering face mesh
  const canvasRef = useRef<HTMLCanvasElement>(null);
  // State to store webcam frame for face mesh processing
  const [currentFrame, setCurrentFrame] = useState<string | null>(null);
  // State to track if face mesh detection is running
  const [isFaceMeshRunning, setIsFaceMeshRunning] = useState(true);
  // Ref to track if we're still capturing frames
  const isCapturingRef = useRef(true);
  
  // Use face landmarker hook to process current frame
  const { faceLandmarks, isProcessing, error } = useVisionFaceLandmarker({
    imageData: currentFrame,
  });

  // Effect for responsive canvas sizing
  useEffect(() => {
    const resizeCanvas = () => {
      const canvas = canvasRef.current;
      const video = webcamRef.current?.video;
      if (!canvas || !video) return;

      // Get the actual video dimensions
      const videoWidth = video.videoWidth || 1280; // Default if not ready
      const videoHeight = video.videoHeight || 960;

      // Set canvas internal dimensions to match video
      canvas.width = videoWidth;
      canvas.height = videoHeight;

      // Scale canvas display size to fit container while maintaining aspect ratio
      const viewport = canvas.parentElement;
      if (!viewport) return;

      const rect = viewport.getBoundingClientRect();
      const containerAspectRatio = rect.width / rect.height;
      const videoAspectRatio = videoWidth / videoHeight;
      
      let displayWidth, displayHeight;
      
      if (containerAspectRatio > videoAspectRatio) {
        // Container is wider than video - fit to height
        displayHeight = rect.height;
        displayWidth = displayHeight * videoAspectRatio;
      } else {
        // Container is taller than video - fit to width
        displayWidth = rect.width;
        displayHeight = displayWidth / videoAspectRatio;
      }
      
      canvas.style.width = `${displayWidth}px`;
      canvas.style.height = `${displayHeight}px`;

      console.log(`Canvas resized to match video: ${videoWidth}x${videoHeight}, display: ${displayWidth}x${displayHeight}`);
    };

    // Initial resize
    resizeCanvas();

    // Resize on window resize and orientation change
    const handleResize = () => {
      // Use a small delay to ensure the DOM has updated
      setTimeout(resizeCanvas, 100);
    };

    window.addEventListener('resize', handleResize);
    window.addEventListener('orientationchange', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('orientationchange', handleResize);
    };
  }, [isCameraReady, capturedImage, webcamRef]);

  useEffect(() => {
    console.log('Camera component mounted');
    console.log('Camera ready state:', isCameraReady);
    
    // Check if browser supports getUserMedia
    if (typeof navigator.mediaDevices !== 'undefined' && 
        typeof navigator.mediaDevices.getUserMedia === 'function') {
      console.log('getUserMedia is supported');
    } else {
      console.error('getUserMedia is not supported in this browser');
    }
    
    return () => {
      console.log('Camera component unmounting');
      setIsFaceMeshRunning(false);
    };
  }, []); // Run only on mount and unmount

  // Add additional logging when isCameraReady changes
  useEffect(() => {
    console.log(`Camera ready state changed to: ${isCameraReady}`);
    if (isCameraReady) {
      console.log('Camera is now ready, should start capturing frames');
    }
  }, [isCameraReady]);

  // Separate effect just for handling the Webcam's onUserMedia callback
  const handleCameraReady = () => {
    console.log('Webcam onUserMedia callback fired');
    handleUserMedia();
    
    // Force a small delay then start capturing
    setTimeout(() => {
      console.log('Starting face mesh after delay');
      setIsFaceMeshRunning(true);
    }, 500);
  };

  // Effect for capturing frames from webcam for face mesh processing
  useEffect(() => {
    let animationFrameId: number;
    let lastProcessTimestamp = 0;
    const processingInterval = 150; // Increased to 150ms between frames for better performance
    let frameCount = 0;
    
    // Use a ref to track whether we're still capturing frames
    
    const captureFrame = () => {
      if (!isCapturingRef.current || !isFaceMeshRunning || capturedImage) {
        console.log('Skipping frame capture: capturing stopped or image already captured');
        return;
      }
      
      if (!webcamRef.current) {
        console.log('Webcam ref not available yet');
        animationFrameId = requestAnimationFrame(captureFrame);
        return;
      }

      if (!isCameraReady) {
        animationFrameId = requestAnimationFrame(captureFrame);
        return;
      }
      
      const now = Date.now();
      if (now - lastProcessTimestamp > processingInterval) {
        try {
          const screenshot = webcamRef.current.getScreenshot();
          if (screenshot) {
            frameCount++;
            setCurrentFrame(screenshot);
            lastProcessTimestamp = now;
          }
        } catch (err) {
          console.error('Error capturing frame:', err);
        }
      }
      
      animationFrameId = requestAnimationFrame(captureFrame);
    };
    
    if (isCameraReady) {
      isCapturingRef.current = true;
      captureFrame();
    }
    
    return () => {
      isCapturingRef.current = false;
      if (animationFrameId) {
        cancelAnimationFrame(animationFrameId);
      }
    };
  }, [isCameraReady, capturedImage, webcamRef, isFaceMeshRunning]);

  // Track face detection status (removed excessive logging)

  // Effect for drawing face mesh overlay
  useEffect(() => {
    const canvas = canvasRef.current;
    const video = webcamRef.current?.video;
    if (!canvas || !video || !faceLandmarks || faceLandmarks.length === 0) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    // Clear previous drawings
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    if (faceLandmarks.length > 0) {
      // Scale the drawing context to match video dimensions
      ctx.save();
      ctx.scale(video.videoWidth, video.videoHeight);
      
      const drawingUtils = new DrawingUtils(ctx);
      
      // Use simple, consistent line widths scaled to video size
      const tesselationLineWidth = 0.5 / video.videoWidth;
      const ovalLineWidth = 1.0 / video.videoWidth;
      
      // Draw tesselation (the triangulated mesh)
      drawingUtils.drawConnectors(
        faceLandmarks[0],
        FaceLandmarker.FACE_LANDMARKS_TESSELATION,
        { color: "#FFFFFF40", lineWidth: tesselationLineWidth }
      );
      
      // Draw face oval (the outline)
      drawingUtils.drawConnectors(
        faceLandmarks[0],
        FaceLandmarker.FACE_LANDMARKS_FACE_OVAL,
        { color: "#FFFFFF80", lineWidth: ovalLineWidth }
      );

      ctx.restore();
            }
  }, [faceLandmarks, isCameraReady, webcamRef]);

  const handleSaveImage = () => {
    if (capturedImage) {
      onImageCapture(capturedImage);
    }
  };

  return (
    <Box sx={{ width: '100%' }}>
      <PageTitle variant="h4">
        Face Analysis Scanner
      </PageTitle>
      
      <CameraContainer elevation={3}>
        <CameraViewport>
          {!capturedImage ? (
            <>
              <Webcam
                audio={false}
                ref={webcamRef}
                screenshotFormat="image/jpeg"
                videoConstraints={{
                  facingMode: 'user',
                  width: { ideal: 1280 },
                  height: { ideal: 960 },
                }}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  display: 'block', // Ensure proper display
                }}
                onUserMedia={handleCameraReady}
                onUserMediaError={() => {
                  console.error('Webcam error: Could not access camera. Please make sure you have granted camera permissions.');
                  alert('Could not access the camera. Please make sure you have granted camera permissions.');
                }}
              />
              <FaceMeshCanvas ref={canvasRef} />
            </>
          ) : (
            <CapturedImage 
              src={capturedImage}
              alt="Captured"
            />
          )}

          {!isCameraReady && !capturedImage && (
            <LoadingOverlay>
              <CircularProgress color="primary" size={48} sx={{ mb: 2 }} />
              <Typography variant="subtitle1" color="white" fontWeight="bold">
                Initializing camera...
              </Typography>
            </LoadingOverlay>
          )}
          
          {error && (
            <Typography 
              variant="caption" 
              color="error" 
              position="absolute" 
              bottom={0} 
              left={0} 
              right={0} 
              textAlign="center"
              bgcolor="rgba(0,0,0,0.5)"
              padding={1}
            >
              {error}
            </Typography>
          )}
        </CameraViewport>
        
        <Stack 
          direction={{ xs: 'column', sm: 'row' }}
          spacing={{ xs: 2, sm: 3 }}
          justifyContent="center" 
          alignItems="center"
          mt={{ xs: 3, sm: 4 }}
          sx={{ width: '100%' }}
        >
          {!capturedImage ? (
            <ActionButton
              variant="contained"
              color="primary"
              size="large"
              disabled={!isCameraReady}
              onClick={capturePhoto}
              startIcon={<CameraAlt />}
            >
              Take Photo
            </ActionButton>
          ) : (
            <>
              <ActionButton
                variant="outlined"
                size="large"
                onClick={retakePhoto}
                startIcon={<Replay />}
              >
                Retake
              </ActionButton>
              <ActionButton
                variant="contained"
                color="primary"
                size="large"
                onClick={handleSaveImage}
              >
                Use Photo
              </ActionButton>
            </>
          )}
        </Stack>
        
        <Typography variant="body2" color="text.secondary" sx={{ mt: 3, textAlign: 'center' }}>
          Position your face in the center of the frame for best results.
        </Typography>
      </CameraContainer>
    </Box>
  );
}; 