import { useState, useEffect } from 'react';
import { buildApiUrl, API_ENDPOINTS } from '../config/api';

// Import the API service instead of using raw axios
import apiService from '../services/api';

export interface SystemMetrics {
  system_health: {
    cpu_usage: string;
    memory_usage: string;
    gpu_memory: string;
    uptime: string;
  };
  ai_performance: {
    model_status: string;
    avg_inference_time: string;
    total_analyses: number;
    worker_threads: string;
  };
  real_time_stats: {
    analyses_today: number;
    system_load: string;
    response_time: string;
    availability: string;
  };
}

export const useSystemMetrics = () => {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchMetrics = async () => {
    try {
      console.log('🔍 METRICS DEBUG - Calling:', buildApiUrl(API_ENDPOINTS.SYSTEM_METRICS));
      
      // Use the main API service which has SSL configuration
      const response = await apiService.getSystemMetrics();
      
      console.log('🔍 METRICS DEBUG - Response:', response);
      
      if (response.success) {
        setMetrics(response.data);
        setError(null);
      } else {
        setError(response.error || 'Failed to fetch metrics');
      }
    } catch (err: any) {
      setError('Network error while fetching metrics');
      console.error('Error fetching system metrics:', err);
      console.error('Error response:', err.response?.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
    
    const interval = setInterval(fetchMetrics, 5000); // Default refresh interval
    
    return () => clearInterval(interval);
  }, []); // Removed refreshInterval from dependency array as it's no longer a parameter

  return { metrics, loading, error, refetch: fetchMetrics };
}; 