import axios from 'axios';
import { getApiBaseUrl, API_ENDPOINTS } from '../config/api';
import { getSSLAgentConfig, SSL_CONFIG } from '../config/ssl-certificate';
import { ChatbotQuestions } from '../types';

// Create API instance with SSL certificate support
const createApiInstance = () => {
  const baseURL = getApiBaseUrl();
  const sslConfig = getSSLAgentConfig();
  
  const instance = axios.create({
    baseURL,
    timeout: 150000, // 2.5 minutes timeout (increased from unlimited)
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json'
    },
    ...sslConfig,
  });

  // Add request interceptor for HTTPS endpoints and debugging
  instance.interceptors.request.use(
    (config: any) => {
      // Add auth token if available
      const token = localStorage.getItem('auth_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }

      // Adjust timeout for specific endpoints
      if (config.url?.includes('/stream-treatment') || config.url?.includes('/analyze')) {
        config.timeout = 180000; // 3 minutes for treatment/analysis endpoints
      } else if (config.url?.includes('/chatbot/continue')) {
        config.timeout = 120000; // 2 minutes for chatbot endpoints
      }
      
      // For HTTPS requests to our backend, add custom headers
      if (config.baseURL?.includes('https://159.89.123.4')) {
        config.headers['X-SSL-Certificate-Accepted'] = 'true';
        config.headers['X-Backend-Host'] = SSL_CONFIG.BACKEND_HOST;
      }
      
      console.log('🚀 API DEBUG - Outgoing request:', {
        method: config.method?.toUpperCase(),
        url: config.url,
        baseURL: config.baseURL,
        fullURL: `${config.baseURL}${config.url}`,
        headers: config.headers,
        dataSize: config.data ? JSON.stringify(config.data).length : 0,
        sslEnabled: config.baseURL?.includes('https'),
        timeout: config.timeout,
        hasAuthToken: !!token
      });
      return config;
    },
    (error: any) => {
      console.error('❌ API DEBUG - Request interceptor error:', error);
      return Promise.reject(error);
    }
  );

  // Add response interceptor for better error handling
  instance.interceptors.response.use(
    (response) => {
      console.log('✅ API DEBUG - Response received:', {
        status: response.status,
        statusText: response.statusText,
        url: response.config.url,
        dataSize: response.data ? JSON.stringify(response.data).length : 0
      });
      return response;
    },
    (error) => {
      console.error('❌ API DEBUG - Response error:', {
        status: error.response?.status,
        statusText: error.response?.statusText,
        url: error.config?.url,
        message: error.message,
        code: error.code
      });
      
      // Handle specific timeout errors
      if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
        console.error('⏱️ Request timeout detected');
        error.isTimeout = true;
      }
      
      return Promise.reject(error);
    }
  );

  return instance;
};

const api = createApiInstance();

// A flag to prevent recursive debug logging
// let isLoggingError = false;

// Add response interceptor for debugging and SSL error handling
api.interceptors.response.use(
  (response: any) => {
    console.log('✅ API DEBUG - Response received:', {
      status: response.status,
      statusText: response.statusText,
      url: response.config.url,
      dataSize: response.data ? JSON.stringify(response.data).length : 0,
      sslEnabled: response.config.baseURL?.includes('https')
    });
    return response;
  },
  (error: any) => {
    // Handle SSL-specific errors gracefully
    if (error.code === 'CERT_AUTHORITY_INVALID' || error.code === 'SELF_SIGNED_CERT_IN_CHAIN') {
      console.warn('🔒 SSL Certificate warning - using self-signed certificate for backend');
    }
    
    console.error('❌ API DEBUG - Response interceptor error:', {
      status: error.response?.status,
      statusText: error.response?.statusText,
      url: error.config?.url,
      message: error.message,
      code: error.code,
      sslError: ['CERT_AUTHORITY_INVALID', 'SELF_SIGNED_CERT_IN_CHAIN'].includes(error.code)
    });
    return Promise.reject(error);
  }
);

// Type definitions for API responses
export interface FaceMeshPoint {
  x: number;
  y: number;
  z?: number;
}

export interface HeatmapData {
  points: FaceMeshPoint[];
  intensities: number[];
  colorMap: string;
}

export interface TreatmentOption {
  name: string;
  type: string;
  description: string;
}

export interface SkinCondition {
  id: string;
  name: string;
  probability: number;
  description: string;
  recommendations: string[];
  severity: 'low' | 'medium' | 'high';
  affectedAreas: FaceMeshPoint[];
  treatmentOptions: TreatmentOption[];
  medicalTerms: string[];
}

export interface RecommendedProduct {
  name: string;
  price: number;
  description: string;
  ingredients: string[];
  forConditions: string[];
  imageUrl: string;
}

export interface DominantColor {
  color: string;
  percent: string;
}

export interface SkinToneDetail {
  fitzpatrick_type?: string;
  perla_type?: string;
  dominant_colors: DominantColor[];
  ita_value?: number;
  l_value?: number;
  accuracy: number;
}

export interface AnalysisResult {
  conditions: SkinCondition[];
  heatmapData?: HeatmapData;
  originalImage: string;
  processedImage?: string;
  faceDetected: boolean;
  faceMeshPoints?: FaceMeshPoint[];
  skinType?: string;
  skinTone?: string;
  skintoneDetail?: SkinToneDetail;
  summary: string;
  analysisTime: number;
  recommendedProducts: RecommendedProduct[];
  medgemma_diagnosis?: MedGemmaDiagnosis;
  medgemma_treatment?: MedGemmaTreatment;
  chatbot_questions?: ChatbotQuestions;
}

// --- NEW, RICHER MedGemma & Chatbot Types ---

export interface PrimaryDiagnosis {
  condition: string;
  confidence: string; // Now includes: "High" | "Medium" | "Low" | "Cannot Assess"
  assessment_summary: string;
  detailed_reasoning: string;
}

export interface SeverityAssessment {
  level: string; // Now includes: "Mild" | "Moderate" | "Severe" | "Normal" | "Cannot Assess"
  criteria: string;
}

export interface CriticalReview {
  evaluation: string;
  justification: string;
  refined_differential_diagnoses: string[];
}

export interface MedGemmaDiagnosis {
  image_quality_assessment?: {
    is_suitable_for_analysis: boolean;
    quality_issues: string[];
    recommendation: string;
  };
  analysis_validity?: {
    should_proceed: boolean;
    rejection_reason?: string;
  };
  primary_diagnosis: PrimaryDiagnosis;
  visual_key_features: string[];
  severity_assessment: SeverityAssessment;
  critical_review_of_initial_ai: CriticalReview;
  final_clinical_notes: string;
}


export interface TopicalTreatmentDetail {
  medication: string;
  concentration: string;
  frequency: string;
  application_instructions?: string; // Optional here as it's also at the top level
}

export interface SystemicTreatmentDetail {
  medication: string;
  dosing: string;
  monitoring?: string; // Optional here as it's also at the top level
}

export interface TopicalTherapy {
  first_line: string | TopicalTreatmentDetail;
  second_line: string | TopicalTreatmentDetail;
  application_instructions: string;
}

export interface SystemicTherapy {
  indication: string;
  first_line: string | SystemicTreatmentDetail;
  monitoring: string;
}

export interface SkincareRoutineDetail {
  morning: string;
  evening: string;
}

export interface AdjunctiveTherapy {
  skincare_routine: string | SkincareRoutineDetail;
  lifestyle_modifications: string;
  cosmetic_considerations: string;
}

export interface FollowUpCare {
  initial_follow_up: string;
  monitoring_parameters: string;
  duration_of_treatment: string;
  referral_criteria: string;
}

export interface PatientEducation {
  key_points: string[];
  warning_signs: string[];
  prognosis: string;
}

export interface MedGemmaTreatment {
  treatment_validity?: {
    can_provide_treatment: boolean;
    reason: string;
  };
  topical_therapy: TopicalTherapy;
  systemic_therapy: SystemicTherapy;
  adjunctive_therapy: AdjunctiveTherapy;
  follow_up_care: FollowUpCare;
  patient_education: PatientEducation;
  active_agents: string[];
}

export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp?: number;
  analysis_id?: number;
}

// API request types
export interface SkinAnalysisRequest {
  // Core image data
  image: string; // Base64 encoded image
  includeHeatmap?: boolean;
  detectionThreshold?: number;
  isUploadedImage?: boolean; // Flag to indicate if the image was uploaded instead of captured
  
  // NEW: Static context from pre-analysis (for questions-first flow)
  session_id?: string; // Session ID from pre-analysis
  static_context?: any; // Static answers and initial diagnosis context
  
  // NEW: Patient management integration (for doctors)
  patient_id?: number; // Patient ID if analysis is for a specific patient
  
  // User information
  userId?: string;
  age?: number;
  gender?: string;
  skinConcerns?: string[];
  
  // Device metadata
  deviceInfo?: Record<string, string>; // device model, os version
  screenSize?: { width: number; height: number };
  browserInfo?: string;
  
  // Environmental context
  location?: { latitude: number; longitude: number }; // if permitted
  lightingCondition?: string; // e.g., 'bright', 'dim', 'natural'
  
  // Analysis preferences
  focusAreas?: string[]; // specific areas user wants analyzed
  
  // Retry metadata for timeout handling
  retryAttempt?: number;
  maxRetries?: number;
}

// Doctor Management Interfaces
export interface Doctor {
  id: number;
  email: string;
  first_name?: string;
  last_name?: string;
  specialization?: string;
  license_number?: string;
  phone?: string;
  role: string;
  is_active: boolean;
  created_at: string;
  updated_at?: string;
  last_login?: string;
  can_access_all_analyses?: boolean;
}

export interface CreateDoctorRequest {
  email: string;
  first_name: string;
  last_name: string;
  specialization?: string;
  license_number?: string;
  phone?: string;
  is_active?: boolean;
}

export interface UpdateDoctorRequest {
  email?: string;
  first_name?: string;
  last_name?: string;
  specialization?: string;
  license_number?: string;
  phone?: string;
  is_active?: boolean;
}

// Patient Management Interfaces
export interface PatientSummary {
  id: number;
  full_name: string;
  age?: number;
  gender?: string;
  medical_record_number?: string;
  last_analysis_date?: string;
  total_analyses: number;
}

export interface PatientDetails {
  id: number;
  first_name: string;
  last_name: string;
  full_name: string;
  date_of_birth?: string;
  age?: number;
  gender?: string;
  phone_number?: string;
  email?: string;
  medical_record_number?: string;
  primary_language: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  address_line1?: string;
  address_line2?: string;
  city?: string;
  state_province?: string;
  postal_code?: string;
  country?: string;
  created_at: string;
  updated_at: string;
  is_active: boolean;
  total_analyses: number;
  last_analysis_date?: string;
}

export interface PatientCreateData {
  first_name: string;
  last_name: string;
  date_of_birth?: string;
  gender?: string;
  phone_number?: string;
  email?: string;
  primary_language?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  address_line1?: string;
  address_line2?: string;
  city?: string;
  state_province?: string;
  postal_code?: string;
  country?: string;
  allergies?: string[];
  current_medications?: string[];
  medical_conditions?: string[];
  skin_conditions_history?: string[];
  smoking_status?: string;
  alcohol_use?: string;
  occupation?: string;
}

export interface PatientSelectionRequest {
  is_new_patient: boolean;
  patient_id?: number;
  new_patient_data?: PatientCreateData;
}

export interface PatientListResponse {
  success: boolean;
  patients: PatientSummary[];
  total_count: number;
  page: number;
  per_page: number;
}

export interface PatientSelectionResponse {
  success: boolean;
  patient: PatientDetails;
  is_new_patient: boolean;
  message: string;
}

export interface DoctorDashboardStats {
  total_patients: number;
  new_patients_this_month: number;
  active_patients: number;
  patients_with_recent_analyses: number;
  upcoming_follow_ups: number;
}

// Analysis History Interface
export interface AnalysisHistoryItem {
  id: number;
  user_id: string;
  created_at: string;
  summary: string;
  face_detected: boolean;
  num_conditions: number;
  originalImage?: string;
  medgemma_diagnosis?: MedGemmaDiagnosis;
  medgemma_treatment?: MedGemmaTreatment;
  conditions: SkinCondition[];
  skin_type?: string;
  skin_tone?: string;
}

// API service methods
const apiService = {
  // Authentication
  login: async (username: string, password: string): Promise<ApiResponse<any>> => {
    try {
      // The backend expects form data for OAuth2
      const formData = new URLSearchParams();
      formData.append('username', username);
      formData.append('password', password);

      const response = await api.post(API_ENDPOINTS.AUTH_TOKEN, formData, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });
      
      // Debug: Log the actual response structure
      console.log('🔍 LOGIN DEBUG - Response data:', response.data);
      console.log('🔍 LOGIN DEBUG - Response data type:', typeof response.data);
      console.log('🔍 LOGIN DEBUG - Response data keys:', Object.keys(response.data || {}));
      
      // Store authentication data
      if (response.data.access_token) {
        localStorage.setItem('auth_token', response.data.access_token);
        localStorage.setItem('user_role', response.data.role || 'doctor');
        localStorage.setItem('user_id', response.data.user_id || '');
        return { success: true, data: response.data };
      }
      return { success: false, error: 'Login failed: no token received' };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  // Logout
  logout: (): void => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user_role');
    localStorage.removeItem('user_id');
    // Optionally: could also call a /logout endpoint on the backend
  },

  // Get current user profile
  getCurrentUser: async (): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.USERS_ME, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Check if user has specific role
  hasRole: (role: string): boolean => {
    const userRole = localStorage.getItem('user_role');
    return userRole === role;
  },

  // Check if user is super admin
  isSuperAdmin: (): boolean => {
    return apiService.hasRole('super_admin');
  },

  // Check if user is admin
  isAdmin: (): boolean => {
    return apiService.hasRole('admin');
  },

  // Check if user is doctor
  isDoctor: (): boolean => {
    return apiService.hasRole('doctor');
  },

  // Check if user has admin privileges (admin or super admin)
  hasAdminPrivileges: (): boolean => {
    const role = localStorage.getItem('user_role');
    return role === 'admin' || role === 'super_admin';
  },

  // Health check endpoint
  healthCheck: async (): Promise<ApiResponse> => {
    try {
      console.log('🏥 API DEBUG - Health check request to /api/health');
      const startTime = Date.now();
      
      const response = await api.get(API_ENDPOINTS.HEALTH);
      
      const responseTime = Date.now() - startTime;
      console.log(`🏥 API DEBUG - Health check response in ${responseTime}ms:`, {
        status: response.status,
        success: response.data.success,
        data: response.data.data
      });
      
      return response.data;
    } catch (error: any) {
      console.error('❌ API DEBUG - Health check failed:', error);
      handleApiError(error);
      throw error;
    }
  },

  // Debug logging
  debugLog: async (data: any): Promise<ApiResponse> => {
    try {
      const response = await api.post(API_ENDPOINTS.DEBUG_LOG, data);
      return response.data;
    } catch (error) {
      console.error('Debug log error:', error);
      return {
        success: false,
        error: 'Failed to send debug log',
        timestamp: Date.now()
      };
    }
  },

  // Get list of all possible skin conditions
  getConditions: async (): Promise<ApiResponse<SkinCondition[]>> => {
    try {
      const response = await api.get(API_ENDPOINTS.CONDITIONS);
      return response.data;
    } catch (error) {
      handleApiError(error);
      throw error;
    }
  },

  // Get analysis history
  getAnalysisHistory: async (): Promise<ApiResponse<AnalysisHistoryItem[]>> => {
    try {
      // Get auth token
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token found' };
      }
      
      const response = await api.get(API_ENDPOINTS.ANALYSIS_HISTORY, { 
        params: {
          include_full_data: true  // Request complete analysis data including diagnosis and treatment
        },
        headers: {
          Authorization: `Bearer ${token}`
        }
      });
      
      if (response.data?.success) {
        // Map the response data to ensure all fields are properly typed
        const mappedData = response.data.data.map((item: any) => ({
          ...item,
          medgemma_diagnosis: item.medgemma_diagnosis || null,
          medgemma_treatment: item.medgemma_treatment || null,
          conditions: item.conditions || [],
          skin_type: item.skin_type || null,
          skin_tone: item.skin_tone || null
        }));
        
        return {
          success: true,
          data: mappedData
        };
      }
      return { success: false, error: response.data?.error || 'Failed to fetch history' };
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get all patient analyses for doctors (doctors can see ALL results)
  getAllPatientAnalyses: async (params?: {
    skip?: number;
    limit?: number;
    search?: string;
    date_filter?: string;
    condition_filter?: string;
  }): Promise<ApiResponse<any[]>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.DOCTOR_PATIENTS, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get analysis detail by ID
  getAnalysisById: async (analysisId: number): Promise<ApiResponse<any>> => {
    try {
      // Add auth token to request headers
      const token = localStorage.getItem('auth_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
      
      const response = await api.get(`${API_ENDPOINTS.ANALYSIS_BY_ID}/${analysisId}`, { headers });
      return response.data;
    } catch (error) {
      handleApiError(error);
      throw error;
    }
  },

  // Get list of recommended products
  getProducts: async (): Promise<ApiResponse<RecommendedProduct[]>> => {
    try {
      const response = await api.get(API_ENDPOINTS.PRODUCTS);
      return response.data;
    } catch (error) {
      handleApiError(error);
      throw error;
    }
  },

  // Upload an image for analysis
  uploadImage: async (file: File): Promise<ApiResponse> => {
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await api.post(API_ENDPOINTS.UPLOAD_IMAGE, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      return response.data;
    } catch (error) {
      handleApiError(error);
      throw error;
    }
  },

  // Analyze a skin image
  analyzeSkin: async (data: SkinAnalysisRequest): Promise<ApiResponse<AnalysisResult>> => {
    try {
      console.log('🔍 API DEBUG - Starting skin analysis request');
      console.log('📊 API DEBUG - Request details:', {
        endpoint: '/analyze',
        method: 'POST',
        userId: data.userId || 'anonymous',
        imageSize: data.image ? `${data.image.length} characters` : 'no image',
        hasImage: !!data.image,
        includeHeatmap: data.includeHeatmap,
        detectionThreshold: data.detectionThreshold,
        isUploadedImage: data.isUploadedImage,
        age: data.age,
        gender: data.gender,
        skinConcerns: data.skinConcerns,
        deviceInfo: data.deviceInfo,
        screenSize: data.screenSize,
        browserInfo: data.browserInfo,
        lightingCondition: data.lightingCondition,
        focusAreas: data.focusAreas
      });
      
      console.log('🌐 API DEBUG - Making request to backend...');
      const startTime = Date.now();
      
      const response = await api.post(API_ENDPOINTS.ANALYZE, data);
      
      const responseTime = Date.now() - startTime;
      console.log(`⚡ API DEBUG - Response received in ${responseTime}ms`);
      console.log('📥 API DEBUG - Backend response status:', response.status);
      console.log('📥 API DEBUG - Backend response headers:', response.headers);
      console.log('📥 API DEBUG - Backend response data:', {
        success: response.data.success,
        hasData: !!response.data.data,
        dataKeys: response.data.data ? Object.keys(response.data.data) : [],
        error: response.data.error,
        timestamp: response.data.timestamp,
        analysis_id: response.data.analysis_id
      });
      
      if (response.data.data) {
        console.log('🎯 API DEBUG - Analysis result details:', {
          faceDetected: response.data.data.faceDetected,
          conditionsCount: response.data.data.conditions?.length || 0,
          skinType: response.data.data.skinType,
          skinTone: response.data.data.skinTone,
          hasHeatmap: !!response.data.data.heatmapData,
          hasFaceMesh: !!response.data.data.faceMeshPoints,
          productsCount: response.data.data.recommendedProducts?.length || 0,
          summaryLength: response.data.data.summary?.length || 0
        });
      }
      
      return response.data;
    } catch (error: any) {
      console.error('❌ API DEBUG - Error during analyzeSkin request:', error);
      if (error.response) {
        console.error('❌ API DEBUG - Error response status:', error.response.status);
        console.error('❌ API DEBUG - Error response data:', error.response.data);
        console.error('❌ API DEBUG - Error response headers:', error.response.headers);
      } else if (error.request) {
        console.error('❌ API DEBUG - No response received:', error.request);
      } else {
        console.error('❌ API DEBUG - Request setup error:', error.message);
      }
      handleApiError(error);
      throw error;
    }
  },

  // Convert file to base64
  fileToBase64: (file: File): Promise<string> => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.readAsDataURL(file);
      reader.onload = () => {
        if (typeof reader.result === 'string') {
          // Remove the data URL prefix (e.g., "data:image/jpeg;base64,")
          const base64 = reader.result.split(',')[1];
          resolve(base64);
        } else {
          reject(new Error('Failed to convert file to base64'));
        }
      };
      reader.onerror = error => reject(error);
    });
  },

  // === Doctor Management Methods (Admin only) ===

  // Create a new doctor
  createDoctor: async (doctorData: CreateDoctorRequest): Promise<ApiResponse<Doctor>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(API_ENDPOINTS.ADMIN_DOCTORS, doctorData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get list of doctors
  getDoctors: async (params?: {
    skip?: number;
    limit?: number;
    search?: string;
    active_only?: boolean;
  }): Promise<ApiResponse<Doctor[]>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.ADMIN_DOCTORS, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get doctor details
  getDoctorById: async (doctorId: number): Promise<ApiResponse<Doctor>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`${API_ENDPOINTS.ADMIN_DOCTORS}/${doctorId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Update doctor
  updateDoctor: async (doctorId: number, doctorData: UpdateDoctorRequest): Promise<ApiResponse<Doctor>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.put(`${API_ENDPOINTS.ADMIN_DOCTORS}/${doctorId}`, doctorData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Delete (deactivate) doctor
  deleteDoctor: async (doctorId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.delete(`${API_ENDPOINTS.ADMIN_DOCTORS}/${doctorId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Admin Case Viewing Methods ===

  // Get all cases (admin view-only)
  getAdminCases: async (params?: {
    page?: number;
    per_page?: number;
    search?: string;
    date_filter?: string;
    condition_filter?: string;
    user_filter?: string;
    reviewed_only?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.ADMIN_CASES, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get detailed case information (admin view-only)
  getAdminCaseDetails: async (caseId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`${API_ENDPOINTS.ADMIN_CASES}/${caseId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Super Admin Methods (Big Daddy Only) ===

  // Get all users in the system
  getAllUsers: async (params?: {
    skip?: number;
    limit?: number;
    search?: string;
    role_filter?: string;
    active_only?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.SUPER_ADMIN_USERS, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Change any user's role
  changeUserRole: async (userId: number, newRole: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(`${API_ENDPOINTS.SUPER_ADMIN_USERS}/${userId}/change-role?new_role=${newRole}`, 
        {}, 
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      );
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get comprehensive system information
  getSystemInfo: async (): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.SUPER_ADMIN_SYSTEM_INFO, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Permanently delete a user (DANGEROUS!)
  deleteUserPermanently: async (userId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.delete(`${API_ENDPOINTS.SUPER_ADMIN_USERS}/${userId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get doctor dashboard statistics
  getDoctorStats: async (): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.DOCTOR_STATS, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Super Admin Case Management Methods ===

  // Get all cases with filtering and pagination
  getAllCases: async (params?: {
    page?: number;
    per_page?: number;
    search?: string;
    date_filter?: string;
    condition_filter?: string;
    user_filter?: string;
    reviewed_only?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.SUPER_ADMIN_CASES, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get detailed case information
  getCaseDetails: async (caseId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`${API_ENDPOINTS.SUPER_ADMIN_CASES}/${caseId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Delete a single case
  deleteCase: async (caseId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.delete(`${API_ENDPOINTS.SUPER_ADMIN_CASES}/${caseId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Bulk delete multiple cases
  bulkDeleteCases: async (caseIds: number[]): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(API_ENDPOINTS.SUPER_ADMIN_CASES_BULK_DELETE, caseIds, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Doctor Review Methods ===

  // Add doctor review to an analysis
  addDoctorReview: async (analysisId: number, reviewData: {
    comment?: string;
    tags?: string[];
    verification_status?: 'correct' | 'incorrect' | 'needs_review' | 'followup_required';
    priority_level?: 'low' | 'normal' | 'high' | 'urgent';
    follow_up_required?: boolean;
    follow_up_notes?: string;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(`${API_ENDPOINTS.DOCTOR_REVIEW}/${analysisId}/review`, reviewData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Update doctor review for an analysis
  updateDoctorReview: async (analysisId: number, reviewId: number, reviewData: {
    comment?: string;
    tags?: string[];
    verification_status?: 'correct' | 'incorrect' | 'needs_review' | 'followup_required';
    priority_level?: 'low' | 'normal' | 'high' | 'urgent';
    follow_up_required?: boolean;
    follow_up_notes?: string;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.put(`${API_ENDPOINTS.DOCTOR_REVIEW}/${analysisId}/review/${reviewId}`, reviewData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get full analysis details for doctor review
  getFullAnalysisDetails: async (analysisId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`${API_ENDPOINTS.DOCTOR_ANALYSIS}/${analysisId}/full`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get quick review queue for doctors
  getQuickReviewQueue: async (params?: {
    page?: number;
    per_page?: number;
    unreviewed_only?: boolean;
    priority_filter?: string;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.DOCTOR_QUICK_REVIEW, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Doctor Permission Management ===

  // Get list of all doctors with their permissions (Admin only)
  listDoctors: async (params?: {
    search?: string;
    active_only?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.ADMIN_DOCTORS, {
        headers: { Authorization: `Bearer ${token}` },
        params
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Update doctor permissions (Admin only)
  updateDoctorPermissions: async (doctorId: number, permissions: {
    can_access_all_analyses?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.put(`${API_ENDPOINTS.ADMIN_DOCTOR_PERMISSIONS}/${doctorId}/permissions`, permissions, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === Enhanced Super Admin Features ===

  // Bulk update doctor permissions
  bulkUpdateDoctorPermissions: async (operations: Array<{
    doctor_id: number;
    can_access_all_analyses: boolean;
  }>): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(API_ENDPOINTS.SUPER_ADMIN_BULK_PERMISSIONS, operations, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Bulk user actions
  bulkUserActions: async (
    action: 'activate' | 'deactivate' | 'delete' | 'change_role',
    userIds: number[],
    newRole?: string
  ): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const params = new URLSearchParams({
        action,
        user_ids: userIds.join(',')
      });
      
      if (newRole) {
        params.append('new_role', newRole);
      }

      const response = await api.post(`${API_ENDPOINTS.SUPER_ADMIN_BULK_ACTIONS}?${params}`, userIds, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get advanced analytics
  getAdvancedAnalytics: async (days: number = 30): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`${API_ENDPOINTS.SUPER_ADMIN_ANALYTICS}?days=${days}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // System maintenance
  performSystemMaintenance: async (action: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(API_ENDPOINTS.SUPER_ADMIN_MAINTENANCE, { action }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Debug Files API
  listDebugFiles: async (): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get('/super-admin/debug-files', {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  getDebugFileContent: async (filename: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(`/super-admin/debug-files/${filename}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  deleteDebugFile: async (filename: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.delete(`/super-admin/debug-files/${filename}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  cleanupDebugFiles: async (data: { days: number }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post('/super-admin/debug-files/cleanup', data, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Get memory status (Super Admin only)
  getMemoryStatus: async (): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.get(API_ENDPOINTS.SUPER_ADMIN_MEMORY_STATUS, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === DOCTOR MANAGEMENT WITH PASSWORD SETUP ===

  // Create doctor with complete profile and password
  createDoctorWithPassword: async (doctorData: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    specialization: string;
    license_number?: string;
    phone?: string;
    address_line1?: string;
    address_line2?: string;
    city?: string;
    state_province?: string;
    postal_code?: string;
    country?: string;
    can_access_all_analyses?: boolean;
  }): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(API_ENDPOINTS.ADMIN_CREATE_DOCTOR, doctorData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // === PASSWORD MANAGEMENT ON DEMAND ===

  // Set doctor password (initial setup)
  setDoctorPassword: async (doctorId: number, password: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(`${API_ENDPOINTS.ADMIN_SET_DOCTOR_PASSWORD}/${doctorId}/set-password`, {
        password
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Update doctor password (ongoing changes)
  updateDoctorPassword: async (
    doctorId: number, 
    newPassword: string, 
    currentPassword?: string
  ): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const payload: any = { new_password: newPassword };
      if (currentPassword) {
        payload.current_password = currentPassword;
      }

      const response = await api.put(`${API_ENDPOINTS.ADMIN_UPDATE_DOCTOR_PASSWORD}/${doctorId}/password`, payload, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Set any user password (Super Admin only)
  setUserPassword: async (userId: number, password: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.post(`${API_ENDPOINTS.SUPER_ADMIN_SET_USER_PASSWORD}/${userId}/set-password`, {
        password
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Update any user password (Super Admin only)
  updateUserPassword: async (userId: number, newPassword: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.put(`${API_ENDPOINTS.SUPER_ADMIN_UPDATE_USER_PASSWORD}/${userId}/password`, {
        new_password: newPassword
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // Doctor self-password change
  changeDoctorOwnPassword: async (currentPassword: string, newPassword: string): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token' };
      }

      const response = await api.put(API_ENDPOINTS.DOCTOR_CHANGE_OWN_PASSWORD, {
        current_password: currentPassword,
        new_password: newPassword
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // System Metrics
  getSystemMetrics: async (): Promise<ApiResponse<any>> => {
    try {
      const response = await api.get(API_ENDPOINTS.SYSTEM_METRICS);
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  // NEW: Get base URL for direct API calls (used by pre-analysis components)
  getBaseUrl: (): string => {
    return getApiBaseUrl();
  },

  // === PATIENT MANAGEMENT API METHODS ===

  // Select or create patient before analysis
  selectPatient: async (request: PatientSelectionRequest): Promise<PatientSelectionResponse> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        throw new Error('No authentication token');
      }

      const response = await api.post('/api/patients/select', request, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      return response.data;
    } catch (error) {
      console.error('Error selecting/creating patient:', error);
      throw error;
    }
  },

  // Create new patient (used by PatientSelectionDialog)
  createPatient: async (request: PatientSelectionRequest): Promise<PatientSelectionResponse> => {
    return apiService.selectPatient(request);
  },

  // Get doctor's patient list
  getDoctorPatients: async (
    page: number = 1,
    per_page: number = 20,
    search?: string
  ): Promise<PatientListResponse> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        throw new Error('No authentication token');
      }

      const params = new URLSearchParams({
        page: page.toString(),
        per_page: per_page.toString()
      });

      if (search) {
        params.append('search', search);
      }

      const response = await api.get(`/api/patients/list?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      return response.data;
    } catch (error) {
      console.error('Error fetching doctor patients:', error);
      throw error;
    }
  },

  // Get patient details
  getPatientDetails: async (patientId: number): Promise<PatientDetails> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        throw new Error('No authentication token');
      }

      const response = await api.get(`/api/patients/${patientId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      return response.data;
    } catch (error) {
      console.error('Error fetching patient details:', error);
      throw error;
    }
  },

  // Get patient dashboard statistics for doctors
  getPatientDashboardStats: async (): Promise<DoctorDashboardStats> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        throw new Error('No authentication token');
      }

      const response = await api.get('/api/patients/dashboard/stats', {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      return response.data;
    } catch (error) {
      console.error('Error fetching patient dashboard stats:', error);
      throw error;
    }
  },

  // ✅ NEW: Session History API Methods
  // Get session history for a specific analysis
  getAnalysisSessionHistory: async (analysisId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token found' };
      }

      const response = await api.get(`/api/analysis/${analysisId}/session-history`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });

      return response.data;
    } catch (error: any) {
      console.error('Error getting analysis session history:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to get session history' 
      };
    }
  },

  // Get session summaries for a patient
  getPatientSessionSummaries: async (patientId: number): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token found' };
      }

      const response = await api.get(`/api/patient/${patientId}/session-summaries`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });

      return response.data;
    } catch (error: any) {
      console.error('Error getting patient session summaries:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to get session summaries' 
      };
    }
  },

  // Get recent sessions for doctor dashboard
  getDoctorRecentSessions: async (limit: number = 10): Promise<ApiResponse<any>> => {
    try {
      const token = localStorage.getItem('auth_token');
      if (!token) {
        return { success: false, error: 'No authentication token found' };
      }

      const response = await api.get(`/api/doctor/recent-sessions?limit=${limit}`, {
        headers: {
          Authorization: `Bearer ${token}`
        }
      });

      return response.data;
    } catch (error: any) {
      console.error('Error getting recent sessions:', error);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Failed to get recent sessions' 
      };
    }
  }
};

// Helper function to handle API errors
const handleApiError = (error: any) => {
  if (axios.isAxiosError(error)) {
    const errorMessage = error.response?.data?.error || error.message;
    console.error('API Error:', errorMessage);
    return {
      success: false,
      error: errorMessage,
      timestamp: Date.now()
    };
  }
  console.error('Unexpected error:', error);
  return {
    success: false,
    error: 'An unexpected error occurred',
    timestamp: Date.now()
  };
};

export default apiService; 