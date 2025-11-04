export interface FaceMeshPoint {
  x: number;
  y: number;
  z?: number;
}

export interface SkinCondition {
  name: string;
  probability: number;
  description: string;
  recommendations: string[];
  severity: 'low' | 'medium' | 'high';
  affectedAreas: FaceMeshPoint[];
}

export interface AnalysisResult {
  conditions: SkinCondition[];
  heatmapData: {
    points: FaceMeshPoint[];
    intensities: number[];
  };
  originalImage: string;
  processedImage: string;
  summary: string;
}

export interface ApiResponse {
  success: boolean;
  data?: AnalysisResult;
  error?: string;
} 

export interface ChatbotQuestion {
  question_id: string;
  question_text: string;
  options: string[];
  rationale: string;
  allow_multiple_selection?: boolean;
}

export interface ChatbotQuestions {
  available: boolean;
  session_id?: string;
  questions?: ChatbotQuestion[];
  reasoning?: string;
  overall_reasoning?: string;
}

export interface BatchInfo {
  type: string;
  total_questions: number;
  is_final: boolean;
  progress?: string;
}

export interface ContinueConversationResponse {
  conversation_complete?: boolean;
  refined_diagnosis?: any;
  treatment_recommendations?: any;
  treatment_error?: string;
  treatment_streaming_available?: boolean;
  progressive_mode?: boolean;
  questions?: ChatbotQuestion[];
  reasoning?: string;
  batch_info?: BatchInfo;
  session_id?: string;
  conversation_history?: any[];
}

export interface RefinedDiagnosisResponse {
  condition: string;
  confidence: number;
  reasoning: string;
  differential_diagnoses?: any[];
}

export interface TreatmentRecommendations {
  treatments: any[];
  lifestyle_recommendations?: string[];
  follow_up_care?: string;
}