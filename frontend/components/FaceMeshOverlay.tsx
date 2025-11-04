import React, { useEffect, useRef } from 'react';
import { Box } from '@mui/material';
import { styled } from '@mui/material/styles';
import { FaceMeshPoint } from '../types';

interface FaceMeshOverlayProps {
  imageUrl: string;
  faceMeshPoints: FaceMeshPoint[];
  width?: number;
  height?: number;
}

const CanvasContainer = styled(Box)(({ theme }) => ({
  position: 'relative',
  borderRadius: theme.shape.borderRadius,
  overflow: 'hidden',
  margin: '0 auto',
}));

export const FaceMeshOverlay: React.FC<FaceMeshOverlayProps> = ({
  imageUrl,
  faceMeshPoints,
  width,
  height,
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // Calculate responsive dimensions based on viewport
  const getResponsiveDimensions = () => {
    const viewportWidth = window.innerWidth;
    const viewportHeight = window.innerHeight;
    
    let canvasWidth = width || 400;
    let canvasHeight = height || 300;
    
    // Adjust dimensions based on screen size
    if (viewportWidth < 480) {
      // Mobile - smaller canvas
      canvasWidth = Math.min(viewportWidth * 0.9, 350);
      canvasHeight = canvasWidth * 0.75;
    } else if (viewportWidth < 768) {
      // Tablet - medium canvas  
      canvasWidth = Math.min(viewportWidth * 0.8, 500);
      canvasHeight = canvasWidth * 0.75;
    } else {
      // Desktop - use provided dimensions or defaults
      canvasWidth = width || Math.min(viewportWidth * 0.6, 600);
      canvasHeight = height || canvasWidth * 0.75;
    }
    
    return { width: canvasWidth, height: canvasHeight };
  };

  const { width: responsiveWidth, height: responsiveHeight } = getResponsiveDimensions();

  useEffect(() => {
    if (canvasRef.current && faceMeshPoints.length > 0) {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      
      if (!ctx) return;
      
      // Clear canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      
      // Draw image
      const img = new Image();
      img.onload = () => {
        // Calculate aspect ratio to fit image within canvas
        const aspectRatio = img.width / img.height;
        let drawWidth = canvas.width;
        let drawHeight = canvas.width / aspectRatio;
        
        if (drawHeight > canvas.height) {
          drawHeight = canvas.height;
          drawWidth = canvas.height * aspectRatio;
        }
        
        // Center image on canvas
        const offsetX = (canvas.width - drawWidth) / 2;
        const offsetY = (canvas.height - drawHeight) / 2;
        
        // Draw image
        ctx.drawImage(img, offsetX, offsetY, drawWidth, drawHeight);
        
        // Draw face mesh points
        ctx.fillStyle = 'rgba(0, 255, 255, 0.6)';
        ctx.strokeStyle = 'rgba(0, 255, 255, 0.8)';
        
        faceMeshPoints.forEach((point) => {
          const x = offsetX + point.x * drawWidth;
          const y = offsetY + point.y * drawHeight;
          
          ctx.beginPath();
          ctx.arc(x, y, 1, 0, 2 * Math.PI);
          ctx.fill();
        });
        
        // Draw connections between specific points to outline the face
        drawFaceOutline(ctx, faceMeshPoints, drawWidth, drawHeight, offsetX, offsetY);
      };
      
      img.src = imageUrl;
    }
  }, [imageUrl, faceMeshPoints, responsiveWidth, responsiveHeight]);

  const drawFaceOutline = (
    ctx: CanvasRenderingContext2D,
    points: FaceMeshPoint[],
    width: number,
    height: number,
    offsetX: number,
    offsetY: number
  ) => {
    // This is a simplified outline just for demonstration
    // In a real app, you would use the specific MediaPipe face mesh connections
    ctx.beginPath();
    ctx.lineWidth = 2;
    ctx.strokeStyle = 'rgba(0, 255, 255, 0.8)';
    
    // Just drawing a sample outline - in a real app you would use the actual mesh topology
    if (points.length > 100) {
      // Draw jawline
      for (let i = 0; i < 17; i++) {
        const x = offsetX + points[i].x * width;
        const y = offsetY + points[i].y * height;
        if (i === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      }
      
      // Draw eyebrows, eyes, nose, etc.
      // In an actual implementation, you would use the specific mesh topology
    }
    
    ctx.stroke();
  };

  return (
    <CanvasContainer sx={{ width: responsiveWidth, height: responsiveHeight }}>
      <canvas
        ref={canvasRef}
        width={responsiveWidth}
        height={responsiveHeight}
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          width: '100%',
          height: '100%',
        }}
      />
    </CanvasContainer>
  );
}; 