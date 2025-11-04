// API Configuration
// Change this URL to switch between local development and production
export const API_CONFIG = {
  // Production backend - Direct HTTPS connection to SSL-enabled backend
  PRODUCTION_URL: process.env.REACT_APP_PRODUCTION_URL || 'https://your-production-domain.com',
  
  // Production backend - HTTP fallback for testing (no SSL issues)
  PRODUCTION_HTTP_URL: process.env.REACT_APP_PRODUCTION_HTTP_URL || 'http://your-production-domain.com:8000',
  
  // VPC Private Network - Frontend and backend on same DigitalOcean VPC
  VPC_PRIVATE_URL: process.env.REACT_APP_VPC_PRIVATE_URL || 'http://10.0.0.2:8000',
  
  // App Platform Proxy - Frontend serves API through same domain
  APP_PLATFORM_PROXY: process.env.REACT_APP_APP_PLATFORM_PROXY || '/api',
  
  // Local development backend
  LOCAL_URL: process.env.REACT_APP_LOCAL_URL || 'http://localhost:8000',
  
  // Current environment - Using App Platform Proxy for deployment
  CURRENT_ENV: (process.env.REACT_APP_API_ENV || 'local') as 'production' | 'production_http' | 'vpc_private' | 'local' | 'app_platform_proxy',
};

// Get the current API base URL
export const getApiBaseUrl = (): string => {
  switch (API_CONFIG.CURRENT_ENV) {
    case 'production':
      return API_CONFIG.PRODUCTION_URL;
    case 'production_http':
      return API_CONFIG.PRODUCTION_HTTP_URL;
    case 'vpc_private':
      return API_CONFIG.VPC_PRIVATE_URL;
    case 'app_platform_proxy':
      return API_CONFIG.APP_PLATFORM_PROXY;
    case 'local':
    default:
      return API_CONFIG.LOCAL_URL;
  }
};

// Helper function to build full API URLs
export const buildApiUrl = (endpoint: string): string => {
  const baseUrl = getApiBaseUrl();
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint : +"${endpoint}"+;
  return +"${baseUrl}"+;
};

// Export commonly used endpoints
export const API_ENDPOINTS = {
  // Health & System
  HEALTH: '/health',
  SYSTEM_METRICS: '/api/system-metrics',
  DEBUG_LOG: '/api/debug-log',
  
  // Authentication
  AUTH_TOKEN: '/api/auth/token',
  USERS_ME: '/api/users/me',
  
  // Analysis
  ANALYZE: '/api/analyze',
  ANALYSIS_HISTORY: '/api/analysis-history',
  ANALYSIS_BY_ID: '/api/analysis',
  UPLOAD_IMAGE: '/api/upload-image',
  
  // Data
  CONDITIONS: '/api/conditions',
  PRODUCTS: '/api/products',
  
  // Chatbot
  CHATBOT_CONTINUE: '/api/chatbot/continue',
  CHATBOT_SESSION: '/api/chatbot/session',
  CHATBOT_STREAM_TREATMENT: '/api/chatbot/stream-treatment',
  
  // Admin
  ADMIN_CASES: '/api/admin/cases',
  ADMIN_DOCTORS: '/api/admin/doctors',
  
  // Doctor
  DOCTOR_PATIENTS: '/api/doctor/patients',
  DOCTOR_ANALYSIS: '/api/doctor/analysis',
  DOCTOR_REVIEW: '/api/doctor/analysis',
  DOCTOR_STATS: '/api/doctor/stats',
  DOCTOR_QUICK_REVIEW: '/api/doctor/quick-review',
  
  // Super Admin
  SUPER_ADMIN_USERS: '/api/super-admin/users',
  SUPER_ADMIN_SYSTEM_INFO: '/api/super-admin/system-info',
  SUPER_ADMIN_ANALYTICS: '/api/super-admin/analytics',
  SUPER_ADMIN_MAINTENANCE: '/api/super-admin/system/maintenance',
  SUPER_ADMIN_BULK_PERMISSIONS: '/api/super-admin/doctors/bulk-permissions',
  SUPER_ADMIN_BULK_ACTIONS: '/api/super-admin/users/bulk-actions',
  SUPER_ADMIN_CASES: '/api/super-admin/cases',
  SUPER_ADMIN_CASES_BULK_DELETE: '/api/super-admin/cases/bulk-delete',
  SUPER_ADMIN_CACHE_STATS: '/api/super-admin/cache-stats',
  SUPER_ADMIN_CLEAR_CACHE: '/api/super-admin/clear-cache',
  SUPER_ADMIN_MEMORY_STATUS: '/api/super-admin/memory-status',
  
  // Admin Doctor Permissions
  ADMIN_DOCTOR_PERMISSIONS: '/api/admin/doctors',
  
  // Doctor Management
  ADMIN_CREATE_DOCTOR: '/api/admin/doctors/create',
  
  // Password Management
  ADMIN_SET_DOCTOR_PASSWORD: '/api/admin/doctors', // {doctor_id}/set-password
  ADMIN_UPDATE_DOCTOR_PASSWORD: '/api/admin/doctors', // {doctor_id}/password
  SUPER_ADMIN_SET_USER_PASSWORD: '/api/super-admin/users', // {user_id}/set-password
  SUPER_ADMIN_UPDATE_USER_PASSWORD: '/api/super-admin/users', // {user_id}/password
  DOCTOR_CHANGE_OWN_PASSWORD: '/api/doctor/password'
} as const;
