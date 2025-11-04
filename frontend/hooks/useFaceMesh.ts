import { useRef, useState, useEffect, useCallback } from 'react';
import * as facemesh from '@mediapipe/face_mesh';
import { FaceMeshPoint } from '../types';

// Import tesselation connections from MediaPipe
// These represent the triangulation pattern used by MediaPipe's Face Landmarker
const FACE_LANDMARKS_TESSELATION = [
  [127, 34], [34, 139], [139, 127], [11, 0], [0, 37], [37, 11],
  [232, 231], [231, 120], [120, 232], [72, 37], [37, 39], [39, 72],
  [128, 121], [121, 47], [47, 128], [232, 121], [121, 128], [128, 232],
  [104, 69], [69, 67], [67, 104], [175, 171], [171, 148], [148, 175],
  [118, 50], [50, 101], [101, 118], [73, 39], [39, 40], [40, 73],
  [9, 151], [151, 108], [108, 9], [48, 115], [115, 131], [131, 48],
  [194, 204], [204, 211], [211, 194], [74, 40], [40, 185], [185, 74],
  [80, 42], [42, 183], [183, 80], [40, 92], [92, 186], [186, 40],
  [230, 229], [229, 118], [118, 230], [202, 212], [212, 214], [214, 202],
  [83, 18], [18, 17], [17, 83], [76, 61], [61, 146], [146, 76],
  [160, 29], [29, 30], [30, 160], [56, 157], [157, 173], [173, 56],
  [106, 204], [204, 194], [194, 106], [135, 214], [214, 192], [192, 135],
  [187, 205], [205, 201], [201, 187], [191, 208], [208, 209], [209, 191],
  [114, 216], [216, 213], [213, 114], [124, 46], [46, 91], [91, 124],
  [22, 165], [165, 23], [23, 22], [65, 43], [43, 45], [45, 65],
  [49, 131], [131, 134], [134, 49], [236, 134], [134, 51], [51, 236],
  [207, 171], [171, 175], [175, 207], [187, 107], [107, 205], [205, 187],
  [164, 167], [167, 165], [165, 164], [123, 147], [147, 116], [116, 123],
  [41, 72], [72, 128], [128, 41], [126, 192], [192, 233], [233, 126],
  [105, 97], [97, 105], [177, 99], [99, 177], [69, 79], [79, 69],
  [133, 219], [219, 57], [57, 133], [132, 144], [144, 172], [172, 132],
  [168, 142], [142, 151], [151, 168], [148, 136], [136, 175], [175, 148]
];

// Add face oval landmarks for improved outline rendering
const FACE_LANDMARKS_FACE_OVAL = [
  10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
  397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
  172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109
];

interface UseFaceMeshProps {
  imageData: string | null;
}

interface UseFaceMeshResult {
  faceMeshPoints: FaceMeshPoint[];
  isProcessing: boolean;
  error: string | null;
  tesselation: number[][]; // Added tesselation information
  faceOval: number[]; // Added face oval information
}

export const useFaceMesh = ({ imageData }: UseFaceMeshProps): UseFaceMeshResult => {
  const [faceMeshPoints, setFaceMeshPoints] = useState<FaceMeshPoint[]>([]);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  
  // Use refs for internal state that shouldn't trigger re-renders
  const faceMeshRef = useRef<any>(null);
  const processingRef = useRef<boolean>(false);
  const previousImageRef = useRef<string | null>(null);
  const isInitializingRef = useRef<boolean>(false);
  const isInitializedRef = useRef<boolean>(false);

  // Initialize FaceMesh only once
  const initializeFaceMesh = useCallback(async () => {
    // Prevent multiple initialization attempts
    if (isInitializingRef.current || isInitializedRef.current || faceMeshRef.current) {
      return;
    }
    
    isInitializingRef.current = true;
    try {
      console.log("Initializing FaceMesh...");
      
      // Try to get the FaceMesh constructor from either the module or the window global
      const FaceMeshConstructor = 
        facemesh.FaceMesh || 
        (window as any).FaceMesh;
      
      if (!FaceMeshConstructor) {
        throw new Error('FaceMesh constructor is not available');
      }
      
      const mesh = new FaceMeshConstructor({
        locateFile: (file: string) => {
          return `https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/${file}`;
        }
      });

      mesh.setOptions({
        maxNumFaces: 1,
        refineLandmarks: true,
        minDetectionConfidence: 0.5,
        minTrackingConfidence: 0.5
      });

      mesh.onResults((results: any) => {
        processingRef.current = false;
        
        console.log('FaceMesh results received:', results);
        
        if (results.multiFaceLandmarks && results.multiFaceLandmarks.length > 0) {
          console.log(`Face detected with ${results.multiFaceLandmarks[0].length} landmarks`);
          const points: FaceMeshPoint[] = results.multiFaceLandmarks[0].map((point: any) => ({
            x: point.x,
            y: point.y,
            z: point.z
          }));
          
          // Expand the landmark points outward to better cover the full face
          const expandedPoints = expandFacialLandmarks(points);
          
          setFaceMeshPoints(expandedPoints);
          setIsProcessing(false);
          setError(null);
        } else {
          // No face detected - clear previous points and error
          setFaceMeshPoints([]);
          setError(null); // Remove the mock face warning message
        }
      });

      faceMeshRef.current = mesh;
      isInitializedRef.current = true;
      console.log("FaceMesh initialized successfully");
    } catch (err) {
      console.error('Failed to initialize FaceMesh:', err);
      setError('Failed to initialize face detection');
      setIsProcessing(false);
    } finally {
      isInitializingRef.current = false;
    }
  }, []);

  // Run initialization only once when the component mounts
  useEffect(() => {
    initializeFaceMesh();
    
    // Cleanup on unmount
    return () => {
      if (faceMeshRef.current) {
        faceMeshRef.current.close();
        faceMeshRef.current = null;
      }
      isInitializedRef.current = false;
    };
  }, [initializeFaceMesh]);

  // Process new image data when it changes
  useEffect(() => {
    const processFaceMesh = async () => {
      // Skip if already processing, no image data, or faceMesh not initialized
      if (processingRef.current || !imageData || !faceMeshRef.current) {
        if (!imageData) {
          console.log('No image data to process');
        } else if (processingRef.current) {
          console.log('Already processing an image, skipping');
        } else if (!faceMeshRef.current) {
          console.log('FaceMesh not initialized yet');
        }
        return;
      }
      
      // Skip if the image hasn't changed from the last processed one
      if (imageData === previousImageRef.current) {
        console.log('Same image as before, skipping');
        return;
      }
      
      previousImageRef.current = imageData;
      
      try {
        processingRef.current = true;
        setIsProcessing(true);
        console.log('Processing image with FaceMesh...');
        
        // Create an image element to process
        const img = new Image();
        img.src = imageData;
        
        await img.decode();
        console.log('Image decoded, sending to FaceMesh');
        
        // Process the image with FaceMesh
        await faceMeshRef.current.send({ image: img });
        console.log('Image sent to FaceMesh for processing');
      } catch (err) {
        console.error('Failed to process image with FaceMesh:', err);
        setError('Failed to process image with FaceMesh');
        setIsProcessing(false);
        processingRef.current = false;
      }
    };

    processFaceMesh();
  }, [imageData]);

  // Helper function to expand facial landmarks for better face coverage
  const expandFacialLandmarks = (points: FaceMeshPoint[]): FaceMeshPoint[] => {
    if (points.length === 0) return points;
    
    // Find the face bounds to help with scaling
    let minX = 1, maxX = 0, minY = 1, maxY = 0;
    for (const point of points) {
      minX = Math.min(minX, point.x);
      maxX = Math.max(maxX, point.x);
      minY = Math.min(minY, point.y);
      maxY = Math.max(maxY, point.y);
    }
    
    // Calculate the center of the face
    const centerX = (minX + maxX) / 2;
    const centerY = (minY + maxY) / 2;
    
    // Expand points outward from center by 10%
    const scalingFactor = 1.1;
    
    return points.map(point => ({
      x: centerX + (point.x - centerX) * scalingFactor,
      y: centerY + (point.y - centerY) * scalingFactor,
      z: point.z
    }));
  };

  return { 
    faceMeshPoints, 
    isProcessing, 
    error,
    tesselation: FACE_LANDMARKS_TESSELATION,
    faceOval: FACE_LANDMARKS_FACE_OVAL
  };
}; 