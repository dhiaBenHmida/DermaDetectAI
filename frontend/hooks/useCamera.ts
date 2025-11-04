import { useState, useRef, useCallback, useEffect } from 'react';
import Webcam from 'react-webcam';

interface UseCameraProps {
  facingMode?: 'user' | 'environment';
}

interface UseCameraReturn {
  webcamRef: React.RefObject<Webcam | null>;
  capturedImage: string | null;
  isCameraReady: boolean;
  capturePhoto: () => void;
  retakePhoto: () => void;
  handleUserMedia: () => void;
}

export const useCamera = ({ facingMode = 'user' }: UseCameraProps = {}): UseCameraReturn => {
  const webcamRef = useRef<Webcam | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [isCameraReady, setIsCameraReady] = useState<boolean>(false);
  const isInitializedRef = useRef<boolean>(false);

  useEffect(() => {
    // Check camera permissions
    const checkCameraPermissions = async () => {
      try {
        console.log('Checking camera permissions...');
        // Just check if we can access the camera
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        
        console.log('Camera permissions granted');
        // If successful, we'll close it right away as the webcam component will reopen it
        stream.getTracks().forEach(track => track.stop());
      } catch (error) {
        console.error('Camera permission error:', error);
      }
    };
    
    checkCameraPermissions();
  }, []);

  const handleUserMedia = useCallback(() => {
    console.log('Camera is ready');
    
    // Check if we can actually get screenshots to confirm readiness
    if (webcamRef.current) {
      try {
        // Try to get a screenshot to verify the webcam is fully initialized
        const testScreenshot = webcamRef.current.getScreenshot();
        if (testScreenshot) {
          console.log('Webcam can take screenshots - fully initialized');
          isInitializedRef.current = true;
          setIsCameraReady(true);
        } else {
          console.log('Webcam onUserMedia called but cannot take screenshots yet');
          // Wait a bit and try again
          setTimeout(() => {
            if (webcamRef.current && !isInitializedRef.current) {
              const retryScreenshot = webcamRef.current.getScreenshot();
              if (retryScreenshot) {
                console.log('Webcam can now take screenshots - fully initialized');
                isInitializedRef.current = true;
                setIsCameraReady(true);
              } else {
                console.error('Still cannot take screenshots - something might be wrong with the webcam');
              }
            }
          }, 1000);
        }
      } catch (err) {
        console.error('Error taking test screenshot:', err);
        // Set as ready anyway as this might be a temporary issue
        setIsCameraReady(true);
      }
    } else {
      console.log('Webcam ref not available yet');
      setIsCameraReady(true);
    }
  }, []);

  const capturePhoto = useCallback(() => {
    if (webcamRef.current) {
      console.log('Capturing photo...');
      try {
        const imageSrc = webcamRef.current.getScreenshot();
        if (imageSrc) {
          console.log('Photo captured successfully');
          setCapturedImage(imageSrc);
        } else {
          console.error('Failed to capture image - screenshot returned null');
        }
      } catch (err) {
        console.error('Error capturing photo:', err);
      }
    } else {
      console.error('Webcam ref not available - cannot capture photo');
    }
  }, [webcamRef]);

  const retakePhoto = useCallback(() => {
    console.log('Retaking photo');
    setCapturedImage(null);
  }, []);

  return {
    webcamRef,
    capturedImage,
    isCameraReady,
    capturePhoto,
    retakePhoto,
    handleUserMedia,
  };
}; 