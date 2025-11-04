import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Container,
  Stepper,
  Step,
  StepLabel,
  CircularProgress,
  Paper,
  styled,
  useTheme,
  Stack,
  Alert,
  Divider
} from '@mui/material';
import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import PhotoIcon from '@mui/icons-material/Photo';
import { useNavigate, useParams } from 'react-router-dom';
import { Camera } from '../components/Camera';
import { FaceMeshOverlay } from '../components/FaceMeshOverlay';
import { AnalysisResults } from '../components/AnalysisResults';
import { useFaceMesh } from '../hooks/useFaceMesh';
import { analyzeImage, getMockAnalysisResult } from '../api/skinAnalysisApi';
import CameraLoadingScreen from '../components/CameraLoadingScreen';
import apiService, { AnalysisResult as ApiAnalysisResult } from '../services/api';
import InteractiveDiagnosis from '../components/InteractiveDiagnosis';
import { PreAnalysisQuestionnaire } from '../components/PreAnalysisQuestionnaire';

import PatientSelectionDialog from '../components/PatientSelectionDialog';
import NewPatientForm from '../components/NewPatientForm';
import { PatientDetails } from '../services/api';

// Styled components for CapacitorJS-inspired layout
const PageContainer = styled(Box)(({ theme }) => ({
  background: `linear-gradient(135deg, ${theme.palette.background.default} 0%, ${theme.palette.primary.dark}10 100%)`,
  minHeight: '100vh',
  width: '100%',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'flex-start',
  paddingTop: theme.spacing(1),
  paddingBottom: theme.spacing(2),
  paddingLeft: theme.spacing(1),
  paddingRight: theme.spacing(1),
  [theme.breakpoints.up('sm')]: {
  paddingTop: theme.spacing(2),
  paddingBottom: theme.spacing(4),
    paddingLeft: theme.spacing(2),
    paddingRight: theme.spacing(2),
  },
}));

const HeaderTitle = styled(Typography)(({ theme }) => ({
  fontWeight: 800,
  marginBottom: theme.spacing(1),
  background: `linear-gradient(90deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  WebkitBackgroundClip: 'text',
  WebkitTextFillColor: 'transparent',
  backgroundClip: 'text',
  textFillColor: 'transparent',
  fontSize: '1.5rem',
  [theme.breakpoints.up('sm')]: {
    fontSize: '2rem',
  },
  [theme.breakpoints.up('md')]: {
    fontSize: '2.5rem',
  },
}));

const SubTitle = styled(Typography)(({ theme }) => ({
  color: theme.palette.text.secondary,
  marginBottom: theme.spacing(2),
  maxWidth: '700px',
  margin: '0 auto',
  textAlign: 'center',
  fontSize: '0.9rem',
  paddingX: theme.spacing(1),
  [theme.breakpoints.up('sm')]: {
    fontSize: '1rem',
    marginBottom: theme.spacing(4),
  },
}));

const StyledPaper = styled(Paper)(({ theme }) => ({
  backgroundColor: theme.palette.mode === 'dark' ? theme.palette.grey[800] : 'white',
  borderRadius: theme.shape.borderRadius * 2,
  overflow: 'hidden',
  boxShadow: '0 8px 32px rgba(0,0,0,0.12)',
  padding: theme.spacing(2),
  width: '100%',
  maxWidth: '500px',
  margin: '0 auto',
  position: 'relative',
  [theme.breakpoints.up('sm')]: {
    padding: theme.spacing(3),
  },
  [theme.breakpoints.up('md')]: {
    padding: theme.spacing(4),
  },
}));

const StepperContainer = styled(Box)(({ theme }) => ({
  backgroundColor: theme.palette.background.paper,
  borderRadius: theme.shape.borderRadius * 2,
  padding: theme.spacing(1, 1.5),
  marginBottom: theme.spacing(2),
  boxShadow: '0 4px 20px rgba(0,0,0,0.06)',
  width: '100%',
  maxWidth: '800px',
  margin: '0 auto',
  [theme.breakpoints.up('sm')]: {
    padding: theme.spacing(1.5, 2),
  },
}));

const ActionButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.shape.borderRadius * 4,
  padding: theme.spacing(1, 2),
  fontWeight: 700,
  textTransform: 'none',
  boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
  transition: 'transform 0.2s ease',
  fontSize: '0.875rem',
  [theme.breakpoints.up('sm')]: {
    padding: theme.spacing(1.2, 4),
    fontSize: '1rem',
  },
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 6px 12px rgba(0,0,0,0.2)',
  },
}));

// Create a special styled container for analysis results
const ResultsContainer = styled(Box)(({ theme }) => ({
  width: '100%',
  padding: theme.spacing(1),
  marginTop: theme.spacing(1),
  marginBottom: theme.spacing(2),
  [theme.breakpoints.up('sm')]: {
    padding: theme.spacing(2),
  },
  [theme.breakpoints.up('md')]: {
    padding: theme.spacing(3),
  },
}));

const UploadButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.shape.borderRadius * 4,
  padding: theme.spacing(1.2, 4),
  fontWeight: 700,
  textTransform: 'none',
  boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
  transition: 'transform 0.2s ease',
  marginTop: theme.spacing(2),
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 6px 12px rgba(0,0,0,0.2)',
  },
}));

const steps = [
  { label: 'Pre-Assessment', description: 'Answer key questions' },
  { label: 'Take Photo', description: 'Capture your face' },
  { label: 'Review Results', description: 'View your detailed analysis' },
];

export const AnalysisPage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const { id } = useParams<{ id?: string }>();
  const [activeStep, setActiveStep] = useState(0);
  
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [analysisResult, setAnalysisResult] = useState<ApiAnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showCameraLoading, setShowCameraLoading] = useState<boolean>(true);
  const [showInteractiveDiagnosis, setShowInteractiveDiagnosis] = useState<boolean>(false);
  
  // NEW: State for questions-first flow
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [staticContext, setStaticContext] = useState<any>(null);

  // NEW: Patient management state
  const [selectedPatient, setSelectedPatient] = useState<PatientDetails | null>(null);
  const [showPatientSelection, setShowPatientSelection] = useState<boolean>(false);
  const [showNewPatientForm, setShowNewPatientForm] = useState<boolean>(false);
  const [isDoctor, setIsDoctor] = useState<boolean>(false);
  
  // Add a ref for the file input element
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const { faceMeshPoints, isProcessing, error: faceMeshError } = useFaceMesh({
    imageData: capturedImage,
  });

  // Check if user is a doctor and show patient selection
  useEffect(() => {
    const checkUserRole = async () => {
      try {
        const userRole = localStorage.getItem('user_role');
        const isDoctorRole = userRole === 'doctor' || userRole === 'admin' || userRole === 'super_admin';
        setIsDoctor(isDoctorRole);
        
        // Note: Patient selection is now handled inline in renderStepContent() when embedded
      } catch (error) {
        console.error('Error checking user role:', error);
      }
    };
    
    checkUserRole();
  }, [id, selectedPatient]);

  // Fetch analysis by ID if it exists
  useEffect(() => {
    const fetchAnalysisById = async () => {
      if (!id) return;
      
      try {
        setIsLoading(true);
        setError(null);
        
        const response = await apiService.getAnalysisById(Number(id));
        
        if (response.success && response.data) {
          console.log('Analysis data loaded:', response.data);
          
          // Log more details about the data structure to help diagnose issues
          console.log('RESPONSE DEBUG - Structure check:', {
            hasOriginalImage: !!response.data.originalImage,
            hasProcessedImage: !!response.data.processedImage,
            hasFaceMeshPoints: Array.isArray(response.data.faceMeshPoints) && response.data.faceMeshPoints.length > 0,
            hasConditions: Array.isArray(response.data.conditions) && response.data.conditions.length > 0,
            conditionsCount: Array.isArray(response.data.conditions) ? response.data.conditions.length : 0,
            hasSummary: !!response.data.summary,
            faceDetected: !!response.data.faceDetected,
            skinType: response.data.skinType || 'Not available',
            skinTone: response.data.skinTone || 'Not available',
            skinToneValue: response.data.skinTone,
            skinTypeValue: response.data.skinType,
            analysisId: response.analysis_id || 'Not available'
          });
          
          setAnalysisResult(response.data as unknown as ApiAnalysisResult);
          
          // If we have an image, set it
          if (response.data.originalImage) {
            setCapturedImage(response.data.originalImage);
          }
          
          // Skip to results step (step 2 in new flow)
          setActiveStep(2);
        } else {
          setError(response.error || 'Failed to load analysis');
        }
      } catch (err: any) {
        console.error('Error loading analysis:', err);
        setError(`Failed to load analysis #${id}: ${err.message}`);
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchAnalysisById();
  }, [id]);

  const handleCameraLoadingComplete = () => {
    setShowCameraLoading(false);
  };

  const handleImageCapture = (imageData: string) => {
    setCapturedImage(imageData);
    handleAnalyzeImage(imageData);
  };

  const handleAnalyzeImage = async (imageData: string = capturedImage || '') => {
    if (!imageData) return;
    
    const MAX_RETRIES = 3;
    const TIMEOUT_MS = 180000; // 3 minutes timeout (same as API service)
    
    for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    try {
      setIsAnalyzing(true);
      setError(null);
        
        console.log(`🔍 Analysis attempt ${attempt}/${MAX_RETRIES} starting...`);
      
      // Extract base64 data from the image string (remove data:image/jpeg;base64, prefix)
      const base64Data = imageData.includes('base64,') 
        ? imageData.split('base64,')[1]
        : imageData;
      
      // Collect device metadata
      const deviceInfo = {
        userAgent: navigator.userAgent,
        platform: navigator.platform,
        vendor: navigator.vendor,
        language: navigator.language
      };
      
      // Collect screen information
      const screenSize = {
        width: window.innerWidth,
        height: window.innerHeight
      };
      
      // Get browser info
      const browserInfo = getBrowserInfo();
      
      // Log userId to check if it's available
      const userId = localStorage.getItem('user_id');
      console.log('PERSISTENCE DEBUG - User authentication info:', {
        userId: userId,
        authToken: localStorage.getItem('auth_token') ? 'Present' : 'Missing',
        userRole: localStorage.getItem('user_role')
      });
      
        // Create AbortController for manual timeout control
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);

        // Retrieve static answers from sessionStorage if we have a session ID
        let staticAnswers = null;
        if (sessionId) {
          const storedData = sessionStorage.getItem(`static_answers_${sessionId}`);
          if (storedData) {
            staticAnswers = JSON.parse(storedData);
          }
        }

        // Call API with retry information and static context
      const response = await apiService.analyzeSkin({
        image: base64Data,
        includeHeatmap: true,
        detectionThreshold: 0.4,
        
          // NEW: Include static context if available
          session_id: sessionId || undefined,
          static_context: staticAnswers || undefined,
          
          // NEW: Include patient ID if selected (for doctors)
          patient_id: selectedPatient?.id || undefined,
        
          // Add retry metadata
          retryAttempt: attempt,
          maxRetries: MAX_RETRIES,
          
          // Existing metadata
        userId: userId || undefined,
        deviceInfo,
        screenSize,
        browserInfo,
        lightingCondition: detectLightingCondition()
      });

        clearTimeout(timeoutId);
      
      if (response.success && response.data) {
          console.log('✅ Analysis successful on attempt:', attempt);
        console.log('API Response:', response);
        console.log('Heatmap Data:', response.data.heatmapData);
        console.log('Original Image (first 100 chars):', response.data.originalImage?.substring(0, 100));
        
        // Store the analysis result
        setAnalysisResult(response.data as unknown as ApiAnalysisResult);
        
        // Check if we have an analysis_id and log it
        if (response.analysis_id) {
          console.log('PERSISTENCE DEBUG - Analysis saved with ID:', response.analysis_id);
          // We could store this ID for reference or redirect
          const analysisId = response.analysis_id;
          
          // Optionally, you could update the URL to include the analysis ID
          // without triggering a page reload
          window.history.replaceState(
            {}, 
            '', 
            `/DermaDetectAIskinai/analysis/${analysisId}`
          );
        } else {
          console.log('PERSISTENCE DEBUG - No analysis_id received from API');
        }
        
        setActiveStep(2); // Skip to final results in new flow
          
          // Success - break retry loop
          break;
          
      } else {
          throw new Error(response.error || 'Unknown error during analysis');
      }
        
    } catch (err: any) {
        console.error(`❌ Analysis attempt ${attempt} failed:`, err);
        
        // Handle different error types
        const isTimeoutError = err.name === 'AbortError' || 
                              err.code === 'ECONNABORTED' || 
                              err.message?.includes('timeout') ||
                              err.response?.status === 524 ||
                              err.response?.status === 504 ||
                              err.response?.status === 408;
        
        if (isTimeoutError) {
          console.log(`⏱️ Timeout/connection error on attempt ${attempt}`);
        }
        
        // If this is the last attempt, set final error
        if (attempt === MAX_RETRIES) {
          const errorMessage = isTimeoutError 
            ? `Analysis failed after ${MAX_RETRIES} attempts due to connection timeout. Please check your internet connection and try again.`
            : err.message || 'Failed to analyze image';
            
          setError(errorMessage);
          console.error('❌ All analysis attempts failed');
      
          // Log the error for debugging
      const errorData = {
        errorMessage: err.message,
            attempts: MAX_RETRIES,
            finalError: true,
            isTimeoutError,
        requestPayload: {
          includeHeatmap: true,
          detectionThreshold: 0.4,
          browserInfo: getBrowserInfo(),
          lightingCondition: detectLightingCondition()
        }
      };
      
      try {
        await apiService.debugLog(errorData);
      } catch (logError) {
        console.error('Failed to log error:', logError);
      }
        } else {
          // Wait before retry with exponential backoff
          const waitTime = 2000 * attempt; // 2s, 4s, 6s
          console.log(`⏳ Waiting ${waitTime}ms before retry ${attempt + 1}...`);
          await new Promise(resolve => setTimeout(resolve, waitTime));
        }
      }
    }
    
      setIsAnalyzing(false);
  };

  // Helper function to detect browser info
  const getBrowserInfo = () => {
    const userAgent = navigator.userAgent;
    let browserName = "Unknown";
    
    if (userAgent.match(/chrome|chromium|crios/i)) {
      browserName = "Chrome";
    } else if (userAgent.match(/firefox|fxios/i)) {
      browserName = "Firefox";
    } else if (userAgent.match(/safari/i)) {
      browserName = "Safari";
    } else if (userAgent.match(/opr\//i)) {
      browserName = "Opera";
    } else if (userAgent.match(/edg/i)) {
      browserName = "Edge";
    }
    
    return browserName;
  };
  
  // Helper function to estimate lighting conditions based on image brightness
  const detectLightingCondition = () => {
    // In a real app, you could analyze the image to detect lighting
    // For now, we'll return a default value
    return "unknown";
  };

  // NEW: Handler for completing pre-analysis questionnaire
  const handleQuestionnaireComplete = (newSessionId: string) => {
    console.log('Questionnaire completed, proceeding to photo capture');
    setSessionId(newSessionId);
    setStaticContext({ sessionId: newSessionId });
    setActiveStep(1); // Move directly to photo capture
  };

  const handleRetake = () => {
    setCapturedImage(null);
    setAnalysisResult(null);
    setActiveStep(0);
    // Reset new flow state
    setSessionId(null);
    setStaticContext(null);
  };

  // Add file upload handler
  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    
    // Reset the file input value to allow selecting the same file again
    if (event.target) {
      event.target.value = '';
    }

    // Check file type
    if (!file.type.match('image.*')) {
      setError("Please select an image file (JPEG, PNG, etc.)");
      return;
    }

    // Check file size (limit to 10MB)
    if (file.size > 10 * 1024 * 1024) {
      setError("Image file is too large. Maximum size is 10MB.");
      return;
    }

    // Read the file and convert to base64
    const reader = new FileReader();
    reader.onload = (e: ProgressEvent<FileReader>) => {
      const imageData = e.target?.result as string;
      setCapturedImage(imageData);
      handleAnalyzeUploadedImage(imageData);
    };
    reader.onerror = () => {
      setError("Failed to read the selected file. Please try again.");
    };
    reader.readAsDataURL(file);
  };

  // Special analysis handler for uploaded images
  const handleAnalyzeUploadedImage = async (imageData: string) => {
    if (!imageData) return;
    
    const MAX_RETRIES = 3;
    const TIMEOUT_MS = 180000; // 3 minutes timeout (same as API service)
    
    for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
    try {
      setIsAnalyzing(true);
      setError(null);
        
        console.log(`🔍 Uploaded image analysis attempt ${attempt}/${MAX_RETRIES} starting...`);
      
      // Extract base64 data from the image string (remove data:image/jpeg;base64, prefix)
      const base64Data = imageData.includes('base64,') 
        ? imageData.split('base64,')[1]
        : imageData;
      
      // Use the same metadata collection as the regular analysis
      const deviceInfo = {
        userAgent: navigator.userAgent,
        platform: navigator.platform,
        vendor: navigator.vendor,
        language: navigator.language
      };
      
      const screenSize = {
        width: window.innerWidth,
        height: window.innerHeight
      };
      
      const browserInfo = getBrowserInfo();
      
      // Log userId to verify which value we're using
      const userId = localStorage.getItem('user_id');
      console.log('PERSISTENCE DEBUG - Uploaded image analysis user auth info:', {
        userId: userId,
        authToken: localStorage.getItem('auth_token') ? 'Present' : 'Missing'
      });
      
        // Create AbortController for manual timeout control
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);
        
        // Retrieve static answers from sessionStorage if we have a session ID
        let staticAnswers = null;
        if (sessionId) {
          const storedData = sessionStorage.getItem(`static_answers_${sessionId}`);
          if (storedData) {
            staticAnswers = JSON.parse(storedData);
          }
        }

        // Call API with isUploadedImage flag set to true and retry metadata
      const response = await apiService.analyzeSkin({
        image: base64Data,
        includeHeatmap: true,
        detectionThreshold: 0.4,
        isUploadedImage: true, // Set flag for uploaded image
          
          // NEW: Include static context if available
          session_id: sessionId || undefined,
          static_context: staticAnswers || undefined,
          
          // Add retry metadata
          retryAttempt: attempt,
          maxRetries: MAX_RETRIES,
        
        // Add the same metadata as regular capture
        userId: userId || undefined,
        deviceInfo,
        screenSize,
        browserInfo,
        lightingCondition: detectLightingCondition()
      });

        clearTimeout(timeoutId);
      
      if (response.success && response.data) {
          console.log('✅ Uploaded image analysis successful on attempt:', attempt);
        console.log('API Response for uploaded image:', response);
        setAnalysisResult(response.data as unknown as ApiAnalysisResult);
        
        // Check if we have an analysis_id and log it
        if (response.analysis_id) {
          console.log('PERSISTENCE DEBUG - Uploaded image analysis saved with ID:', response.analysis_id);
          // Update the URL to include the analysis ID
          window.history.replaceState(
            {}, 
            '', 
            `/DermaDetectAIskinai/analysis/${response.analysis_id}`
          );
        } else {
          console.log('PERSISTENCE DEBUG - No analysis_id received from API for uploaded image');
        }
        
        setActiveStep(2); // Skip to final results in new flow
          
          // Success - break retry loop
          break;
          
      } else {
          throw new Error(response.error || 'Unknown error during analysis');
      }
        
    } catch (err: any) {
        console.error(`❌ Uploaded image analysis attempt ${attempt} failed:`, err);
        
        // Handle different error types
        const isTimeoutError = err.name === 'AbortError' || 
                              err.code === 'ECONNABORTED' || 
                              err.message?.includes('timeout') ||
                              err.response?.status === 524 ||
                              err.response?.status === 504 ||
                              err.response?.status === 408;
        
        if (isTimeoutError) {
          console.log(`⏱️ Timeout/connection error on uploaded image attempt ${attempt}`);
        }
        
        // If this is the last attempt, set final error
        if (attempt === MAX_RETRIES) {
          const errorMessage = isTimeoutError 
            ? `Uploaded image analysis failed after ${MAX_RETRIES} attempts due to connection timeout. Please check your internet connection and try again.`
            : err.message || 'Failed to analyze image';
            
          setError(errorMessage);
          console.error('❌ All uploaded image analysis attempts failed');
          
          // Log the error for debugging
      try {
        await apiService.debugLog({
          errorMessage: err.message,
              attempts: MAX_RETRIES,
              finalError: true,
              isTimeoutError,
          requestPayload: {
            isUploadedImage: true,
            includeHeatmap: true,
            detectionThreshold: 0.4,
            browserInfo: getBrowserInfo(),
            lightingCondition: detectLightingCondition()
          }
        });
      } catch (logError) {
        console.error('Failed to log error:', logError);
      }
        } else {
          // Wait before retry with exponential backoff
          const waitTime = 2000 * attempt; // 2s, 4s, 6s
          console.log(`⏳ Waiting ${waitTime}ms before uploaded image retry ${attempt + 1}...`);
          await new Promise(resolve => setTimeout(resolve, waitTime));
        }
      }
    }
    
      setIsAnalyzing(false);
  };

  // Trigger file input click
  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  // === PATIENT MANAGEMENT HANDLERS ===

  const handlePatientSelected = (patient: PatientDetails | null, isNew: boolean) => {
    if (isNew) {
      // Show new patient form (embedded or dialog mode)
      setShowPatientSelection(false);
      setShowNewPatientForm(true);
    } else if (patient) {
      // Patient selected, proceed with analysis flow
      setSelectedPatient(patient);
      setShowPatientSelection(false);
      console.log('Patient selected for analysis:', patient);
    }
  };

  const handleNewPatientCreated = (patient: PatientDetails) => {
    setSelectedPatient(patient);
    setShowNewPatientForm(false);
    console.log('New patient created for analysis:', patient);
  };

  const handlePatientSelectionClose = () => {
    if (!selectedPatient && isDoctor) {
      // If doctor cancels patient selection, go back to dashboard or previous page
      navigate(-1);
    } else {
      setShowPatientSelection(false);
    }
  };

  const handleNewPatientFormClose = () => {
    setShowNewPatientForm(false);
    // In embedded mode, we don't need to set showPatientSelection since it's handled in the step content
    if (!isDoctor || selectedPatient) {
      setShowPatientSelection(true); // Go back to patient selection in dialog mode
    }
  };

  const renderStepContent = () => {
    // Show loading state when fetching analysis by ID
    if (isLoading) {
      return (
        <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', py: 4 }}>
          <CircularProgress size={60} thickness={4} />
          <Typography variant="h6" sx={{ mt: 2 }}>
            Loading Analysis #{id}
          </Typography>
        </Box>
      );
    }
    
    switch (activeStep) {
      case 0:
        // NEW: Pre-Analysis Questionnaire - only show if patient is selected or user is not a doctor
        if (isDoctor && !selectedPatient) {
          // Show embedded patient selection or new patient form
          if (showNewPatientForm) {
            return (
              <Box width="100%">
                <NewPatientForm
                  open={true}
                  onClose={handleNewPatientFormClose}
                  onPatientCreated={handleNewPatientCreated}
                  embedded={true}
                />
              </Box>
            );
          }
          
          return (
            <Box width="100%">
              <PatientSelectionDialog
                open={true}
                onClose={handlePatientSelectionClose}
                onPatientSelected={handlePatientSelected}
                embedded={true}
              />
            </Box>
          );
        }
        
        return (
          <Box width="100%">
            <PreAnalysisQuestionnaire
              onComplete={handleQuestionnaireComplete}
              onError={(error) => setError(error)}
            />
          </Box>
        );
      case 1:
        // Photo Capture Step (moved from case 0)
        return (
          <Box width="100%" maxWidth="800px" sx={{ margin: '0 auto' }}>
            <Box position="relative" sx={{ display: 'flex', justifyContent: 'center' }}>
              {/* Camera component with overlay */}
              <Box 
                sx={{
                  opacity: showCameraLoading ? 0 : 1,
                  transition: 'opacity 0.5s ease-in-out',
                  position: 'relative',
                  zIndex: showCameraLoading ? 0 : 1,
                  width: '100%',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center'
                }}
              >
                {isAnalyzing ? (
                  <StyledPaper elevation={0} sx={{ mt: 1 }}>
                    <Box sx={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', py: 4 }}>
                      <Typography variant="h5" fontWeight="700" align="center" gutterBottom>
                        Analyzing Your Skin
                      </Typography>
                      <CircularProgress size={60} thickness={4} color="primary" sx={{ my: 3 }} />
                      <Typography variant="body1" sx={{ mt: 2, mb: 1, textAlign: 'center', fontWeight: 500 }}>
                        Processing your image...
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', maxWidth: 500, mt: 1 }}>
                        Our AI is examining your skin for signs of various conditions, identifying problem areas, and generating personalized recommendations.
                      </Typography>
                    </Box>
                  </StyledPaper>
                ) : (
                  <>
                    <Camera onImageCapture={handleImageCapture} />
                    
                    {/* File upload option */}
                    <Box sx={{ 
                      width: '100%', 
                      display: 'flex', 
                      flexDirection: 'column', 
                      alignItems: 'center',
                      mt: 3
                    }}>
                      <Typography variant="body1" sx={{ fontWeight: 500, mb: 1 }}>
                        Or upload an existing photo
                      </Typography>
                      
                      <UploadButton
                        variant="outlined"
                        color="primary"
                        startIcon={<PhotoIcon />}
                        onClick={handleUploadClick}
                      >
                        Upload Photo
                      </UploadButton>
                      
                      {/* Hidden file input */}
                      <input
                        type="file"
                        ref={fileInputRef}
                        style={{ display: 'none' }}
                        accept="image/*"
                        onChange={handleFileUpload}
                      />
                    </Box>
                  </>
                )}
              </Box>
              
              {/* Loading overlay that will fade out when complete */}
              {showCameraLoading && (
                <Box 
                  sx={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    width: '100%',
                    height: '100%',
                    zIndex: 2,
                    display: 'flex',
                    justifyContent: 'center',
                    alignItems: 'center'
                  }}
                >
                  <CameraLoadingScreen onLoadingComplete={handleCameraLoadingComplete} />
                </Box>
              )}
            </Box>
            
            {(faceMeshError || error) && (
              <Alert 
                severity="error" 
                sx={{ 
                  mt: 2, 
                  borderRadius: 2,
                  boxShadow: '0 4px 12px rgba(211, 47, 47, 0.2)'
                }}
              >
                {faceMeshError || error}
              </Alert>
            )}
          </Box>
        );
      case 2:
        return (
          <ResultsContainer>
            <Stack spacing={3} width="100%" alignItems="center">
              {analysisResult && <AnalysisResults result={analysisResult} />}
                
              <Box 
                display="flex" 
                gap={{ xs: 2, sm: 3 }} 
                justifyContent="center" 
                mt={2}
                flexDirection={{ xs: 'column', sm: 'row' }}
                alignItems="center"
              >
                <ActionButton
                  startIcon={<ArrowBackIcon />}
                  onClick={handleRetake}
                  variant="outlined"
                  size="large"
                  sx={{ width: { xs: '100%', sm: 'auto' } }}
                >
                  Start Over
                </ActionButton>
                <ActionButton
                  variant="contained"
                  color="primary"
                  onClick={() => navigate('/')}
                  size="large"
                  sx={{ width: { xs: '100%', sm: 'auto' } }}
                >
                  Back to Home
                </ActionButton>
              </Box>
            </Stack>
          </ResultsContainer>
        );
      default:
        return null;
    }
  };

  return (
    <PageContainer>
      <Container maxWidth="lg">
        <Box textAlign="center" mb={1} maxWidth="800px" mx="auto">
          <HeaderTitle variant="h4">
            {id ? `Analysis #${id}` : 'Skin Analysis'}
          </HeaderTitle>
          <SubTitle variant="body1">
            {id ? 'View your detailed skin analysis results' : 'Let\'s analyze your skin and provide personalized recommendations'}
          </SubTitle>
        </Box>
        
        {!id && (
          <StepperContainer>
            <Stepper activeStep={activeStep} alternativeLabel sx={{ width: '100%' }}>
              {steps.map((step) => (
                <Step key={step.label}>
                  <StepLabel>{step.label}</StepLabel>
                </Step>
              ))}
            </Stepper>
          </StepperContainer>
        )}
        
        {/* Patient Information Display (for doctors) */}
        {isDoctor && selectedPatient && (
          <Box 
            sx={{ 
              mb: 2, 
              p: 2, 
              backgroundColor: 'background.paper', 
              borderRadius: 2, 
              border: 1, 
              borderColor: 'primary.main',
              boxShadow: 1
            }}
          >
            <Typography variant="subtitle2" color="primary" gutterBottom>
              Selected Patient
            </Typography>
            <Typography variant="h6" gutterBottom>
              {selectedPatient.full_name}
            </Typography>
            <Box display="flex" gap={2} flexWrap="wrap">
              {selectedPatient.age && (
                <Typography variant="body2" color="text.secondary">
                  Age: {selectedPatient.age}
                </Typography>
              )}
              {selectedPatient.gender && (
                <Typography variant="body2" color="text.secondary">
                  Gender: {selectedPatient.gender}
                </Typography>
              )}
              {selectedPatient.medical_record_number && (
                <Typography variant="body2" color="text.secondary">
                  MRN: {selectedPatient.medical_record_number}
                </Typography>
              )}
            </Box>
          </Box>
        )}

        <Box display="flex" justifyContent="center" width="100%">
          {renderStepContent()}
        </Box>
      </Container>

      {/* Patient components are now embedded inline in renderStepContent() */}
    </PageContainer>
  );
}; 