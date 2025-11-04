import React, { createContext, useState, useContext, useEffect, ReactNode } from 'react';

interface ModelLoadingContextType {
  isModelLoaded: boolean;
  loadingProgress: number;
  loadingError: string | null;
  loadModel: () => Promise<void>;
}

const ModelLoadingContext = createContext<ModelLoadingContextType>({
  isModelLoaded: false,
  loadingProgress: 0,
  loadingError: null,
  loadModel: async () => {},
});

export const useModelLoading = () => useContext(ModelLoadingContext);

interface ModelLoadingProviderProps {
  children: ReactNode;
}

export const ModelLoadingProvider: React.FC<ModelLoadingProviderProps> = ({ children }) => {
  const [isModelLoaded, setIsModelLoaded] = useState(false);
  const [loadingProgress, setLoadingProgress] = useState(0);
  const [loadingError, setLoadingError] = useState<string | null>(null);

  const loadModel = async () => {
    try {
      setLoadingProgress(10);
      console.log('Starting to load MediaPipe FaceMesh model...');
      
      // First check if already loaded
      if ((window as any).FaceMesh) {
        console.log('MediaPipe FaceMesh is already loaded');
        setIsModelLoaded(true);
        setLoadingProgress(100);
        return;
      }
      
      // Load scripts
      const loadScript = (src: string) => {
        return new Promise<void>((resolveScript, rejectScript) => {
          const script = document.createElement('script');
          script.src = src;
          script.async = true;
          script.onload = () => {
            console.log(`Loaded script: ${src}`);
            resolveScript();
          };
          script.onerror = () => {
            console.error(`Failed to load script: ${src}`);
            rejectScript(new Error(`Failed to load script: ${src}`));
          };
          document.head.appendChild(script);
        });
      };
      
      setLoadingProgress(30);
      
      // Load required scripts
      await Promise.all([
        loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/face_mesh.js'),
        loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/drawing_utils/drawing_utils.js'),
        loadScript('https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils/camera_utils.js')
      ]);
      
      setLoadingProgress(60);
      console.log('All MediaPipe scripts loaded');
      
      // Check if FaceMesh is now available
      const waitForFaceMesh = () => {
        return new Promise<void>((resolve, reject) => {
          let attempts = 0;
          const checkInterval = setInterval(() => {
            attempts++;
            setLoadingProgress(60 + Math.min(attempts * 3, 35)); // Progress from 60 to 95%
            
            if ((window as any).FaceMesh) {
              console.log('MediaPipe FaceMesh is now available');
              clearInterval(checkInterval);
              resolve();
            } else if (attempts > 10) {
              clearInterval(checkInterval);
              reject(new Error('MediaPipe FaceMesh not loaded after multiple attempts'));
            }
          }, 500);
        });
      };
      
      await waitForFaceMesh();
      setLoadingProgress(100);
      setIsModelLoaded(true);
      
    } catch (error) {
      console.error('Error loading model:', error);
      setLoadingError(error instanceof Error ? error.message : 'Failed to load model');
      setLoadingProgress(0);
    }
  };

  const value = {
    isModelLoaded,
    loadingProgress,
    loadingError,
    loadModel,
  };

  return (
    <ModelLoadingContext.Provider value={value}>
      {children}
    </ModelLoadingContext.Provider>
  );
}; 