import { useRef, useState, useEffect, useCallback } from 'react';
import { FilesetResolver, FaceLandmarker } from '@mediapipe/tasks-vision';

// Global state tracking to prevent reinitializing during React 18 StrictMode double mounting
let isGloballyInitializing = false;
let globalFaceLandmarker: any = null;

interface UseVisionFaceLandmarkerProps {
  imageData: string | null;
}

interface UseVisionFaceLandmarkerResult {
  faceLandmarks: any[]; // Contains the landmark points
  isProcessing: boolean;
  error: string | null;
}

export const useVisionFaceLandmarker = ({ imageData }: UseVisionFaceLandmarkerProps): UseVisionFaceLandmarkerResult => {
  const [faceLandmarks, setFaceLandmarks] = useState<any[]>([]);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  
  // Use refs for internal state that shouldn't trigger re-renders
  const faceLandmarkerRef = useRef<any>(null);
  const processingRef = useRef<boolean>(false);
  const previousImageRef = useRef<string | null>(null);
  const isInitializedRef = useRef<boolean>(false);
  
  // Setup an effect ran flag to handle React 18 StrictMode double mounting
  const effectRan = useRef(false);

  // Initialize FaceLandmarker only once
  const initializeFaceLandmarker = useCallback(async () => {
    // If we already have a global instance, use it
    if (globalFaceLandmarker) {
      console.log("Using existing global FaceLandmarker instance");
      faceLandmarkerRef.current = globalFaceLandmarker;
      isInitializedRef.current = true;
      return;
    }
    
    // Prevent multiple initialization attempts
    if (isGloballyInitializing) {
      console.log("FaceLandmarker initialization already in progress");
      return;
    }
    
    isGloballyInitializing = true;
    try {
      console.log("Initializing Vision FaceLandmarker...");
      
      // Create a FaceLandmarker instance
      const filesetResolver = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.3/wasm"
      );
      
      const landmarker = await FaceLandmarker.createFromOptions(filesetResolver, {
        baseOptions: {
          modelAssetPath: `https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task`,
          delegate: "GPU"
        },
        outputFaceBlendshapes: true,
        runningMode: "IMAGE",
        numFaces: 1
      });
      
      globalFaceLandmarker = landmarker;
      faceLandmarkerRef.current = landmarker;
      isInitializedRef.current = true;
      console.log("Vision FaceLandmarker initialized successfully");
    } catch (err) {
      console.error('Failed to initialize Vision FaceLandmarker:', err);
      setError('Failed to initialize face detection');
      setIsProcessing(false);
    } finally {
      isGloballyInitializing = false;
    }
  }, []);

  // Run initialization only once when the component mounts
  useEffect(() => {
    // This handles React 18 StrictMode's double mount behavior
    if (effectRan.current === false) {
      console.log("Running FaceLandmarker initialization effect");
      initializeFaceLandmarker();
      
      // Mark effect as run during first pass
      return () => {
        effectRan.current = true;
      };
    } else {
      console.log("Skipping duplicate initialization in StrictMode");
      // If we already ran once and have a global instance, use it
      if (globalFaceLandmarker && !faceLandmarkerRef.current) {
        faceLandmarkerRef.current = globalFaceLandmarker;
        isInitializedRef.current = true;
      }
    }
    
    // This is the real cleanup that runs on actual unmount
    return () => {
      console.log("Cleaning up FaceLandmarker hook");
      // We don't actually close the global instance here to prevent issues
      // with StrictMode remounting
    };
  }, [initializeFaceLandmarker]);

  // Process new image data when it changes
  useEffect(() => {
    const processImage = async () => {
      // Skip if already processing, no image data, or FaceLandmarker not initialized
      if (processingRef.current || !imageData || !faceLandmarkerRef.current) {
        return;
      }
      
      // Skip if the image hasn't changed from the last processed one
      if (imageData === previousImageRef.current) {
        return;
      }
      
      previousImageRef.current = imageData;
      
      try {
        processingRef.current = true;
        setIsProcessing(true);
        
        // Create an image element to process
        const img = new Image();
        img.src = imageData;
        
        await img.decode();
        
        // Process the image with FaceLandmarker
        const faceLandmarkerResult = faceLandmarkerRef.current.detect(img);
        
        if (faceLandmarkerResult.faceLandmarks && faceLandmarkerResult.faceLandmarks.length > 0) {
          setFaceLandmarks(faceLandmarkerResult.faceLandmarks);
          setIsProcessing(false);
          setError(null);
        } else {
          setFaceLandmarks([]);
          setIsProcessing(false);
          setError('No face detected');
        }
      } catch (err) {
        console.error('Failed to process image with FaceLandmarker:', err);
        setError('Failed to process image with FaceLandmarker');
        setIsProcessing(false);
      } finally {
        processingRef.current = false;
      }
    };

    processImage();
  }, [imageData]);

  return { faceLandmarks, isProcessing, error };
}; 