import React, { useState } from 'react';
import {
  Box, Card, CardContent, Typography, Button, Radio, RadioGroup,
  FormControlLabel, FormControl, Tooltip, IconButton, useTheme, alpha,
  Paper, CircularProgress, Alert, Avatar, Divider, Chip, Checkbox, FormGroup,
  TextField, LinearProgress
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  HelpOutline as HelpOutlineIcon,
  CheckCircle as CheckCircleIcon,
  Chat as ChatIcon,
  VerifiedUser as VerifiedUserIcon,
  Psychology,
  AutoAwesome,
} from '@mui/icons-material';
import { buildApiUrl, API_ENDPOINTS } from '../config/api';
import { ContinueConversationResponse, RefinedDiagnosisResponse, TreatmentRecommendations, ChatbotQuestion, BatchInfo } from '../types';

// --- LOCAL TYPE DEFINITIONS for this component ---
interface RefinedDiagnosis {
  condition: string;
  confidence: string;
  reasoning: string;
}

interface VisualAssessment {
  assessed_skin_type: string;
  assessed_phototype: string;
  skin_analysis_notes: string;
}

// --- STYLED COMPONENTS ---
const ModernCard = styled(Card)(({ theme }) => ({
  borderRadius: theme.spacing(3),
  boxShadow: '0 8px 40px rgba(0,0,0,0.12)',
  border: `1px solid ${alpha(theme.palette.primary.main, 0.1)}`,
  background: `linear-gradient(135deg, ${alpha(theme.palette.background.paper, 0.9)} 0%, ${alpha(theme.palette.background.paper, 0.95)} 100%)`,
  backdropFilter: 'blur(20px)',
}));

const GradientAvatar = styled(Avatar)(({ theme }) => ({
  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  width: 64,
  height: 64,
  fontSize: '2rem',
  boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
}));

interface InteractiveDiagnosisProps {
  sessionId: string;
  initialQuestions: ChatbotQuestion[];
  initialReasoning?: string;
  onComplete?: (refinedDiagnosis: RefinedDiagnosisResponse, treatmentRecommendations?: TreatmentRecommendations) => void;
}

export const InteractiveDiagnosis: React.FC<InteractiveDiagnosisProps> = ({
  sessionId,
  initialQuestions,
  initialReasoning,
  onComplete,
}) => {
  const theme = useTheme();
  // Enhanced batch state management
  const [questionBatch, setQuestionBatch] = useState<{
    questions: ChatbotQuestion[];
    reasoning: string;
    batchType: string;
    isLikelyFinal: boolean;
    progress: string;
  }>({
    questions: initialQuestions || [],
    reasoning: initialReasoning || '',
    batchType: 'initial',
    isLikelyFinal: false,
    progress: 'Batch 1'
  });
  
  const [responses, setResponses] = useState<{ [key: string]: string | string[] }>({});
  const [otherInputs, setOtherInputs] = useState<{ [key: string]: string }>({});
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isComplete, setIsComplete] = useState(false);
  const [refinedDiagnosis, setRefinedDiagnosis] = useState<RefinedDiagnosisResponse | null>(null);
  const [treatmentRecommendations, setTreatmentRecommendations] = useState<TreatmentRecommendations | null>(null);
  const [treatmentError, setTreatmentError] = useState<string | null>(null);

  // Enhanced loading state with batch awareness
  const [isGeneratingQuestion, setIsGeneratingQuestion] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState("");

  // Progressive streaming state
  const [isStreamingTreatment, setIsStreamingTreatment] = useState(false);
  const [treatmentStreamingAvailable, setTreatmentStreamingAvailable] = useState(false);
  const [progressiveMode, setProgressiveMode] = useState(false);

  // Batch progress tracking
  const [totalQuestionsAnswered, setTotalQuestionsAnswered] = useState(0);

  const handleResponseChange = (questionId: string, answer: string | string[]) => {
    setResponses(prev => ({ ...prev, [questionId]: answer }));
  };

  const handleMultipleResponseChange = (questionId: string, option: string, checked: boolean) => {
    setResponses(prev => {
      const currentAnswers = prev[questionId] as string[] || [];
      if (checked) {
        // If it's an "Other" option, we'll handle the text separately
        if (option.toLowerCase().includes('other')) {
          return { ...prev, [questionId]: [...currentAnswers, option] };
        }
        return { ...prev, [questionId]: [...currentAnswers, option] };
      } else {
        return { ...prev, [questionId]: currentAnswers.filter(a => a !== option) };
      }
    });
  };

  const handleOtherInputChange = (questionId: string, value: string) => {
    setOtherInputs(prev => ({ ...prev, [questionId]: value }));
  };

  const hasValidResponses = () => {
    console.log('🔍 DEBUG hasValidResponses - responses object:', responses);
    console.log('🔍 DEBUG hasValidResponses - Object.values(responses):', Object.values(responses));
    
    const result = Object.values(responses).some(response => {
      if (Array.isArray(response)) {
        return response.length > 0;
      }
      return response && response.trim() !== '';
    });
    
    console.log('🔍 DEBUG hasValidResponses - result:', result);
    return result;
  };

  const handleSubmit = async () => {
    console.log('🚀 DEBUG handleSubmit called!');
    console.log('🚀 DEBUG sessionId:', sessionId);
    console.log('🚀 DEBUG responses:', responses);
    
    setIsLoading(true);
    setIsGeneratingQuestion(true);
    setError(null);
    
    // Enhanced batch progress tracking
    const currentlyAnsweredCount = Object.keys(responses).length;
    const batchNumber = Math.floor(totalQuestionsAnswered / 3) + 1;
    
    // Determine loading message based on batch type
    let loadingMsg = "Processing your responses...";
    if (questionBatch.batchType === "validation") {
      loadingMsg = "Validating AI assessment and gathering essential medical information...";
    } else if (questionBatch.batchType === "follow_up") {
      loadingMsg = "Generating personalized follow-up questions...";
    } else if (questionBatch.isLikelyFinal) {
      loadingMsg = "Finalizing diagnosis with your responses...";
    }
    setLoadingMessage(loadingMsg);
    
    try {
      // Process all responses from current batch
      const formattedResponses = questionBatch.questions.map((question, index) => {
        const answer = responses[question.question_id];
        
        if (!answer) return null; // Skip unanswered questions
        
        // Handle "Other" responses by combining with text input
        let finalAnswer = answer;
        if (Array.isArray(answer)) {
          finalAnswer = answer.map(opt => {
            if (opt.toLowerCase().includes('other') && otherInputs[question.question_id]) {
              return `${opt}: ${otherInputs[question.question_id]}`;
            }
            return opt;
          });
        } else if (typeof answer === 'string' && answer.toLowerCase().includes('other') && otherInputs[question.question_id]) {
          finalAnswer = `${answer}: ${otherInputs[question.question_id]}`;
        }
        
        return {
          question_id: question.question_id,
          question_index: index,
          answer: finalAnswer,
        };
      }).filter(response => response !== null); // Remove null responses
      
      console.log('🚀 DEBUG formattedResponses being sent to backend:', formattedResponses);
      console.log('🚀 DEBUG API URL:', buildApiUrl(API_ENDPOINTS.CHATBOT_CONTINUE));
      console.log('🚀 DEBUG Request payload:', JSON.stringify({ session_id: sessionId, responses: formattedResponses }, null, 2));
      
      const response = await fetch(buildApiUrl(API_ENDPOINTS.CHATBOT_CONTINUE), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, responses: formattedResponses }),
      });
      
      if (!response.ok) {
        const errorText = await response.text();
        console.error('❌ Chatbot API Error:', response.status, errorText);
        throw new Error(`Server responded with ${response.status}: ${response.statusText}`);
      }
      
      const result = await response.json();
      if (!result.success) {
        throw new Error(result.error || 'Failed to continue conversation.');
      }
      
      const data: ContinueConversationResponse = result.data;

      console.log('🐛 InteractiveDiagnosis - Received data:', JSON.stringify(data, null, 2));
      console.log('🐛 InteractiveDiagnosis - refined_diagnosis:', data.refined_diagnosis);
      
      if (data.conversation_complete && data.refined_diagnosis) {
        console.log('🐛 InteractiveDiagnosis - Setting refined diagnosis:', data.refined_diagnosis);
        setRefinedDiagnosis(data.refined_diagnosis);
        
        // Update total questions answered
        setTotalQuestionsAnswered(prev => prev + currentlyAnsweredCount);
        
        // Check if progressive streaming is available
        if (data.treatment_streaming_available || data.progressive_mode) {
          console.log('🚀 Progressive streaming available - setting up treatment streaming');
          setProgressiveMode(true);
          setTreatmentStreamingAvailable(true);
          setIsComplete(true); // Diagnosis is complete, treatment will stream separately
          
          // Start treatment streaming automatically
          streamTreatmentRecommendations(data.refined_diagnosis);
        } else {
          // Legacy mode - treatment included in response
          setTreatmentRecommendations(data.treatment_recommendations || null);
          setTreatmentError(data.treatment_error || null);
          setIsComplete(true);
          if (onComplete) {
            onComplete(data.refined_diagnosis, data.treatment_recommendations);
          }
        }
      } else if (data.questions || data.batch_info) {
        // More questions to ask - update with new batch
        setTotalQuestionsAnswered(prev => prev + currentlyAnsweredCount);
        
        // Update question batch with new data
        setQuestionBatch({
          questions: data.questions || [],
          reasoning: data.reasoning || 'Continuing with personalized questions...',
          batchType: data.batch_info?.type || 'follow_up',
          isLikelyFinal: data.batch_info?.is_final || false,
          progress: data.batch_info?.progress || `Batch ${batchNumber + 1}`
        });
        
        // Clear responses for new batch
        setResponses({});
        setOtherInputs({});
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An unknown error occurred.');
    } finally {
      setIsLoading(false);
      setIsGeneratingQuestion(false);
      setLoadingMessage("");
    }
  };

  // Progressive streaming function for treatment recommendations with timeout and retry logic
  const streamTreatmentRecommendations = async (refinedDiagnosisData?: RefinedDiagnosisResponse) => {
    if (!sessionId) {
      console.error('❌ No session ID available for treatment streaming');
      return;
    }

    // Use the passed parameter or fallback to state
    const diagnosisToUse = refinedDiagnosisData || refinedDiagnosis;
    console.log('🧬 Treatment streaming - Using diagnosis data:', diagnosisToUse);

    setIsStreamingTreatment(true);
    const treatmentMessages = [
      "Generating personalized treatment plan...",
      "Creating evidence-based recommendations...", 
      "Developing comprehensive care strategy...",
      "Analyzing treatment options...",
      "Finalizing medical recommendations..."
    ];
    
    let messageIndex = 0;
    const messageInterval = setInterval(() => {
      setLoadingMessage(treatmentMessages[messageIndex % treatmentMessages.length]);
      messageIndex++;
    }, 3000);

    const MAX_RETRIES = 3;
    const TIMEOUT_MS = 120000; // 2 minutes timeout
    
    for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    try {
        console.log(`🧬 Treatment streaming attempt ${attempt}/${MAX_RETRIES} for session:`, sessionId);
        
        // Create AbortController for timeout
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);
      
      const response = await fetch(buildApiUrl(API_ENDPOINTS.CHATBOT_STREAM_TREATMENT), {
        method: 'POST',
          headers: { 
            'Content-Type': 'application/json',
            'X-Retry-Attempt': attempt.toString(),
            'X-Request-Timeout': TIMEOUT_MS.toString()
          },
        body: JSON.stringify({ session_id: sessionId }),
          signal: controller.signal
      });
        
        clearTimeout(timeoutId);
      
      if (!response.ok) {
        const errorText = await response.text();
          console.error(`❌ Treatment Streaming API Error (attempt ${attempt}):`, response.status, errorText);
          
          // Handle specific error codes
          if (response.status === 524 || response.status === 504 || response.status === 408) {
            console.log(`⏱️ Timeout error (${response.status}) on attempt ${attempt}, retrying...`);
            if (attempt < MAX_RETRIES) {
              await new Promise(resolve => setTimeout(resolve, 2000 * attempt)); // Exponential backoff
              continue;
            }
          }
          
        throw new Error(`Server responded with ${response.status}: ${response.statusText}`);
      }
      
      const result = await response.json();
      if (!result.success) {
        throw new Error(result.error || 'Failed to stream treatment recommendations.');
      }
      
      console.log('✅ Treatment streaming completed successfully');
      console.log('🧬 Treatment data:', result.data);
      
      // Update treatment state
      const treatmentData = result.data.treatment_recommendations;
      console.log('🧬 Extracted treatment data:', treatmentData);
      console.log('🧬 Treatment data type:', typeof treatmentData);
      console.log('🧬 Treatment data keys:', treatmentData ? Object.keys(treatmentData) : 'null');
      console.log('🧬 Treatment data structure check:', {
        hasTopicalTherapy: !!treatmentData?.topical_therapy,
        hasSystemicTherapy: !!treatmentData?.systemic_therapy,
        hasAdjunctiveTherapy: !!treatmentData?.adjunctive_therapy,
        hasFollowUpCare: !!treatmentData?.follow_up_care,
        hasPatientEducation: !!treatmentData?.patient_education,
        hasActiveAgents: !!treatmentData?.active_agents
      });
      
      setTreatmentRecommendations(treatmentData);
      setTreatmentError(null);
      
        // Call completion callback with diagnosis data
        if (onComplete && diagnosisToUse) {
        console.log('🧬 Calling onComplete with treatment:', treatmentData);
          console.log('🧬 About to call onComplete - refined diagnosis exists:', !!diagnosisToUse);
          onComplete(diagnosisToUse, treatmentData);
        }
        
        // Success - break retry loop
        break;
        
      } catch (error: any) {
        console.error(`❌ Treatment streaming error (attempt ${attempt}):`, error);
        
        // Handle different error types
        if (error.name === 'AbortError') {
          console.log(`⏱️ Request timeout on attempt ${attempt}`);
        } else if (error.message?.includes('524') || error.message?.includes('timeout')) {
          console.log(`⏱️ 524/timeout error on attempt ${attempt}`);
        }
        
        // If this is the last attempt, set error state
        if (attempt === MAX_RETRIES) {
          setTreatmentError(`Treatment generation failed after ${MAX_RETRIES} attempts. The backend generated the treatment successfully, but there was a connection timeout. Please try refreshing the page.`);
          console.error('❌ All treatment streaming attempts failed');
      } else {
          // Wait before retry with exponential backoff
          console.log(`⏳ Waiting ${2000 * attempt}ms before retry ${attempt + 1}...`);
          await new Promise(resolve => setTimeout(resolve, 2000 * attempt));
        }
      }
    }
    
    clearInterval(messageInterval);
      setIsStreamingTreatment(false);
    setLoadingMessage('');
  };

  // Replace with more specific messages
  const loadingMessages = [
    "Analyzing your response...",
    "Generating next question or final treatment...",
    "Processing your answer for next step...",
    "Preparing next question or treatment plan..."
  ];

  const getRandomLoadingMessage = () => {
    const nextQuestionMessages = [
      "Generating next question...",
      "Preparing follow-up question...",
      "Analyzing response for next question...",
      "Processing answer to determine next step..."
    ];
    
      const finalDiagnosisMessages = [
    "Confirming preliminary assessment...",
    "Analyzing all responses for diagnostic confirmation...",
    "Creating detailed medical evaluation...",
    "Processing complete diagnostic analysis...",
    "Confirming diagnosis based on all information...",
    "Preparing confirmed medical assessment..."
    ];
    
    // More intelligent detection of final question likelihood
    const answeredQuestionsCount = Object.keys(responses).length;
    const totalQuestionsInSession = totalQuestionsAnswered + questionBatch.questions.length;
    
    // Strong indicators this might be the final question:
    // 1. We've answered 4+ questions total
    // 2. User has selected multiple serious symptoms
    // 3. We're in later stages of conversation
    const isMostLikelyFinal = (
      totalQuestionsAnswered >= 4 || 
      questionBatch.isLikelyFinal ||
      (totalQuestionsAnswered >= 3 && answeredQuestionsCount >= 1)
    );
    
    if (isMostLikelyFinal) {
      return finalDiagnosisMessages[Math.floor(Math.random() * finalDiagnosisMessages.length)];
    } else {
      return nextQuestionMessages[Math.floor(Math.random() * nextQuestionMessages.length)];
    }
  };

  if (isComplete && refinedDiagnosis) {
    console.log('🐛 InteractiveDiagnosis - Rendering final assessment with data:', JSON.stringify(refinedDiagnosis, null, 2));
    console.log('🐛 InteractiveDiagnosis - Data structure type:', typeof refinedDiagnosis);
    console.log('🐛 InteractiveDiagnosis - Has refined_diagnosis property:', 'refined_diagnosis' in refinedDiagnosis);
    console.log('🐛 InteractiveDiagnosis - Keys in refinedDiagnosis:', Object.keys(refinedDiagnosis));
    console.log('🐛 InteractiveDiagnosis - Diagnosis condition:', (refinedDiagnosis as any)?.refined_diagnosis?.condition);
    console.log('🐛 InteractiveDiagnosis - Diagnosis confidence:', (refinedDiagnosis as any)?.refined_diagnosis?.confidence);
    console.log('🐛 InteractiveDiagnosis - Diagnosis reasoning:', (refinedDiagnosis as any)?.refined_diagnosis?.reasoning);
    
    // Handle both data structures: refined diagnosis format vs original diagnosis format
    const isRefinedFormat = 'refined_diagnosis' in refinedDiagnosis;
    const isOriginalFormat = 'primary_diagnosis' in refinedDiagnosis;
    
    // Extract diagnosis data based on format
    let diagnosisData: any, visualData: any, differentialData: any[];
    
    if (isRefinedFormat) {
      // New refined diagnosis format from progressive streaming
      diagnosisData = (refinedDiagnosis as any).refined_diagnosis;
      visualData = (refinedDiagnosis as any).visual_assessment;
      differentialData = (refinedDiagnosis as any).final_differential_diagnoses;
    } else if (isOriginalFormat) {
      // Original diagnosis format - adapt it
      const originalData = refinedDiagnosis as any;
      diagnosisData = {
        condition: originalData.primary_diagnosis?.condition || 'Analysis Complete',
        confidence: originalData.primary_diagnosis?.confidence || 'N/A',
        reasoning: originalData.final_clinical_notes || 'Analysis completed based on visual assessment and user responses.'
      };
      visualData = {
        assessed_skin_type: 'Based on image analysis',
        assessed_phototype: 'Determined from visual features',
        skin_analysis_notes: originalData.visual_key_features || 'Visual analysis completed'
      };
      differentialData = originalData.critical_review_of_initial_ai?.refined_differential_diagnoses || [];
    } else {
      // Fallback for unknown format
      diagnosisData = {
        condition: 'Diagnosis Complete',
        confidence: 'N/A',
        reasoning: 'Analysis completed successfully.'
      };
      visualData = null;
      differentialData = [];
    }
    
    console.log('🐛 Processed diagnosis data:', diagnosisData);
    console.log('🐛 Processed visual data:', visualData);
    console.log('🐛 Format detected:', isRefinedFormat ? 'Refined' : isOriginalFormat ? 'Original' : 'Unknown');
    
    return (
      <ModernCard>
        <CardContent sx={{ p: { xs: 2, sm: 4 } }}>
          <Box sx={{ textAlign: 'center', mb: 3 }}>
            <GradientAvatar sx={{ mx: 'auto', mb: 2 }}>
              <VerifiedUserIcon sx={{ fontSize: '2.5rem' }} />
            </GradientAvatar>
            <Typography variant="h4" component="h2" sx={{ fontWeight: 800, mb: 1 }}>
              Confirmed Assessment
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 2 }}>
              This represents the complete analysis based on the provided image and your responses.
            </Typography>
          </Box>
          
          <Paper variant="outlined" sx={{ p: 3, backgroundColor: alpha(theme.palette.background.default, 0.5), borderRadius: 2, mb: 3 }}>
            <Typography variant="h5" color="primary.main" sx={{ fontWeight: 700, mb: 2, textAlign: 'center' }}>
              {diagnosisData?.condition || 'Diagnosis Complete'}
            </Typography>
            <Typography variant="body1" sx={{ fontStyle: 'italic', textAlign: 'center', mb: 2 }}>
              <strong>Confidence:</strong> {diagnosisData?.confidence || 'N/A'}
            </Typography>
            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>Clinical Reasoning:</Typography>
            <Typography variant="body2" sx={{ mb: 2 }}>
              {diagnosisData?.reasoning || 'Analysis complete.'}
            </Typography>
            <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>Impact of Your Answers:</Typography>
            <Typography variant="body2" sx={{ mb: 2 }}>
              {(refinedDiagnosis as any)?.impact_of_qa || 'Your responses helped refine the diagnosis.'}
            </Typography>
            
            {visualData && (
              <>
                <Divider sx={{ my: 2 }} />
                <Typography variant="subtitle1" sx={{ fontWeight: 600, mb: 1 }}>Visual Assessment from Image:</Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  <strong>Skin Type:</strong> {visualData.assessed_skin_type || 'N/A'}
                </Typography>
                <Typography variant="body2" sx={{ mb: 1 }}>
                  <strong>Fitzpatrick Phototype:</strong> {visualData.assessed_phototype || 'N/A'}
                </Typography>
                <Typography variant="body2">
                  <strong>Analysis Notes:</strong> {visualData.skin_analysis_notes || 'N/A'}
                </Typography>
              </>
            )}
          </Paper>

          {differentialData && differentialData.length > 0 && (
            <Box sx={{ mt: 3 }}>
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 2, textAlign: 'center' }}>Refined Differential Diagnoses</Typography>
              <Paper variant="outlined" sx={{ p: 2, backgroundColor: alpha(theme.palette.secondary.main, 0.05), borderRadius: 2 }}>
                {differentialData.map((diag: string, index: number) => (
                  <Box key={index} sx={{ mb: index < differentialData.length - 1 ? 1 : 0 }}>
                    <Typography variant="body2" sx={{ 
                      display: 'flex', 
                      alignItems: 'flex-start',
                      '&:before': {
                        content: `"${index + 1}."`,
                        minWidth: '20px',
                        color: 'secondary.main',
                        fontWeight: 600,
                        mr: 1
                      }
                    }}>
                      {diag}
                    </Typography>
                    {index < differentialData.length - 1 && (
                      <Divider sx={{ mt: 1, opacity: 0.3 }} />
                    )}
                  </Box>
                ))}
              </Paper>
            </Box>
          )}

          {/* Progressive Streaming Treatment Status Section */}
          <Box sx={{ mt: 3 }}>
            {treatmentRecommendations ? (
              <Paper variant="outlined" sx={{ p: 3, backgroundColor: alpha(theme.palette.success.main, 0.05), borderRadius: 2, border: `1px solid ${alpha(theme.palette.success.main, 0.3)}` }}>
                <Typography variant="h6" sx={{ fontWeight: 600, mb: 2, color: 'success.main', textAlign: 'center' }}>
                  ✅ Treatment Plan Generated
                </Typography>
                <Typography variant="body2" sx={{ textAlign: 'center', color: 'text.secondary' }}>
                  Your personalized treatment recommendations have been generated based on the confirmed diagnosis. 
                  The complete treatment plan will be displayed below.
                </Typography>
                {progressiveMode && (
                  <Chip 
                    label="Progressive Streaming" 
                    size="small" 
                    sx={{ mt: 2, display: 'block', mx: 'auto', width: 'fit-content' }}
                    color="success"
                  />
                )}
              </Paper>
            ) : treatmentError ? (
              <Paper variant="outlined" sx={{ p: 3, backgroundColor: alpha(theme.palette.warning.main, 0.05), borderRadius: 2, border: `1px solid ${alpha(theme.palette.warning.main, 0.3)}` }}>
                <Typography variant="h6" sx={{ fontWeight: 600, mb: 2, color: 'warning.main', textAlign: 'center' }}>
                  ⚠️ Treatment Generation Issue
                </Typography>
                <Typography variant="body2" sx={{ textAlign: 'center', color: 'text.secondary' }}>
                  While your diagnosis is complete, there was an issue generating the treatment plan: {treatmentError}
                </Typography>
                {progressiveMode && (
                  <Button 
                    variant="outlined" 
                    onClick={() => streamTreatmentRecommendations(refinedDiagnosis)}
                    disabled={isStreamingTreatment}
                    sx={{ mt: 2, display: 'block', mx: 'auto' }}
                  >
                    {isStreamingTreatment ? <CircularProgress size={20} /> : 'Retry Treatment Generation'}
                  </Button>
                )}
              </Paper>
            ) : isStreamingTreatment ? (
              <Paper variant="outlined" sx={{ p: 3, backgroundColor: alpha(theme.palette.primary.main, 0.05), borderRadius: 2, border: `1px solid ${alpha(theme.palette.primary.main, 0.3)}` }}>
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', mb: 2 }}>
                  <CircularProgress size={24} sx={{ mr: 2 }} />
                  <Typography variant="h6" sx={{ fontWeight: 600, color: 'primary.main' }}>
                    🧬 Streaming Treatment Plan...
                  </Typography>
                </Box>
                <Typography variant="body2" sx={{ textAlign: 'center', color: 'text.secondary', mb: 2 }}>
                  {loadingMessage || "Generating comprehensive treatment recommendations based on your diagnosis..."}
                </Typography>
                <Typography variant="caption" sx={{ textAlign: 'center', color: 'text.secondary', display: 'block', mb: 2, fontStyle: 'italic' }}>
                  Processing time: 1-3 minutes. Please keep this page open.
                </Typography>
                <Box sx={{ display: 'flex', justifyContent: 'center', gap: 1, mb: 2 }}>
                <Chip 
                    label="Advanced AI Processing" 
                  size="small" 
                    sx={{ fontSize: '0.75rem' }}
                  color="primary"
                    variant="outlined"
                  />
                  <Chip 
                    label="Evidence-Based" 
                    size="small" 
                    sx={{ fontSize: '0.75rem' }}
                    color="secondary"
                    variant="outlined"
                  />
                </Box>
                <LinearProgress 
                  sx={{ 
                    height: 6, 
                    borderRadius: 3,
                    backgroundColor: alpha(theme.palette.primary.main, 0.1),
                    '& .MuiLinearProgress-bar': {
                      borderRadius: 3,
                      backgroundColor: theme.palette.primary.main
                    }
                  }} 
                />
              </Paper>
            ) : (
              <Paper variant="outlined" sx={{ p: 3, backgroundColor: alpha(theme.palette.info.main, 0.05), borderRadius: 2, border: `1px solid ${alpha(theme.palette.info.main, 0.3)}` }}>
                <Typography variant="h6" sx={{ fontWeight: 600, mb: 2, color: 'info.main', textAlign: 'center' }}>
                  🔄 Preparing Treatment Generation...
                </Typography>
                <Typography variant="body2" sx={{ textAlign: 'center', color: 'text.secondary' }}>
                  {progressiveMode ? 
                    "Progressive streaming enabled. Treatment recommendations will be generated separately for optimal performance." :
                    "Please wait while we generate your personalized treatment recommendations based on the confirmed diagnosis."
                  }
                </Typography>
              </Paper>
            )}
          </Box>
        </CardContent>
      </ModernCard>
    );
  }

  return (
    <ModernCard>
      <CardContent sx={{ p: { xs: 2, sm: 4 } }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
          <GradientAvatar sx={{ mr: 2 }}><ChatIcon /></GradientAvatar>
          <Box>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>Interactive Consultation</Typography>
            {questionBatch.reasoning && <Typography variant="body2" color="text.secondary">{questionBatch.reasoning}</Typography>}
          </Box>
        </Box>

        <FormControl component="fieldset" fullWidth>
          {questionBatch.questions && questionBatch.questions.length > 0 ? questionBatch.questions.map((q: ChatbotQuestion) => (
            <Box key={q.question_id} sx={{ mb: 3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                <Typography variant="subtitle1" component="label" sx={{ fontWeight: 600 }}>{q.question_text}</Typography>
                <Tooltip title={q.rationale} arrow>
                  <IconButton size="small" sx={{ ml: 1 }}>
                    <HelpOutlineIcon fontSize="inherit" />
                  </IconButton>
                </Tooltip>
              </Box>
              {q.allow_multiple_selection ? (
                <FormGroup>
                  {q.options && q.options.map((option) => (
                    <Box key={option}>
                    <FormControlLabel
                      control={
                        <Checkbox
                          checked={(responses[q.question_id] as string[] || []).includes(option)}
                          onChange={(e) => handleMultipleResponseChange(q.question_id, option, e.target.checked)}
                        />
                      }
                      label={option}
                    />
                      {option.toLowerCase().includes('other') && 
                       (responses[q.question_id] as string[] || []).includes(option) && (
                        <TextField
                          size="small"
                          placeholder="Please specify..."
                          value={otherInputs[q.question_id] || ''}
                          onChange={(e: React.ChangeEvent<HTMLInputElement>) => handleOtherInputChange(q.question_id, e.target.value)}
                          sx={{ ml: 4, mt: 1, maxWidth: '300px' }}
                          variant="outlined"
                        />
                      )}
                    </Box>
                  ))}
                </FormGroup>
              ) : (
                <RadioGroup
                  name={q.question_id}
                  value={responses[q.question_id] || ''}
                  onChange={(e) => handleResponseChange(q.question_id, e.target.value)}
                >
                  {q.options && q.options.map((option) => (
                    <Box key={option}>
                      <FormControlLabel value={option} control={<Radio />} label={option} />
                                             {option.toLowerCase().includes('other') && 
                        responses[q.question_id] === option && (
                         <TextField
                           size="small"
                           placeholder="Please specify..."
                           value={otherInputs[q.question_id] || ''}
                           onChange={(e: React.ChangeEvent<HTMLInputElement>) => handleOtherInputChange(q.question_id, e.target.value)}
                           sx={{ ml: 4, mt: 1, maxWidth: '300px' }}
                           variant="outlined"
                         />
                       )}
                    </Box>
                  ))}
                </RadioGroup>
              )}
            </Box>
          )) : (
            <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
              No questions available at this time.
            </Typography>
          )}
        </FormControl>
        
        {(isGeneratingQuestion || isStreamingTreatment) && (
          <ModernCard sx={{ mt: 3, position: 'relative', overflow: 'hidden' }}>
            <CardContent sx={{ 
              textAlign: 'center', 
              position: 'relative',
              background: `linear-gradient(135deg, ${alpha(theme.palette.primary.light, 0.1)} 0%, ${alpha(theme.palette.secondary.light, 0.1)} 100%)`,
              '&::before': {
                content: '""',
                position: 'absolute',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                background: `linear-gradient(45deg, 
                  ${alpha(theme.palette.primary.light, 0.1)}, 
                  ${alpha(theme.palette.primary.main, 0.2)},
                  ${alpha(theme.palette.secondary.light, 0.1)})`,
                backgroundSize: '400% 400%',
                animation: 'gradient 3s ease infinite',
                '@keyframes gradient': {
                  '0%': { backgroundPosition: '0% 50%' },
                  '50%': { backgroundPosition: '100% 50%' },
                  '100%': { backgroundPosition: '0% 50%' }
                },
                zIndex: 0,
              }
            }}>
              <Box sx={{ position: 'relative', zIndex: 1 }}>
                {/* Icon Container */}
                <Box sx={{
                  width: 80,
                  height: 80,
                  borderRadius: '50%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                  margin: '0 auto',
                  mb: 3,
                  boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
                  animation: 'pulse 2s ease-in-out infinite',
                  '@keyframes pulse': {
                    '0%, 100%': { transform: 'scale(1)' },
                    '50%': { transform: 'scale(1.05)' }
                  }
                }}>
                  <Psychology sx={{ fontSize: '2.5rem', color: 'white' }} />
                </Box>
                
                {/* Progress Indicator */}
                <Box sx={{ position: 'relative', display: 'inline-flex', mb: 2 }}>
                  <CircularProgress 
                    size={60} 
                    thickness={4}
                    sx={{ 
                      color: theme.palette.primary.main,
                      animation: 'spin 1s linear infinite',
                      '@keyframes spin': {
                        '0%': { transform: 'rotate(0deg)' },
                        '100%': { transform: 'rotate(360deg)' }
                      }
                    }} 
                  />
                  <Box sx={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    bottom: 0,
                    right: 0,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}>
                    <AutoAwesome sx={{ color: theme.palette.primary.main, fontSize: '1.5rem' }} />
                  </Box>
                </Box>
                
                {/* Title */}
                <Typography variant="h6" sx={{ 
                  fontWeight: 700,
                  mb: 1,
                  background: `linear-gradient(90deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                  backgroundClip: 'text'
                }}>
                  AI Processing
                </Typography>
                
                {/* Loading Message */}
                <Typography variant="body2" color="text.secondary" sx={{ 
                  maxWidth: '300px',
                  margin: '0 auto',
                  lineHeight: 1.5
                }}>
                  {loadingMessage || (
                    isStreamingTreatment ? 
                      "Generating comprehensive treatment plan..." : 
                      questionBatch.isLikelyFinal ? 
                        "Confirming diagnosis..." : 
                        "Processing your response..."
                  )}
                </Typography>
                
                {/* Animated Progress Dots */}
                <Box sx={{
                  display: 'flex',
                  justifyContent: 'center',
                  gap: 1,
                  mt: 2
                }}>
                  {[0, 1, 2].map((i) => (
                    <Box key={i} sx={{
                      width: 8,
                      height: 8,
                      borderRadius: '50%',
                      bgcolor: theme.palette.primary.main,
                      animation: `bounce 1.4s ease-in-out infinite both`,
                      animationDelay: `${i * 0.16}s`,
                      '@keyframes bounce': {
                        '0%, 80%, 100%': { transform: 'scale(0)' },
                        '40%': { transform: 'scale(1.0)' }
                      }
                    }} />
                  ))}
                </Box>
              </Box>
            </CardContent>
          </ModernCard>
        )}
        
        <Box sx={{ mt: 3, textAlign: 'right' }}>
          <Button 
            variant="contained" 
            onClick={() => {
              console.log('🔍 DEBUG Submit button clicked!');
              console.log('🔍 DEBUG isLoading:', isLoading);
              console.log('🔍 DEBUG isStreamingTreatment:', isStreamingTreatment);
              console.log('🔍 DEBUG hasValidResponses():', hasValidResponses());
              handleSubmit();
            }} 
            disabled={isLoading || isStreamingTreatment || !hasValidResponses()}
          >
            {isLoading ? (
              <CircularProgress size={24} />
            ) : isStreamingTreatment ? (
              <>
                <CircularProgress size={20} sx={{ mr: 1 }} />
                Streaming Treatment...
              </>
            ) : (
              'Submit & Continue'
            )}
          </Button>
        </Box>
        {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
      </CardContent>
    </ModernCard>
  );
};

export default InteractiveDiagnosis;