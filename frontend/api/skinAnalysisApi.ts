import axios, { AxiosInstance } from 'axios';
import { ApiResponse } from '../types';
import { getApiBaseUrl, API_ENDPOINTS } from '../config/api';
import { getSSLAgentConfig, SSL_CONFIG } from '../config/ssl-certificate';

// Create a configured axios instance with SSL certificate support
const createAxiosInstance = (): AxiosInstance => {
  const baseURL = getApiBaseUrl();
  const sslConfig = getSSLAgentConfig();
  
  const instance = axios.create({
    baseURL,
    timeout: 300000, // 5 minutes for AI processing
    ...sslConfig,
    // Additional headers for better compatibility
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  });

  // Add request interceptor for HTTPS endpoints
  instance.interceptors.request.use(
    (config) => {
      // For HTTPS requests to our backend, add custom headers
      if (config.baseURL?.includes('https://159.89.123.4')) {
        config.headers['X-SSL-Certificate-Accepted'] = 'true';
        config.headers['X-Backend-Host'] = SSL_CONFIG.BACKEND_HOST;
      }
      return config;
    },
    (error) => Promise.reject(error)
  );

  // Add response interceptor for better error handling
  instance.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.code === 'CERT_AUTHORITY_INVALID' || error.code === 'SELF_SIGNED_CERT_IN_CHAIN') {
        console.warn('SSL Certificate warning - using self-signed certificate for backend');
      }
      return Promise.reject(error);
    }
  );

  return instance;
};

// Use centralized API configuration with SSL support
const apiClient = createAxiosInstance();

export const analyzeImage = async (imageData: string): Promise<ApiResponse> => {
  try {
    const response = await apiClient.post(API_ENDPOINTS.ANALYZE, {
      image: imageData,
    });
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error)) {
      // Handle SSL-specific errors gracefully
      if (error.code === 'CERT_AUTHORITY_INVALID') {
        return {
          success: false,
          error: 'SSL Certificate validation failed. Please ensure the backend certificate is trusted.',
        };
      }
      
      return {
        success: false,
        error: error.response?.data?.message || 'Failed to analyze image',
      };
    }
    return {
      success: false,
      error: 'An unexpected error occurred',
    };
  }
};

export const getMockAnalysisResult = (): ApiResponse => {
  // This function is for development purposes only
  return {
    success: true,
    data: {
      conditions: [
        {
          name: 'Acne',
          probability: 0.85,
          description: 'Inflammatory skin condition with pimples and lesions',
          recommendations: [
            'Use a gentle cleanser twice daily',
            'Apply benzoyl peroxide spot treatment',
            'Avoid touching your face frequently'
          ],
          severity: 'medium',
          affectedAreas: [
            { x: 0.4, y: 0.3 },
            { x: 0.6, y: 0.35 },
            { x: 0.55, y: 0.4 }
          ]
        },
        {
          name: 'Dryness',
          probability: 0.7,
          description: 'Skin lacking moisture and natural oils',
          recommendations: [
            'Use a hydrating moisturizer',
            'Drink more water',
            'Consider a humidifier in your room'
          ],
          severity: 'low',
          affectedAreas: [
            { x: 0.3, y: 0.5 },
            { x: 0.7, y: 0.5 }
          ]
        }
      ],
      heatmapData: {
        points: Array.from({ length: 100 }, () => ({
          x: Math.random(),
          y: Math.random()
        })),
        intensities: Array.from({ length: 100 }, () => Math.random())
      },
      originalImage: 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2Q==',
      processedImage: 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEAYABgAAD/2Q==',
      summary: 'Analysis shows mild to moderate acne on the cheeks and forehead, along with some dryness around the nose and chin areas.'
    }
  };
}; 