import React, { useEffect, useRef } from 'react';
import { Box } from '@mui/material';
import { styled } from '@mui/material/styles';
import { createHeatmapOverlay } from '../utils/heatmapUtils';
import { HeatmapData } from '../services/api';

interface HeatmapViewerProps {
  heatmapData: HeatmapData;
  imageData: string;
  width?: number;
  height?: number;
}

const HeatmapContainer = styled(Box)(({ theme }) => ({
  position: 'relative',
  borderRadius: theme.shape.borderRadius * 2,
  overflow: 'hidden',
  margin: '0 auto',
  boxShadow: '0 8px 24px rgba(0, 0, 0, 0.15)',
  border: `1px solid ${theme.palette.divider}`,
}));

const ImageLayer = styled('img')({
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  objectFit: 'cover',
  zIndex: 1,
});

const HeatmapLayer = styled(Box)({
  position: 'absolute',
  top: 0,
  left: 0,
  width: '100%',
  height: '100%',
  zIndex: 2,
  opacity: 0.85,
  mixBlendMode: 'screen',
});

export const HeatmapViewer: React.FC<HeatmapViewerProps> = ({
  heatmapData,
  imageData,
  width = 400,
  height = 300,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);
  const heatmapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (
      containerRef.current && 
      imgRef.current && 
      heatmapRef.current && 
      heatmapData.points.length > 0
    ) {
      const img = imgRef.current;
      
      console.log('HeatmapViewer received:', {
        imageDataStart: imageData.substring(0, 30),
        points: heatmapData.points.length,
        intensities: heatmapData.intensities.length,
        width, 
        height
      });
      
      // Once image is loaded, create the heatmap overlay
      const handleImageLoad = () => {
        if (heatmapRef.current) {
          console.log('Creating heatmap overlay');
          // Create heatmap overlay
          createHeatmapOverlay(
            heatmapRef.current,
            width,
            height,
            heatmapData.points,
            heatmapData.intensities
          );
          console.log('Heatmap overlay created');
        }
      };
      
      if (img.complete) {
        handleImageLoad();
      } else {
        img.onload = handleImageLoad;
      }
    }
  }, [imageData, heatmapData, width, height]);

  // Ensure the imageData is properly formatted
  const imageUrl = imageData.startsWith('data:') 
    ? imageData 
    : `data:image/jpeg;base64,${imageData}`;

  return (
    <HeatmapContainer 
      ref={containerRef}
      sx={{ width, height }}
    >
      <ImageLayer
        ref={imgRef}
        src={imageUrl}
        alt="Skin analysis"
      />
      <HeatmapLayer ref={heatmapRef} />
    </HeatmapContainer>
  );
}; 