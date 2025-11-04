import h337 from 'heatmap.js';
import { FaceMeshPoint } from '../types';

export const generateHeatmapConfig = (
  width: number,
  height: number,
  points: FaceMeshPoint[],
  intensities: number[]
) => {
  console.log('Generating heatmap config:', { width, height, pointsCount: points.length, intensitiesCount: intensities.length });
  
  // Scale points to canvas dimensions and ensure they're within bounds
  const scaledData = points.map((point, idx) => {
    // Ensure points are within the valid range of 0-1
    const x = Math.max(0, Math.min(1, point.x));
    const y = Math.max(0, Math.min(1, point.y));
    
    // Map to pixel dimensions
    return {
      x: Math.floor(x * width),
      y: Math.floor(y * height),
      value: intensities[idx] || 0.5,
      radius: 30 + (intensities[idx] * 20 || 0), // Dynamic radius based on intensity
    };
  });

  console.log('Scaled data sample:', scaledData.slice(0, 3));

  return {
    container: document.createElement('div'), // This is a placeholder, will be replaced when creating actual heatmap
    radius: 30,
    maxOpacity: 0.9,
    minOpacity: 0.3,
    blur: 0.85,
    gradient: {
      0.2: 'rgba(0, 0, 255, 0.8)',
      0.4: 'rgba(0, 255, 255, 0.8)',
      0.6: 'rgba(0, 255, 0, 0.8)',
      0.8: 'rgba(255, 255, 0, 0.9)',
      1.0: 'rgba(255, 0, 0, 1.0)'
    },
    width,
    height,
    data: {
      max: 1,
      data: scaledData
    }
  };
};

export const createHeatmapOverlay = (
  container: HTMLDivElement,
  width: number,
  height: number,
  points: FaceMeshPoint[],
  intensities: number[]
) => {
  console.log('Creating heatmap overlay:', { 
    containerExists: !!container, 
    width, 
    height, 
    pointsCount: points.length, 
    intensitiesCount: intensities.length 
  });

  // Clear existing content
  container.innerHTML = '';
  
  // Set explicit dimensions and positioning
  container.style.width = `${width}px`;
  container.style.height = `${height}px`;
  container.style.position = 'absolute';
  container.style.top = '0';
  container.style.left = '0';
  container.style.zIndex = '2';
  container.style.pointerEvents = 'none'; // Allow clicking through the heatmap

  const config = generateHeatmapConfig(width, height, points, intensities);
  config.container = container;

  try {
    const heatmapInstance = h337.create(config);
    console.log('Heatmap instance created successfully');
    
    // Force heatmap repaint
    setTimeout(() => {
      if (heatmapInstance) {
        heatmapInstance.repaint();
        console.log('Heatmap repainted');
      }
    }, 100);
    
    return heatmapInstance;
  } catch (error) {
    console.error('Error creating heatmap:', error);
    return null;
  }
}; 