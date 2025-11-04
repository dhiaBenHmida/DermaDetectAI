import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Container,
  FormControl,
  FormLabel,
  RadioGroup,
  FormControlLabel,
  Radio,
  Checkbox,
  FormGroup,
  TextField,
  Paper,
  LinearProgress,
  Alert,
  Stepper,
  Step,
  StepLabel,
  styled,
  useTheme,
  Card,
  CardContent,
  Divider
} from '@mui/material';
import ArrowForwardIcon from '@mui/icons-material/ArrowForward';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import apiService from '../services/api';

// Types for static questions
interface StaticQuestion {
  question_id: string;
  question_text: string;
  options: string[];
  is_mandatory: boolean;
  allow_multiple_selection: boolean;
  allow_other_option: boolean;
  other_placeholder?: string;
  rationale: string;
}

interface StaticAnswer {
  question_id: string;
  answer: string[];
  other_text?: string;
}



interface PreAnalysisQuestionnaireProps {
  onComplete: (sessionId: string) => void;
  onError: (error: string) => void;
}

const StyledPaper = styled(Paper)(({ theme }) => ({
  backgroundColor: theme.palette.mode === 'dark' ? theme.palette.grey[800] : 'white',
  borderRadius: theme.shape.borderRadius * 2,
  overflow: 'hidden',
  boxShadow: '0 8px 32px rgba(0,0,0,0.12)',
  padding: theme.spacing(3),
  marginBottom: theme.spacing(2),
}));

const QuestionCard = styled(Card)(({ theme }) => ({
  marginBottom: theme.spacing(2),
  borderRadius: theme.shape.borderRadius * 2,
  boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
  transition: 'transform 0.2s ease, box-shadow 0.2s ease',
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 8px 32px rgba(0,0,0,0.12)',
  },
}));

const ActionButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.shape.borderRadius * 4,
  padding: theme.spacing(1.2, 4),
  fontWeight: 700,
  textTransform: 'none',
  boxShadow: '0 4px 10px rgba(0,0,0,0.15)',
  transition: 'transform 0.2s ease',
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 6px 12px rgba(0,0,0,0.2)',
  },
}));

const HeaderTitle = styled(Typography)(({ theme }) => ({
  fontWeight: 800,
  marginBottom: theme.spacing(1),
  background: `linear-gradient(90deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  WebkitBackgroundClip: 'text',
  WebkitTextFillColor: 'transparent',
  backgroundClip: 'text',
  textAlign: 'center',
}));

export const PreAnalysisQuestionnaire: React.FC<PreAnalysisQuestionnaireProps> = ({
  onComplete,
  onError
}) => {
  const theme = useTheme();
  const [questions, setQuestions] = useState<StaticQuestion[]>([]);
  const [answers, setAnswers] = useState<{ [key: string]: StaticAnswer }>({});
  const [otherTexts, setOtherTexts] = useState<{ [key: string]: string }>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentStep, setCurrentStep] = useState(0);
  
  // Pagination settings
  const QUESTIONS_PER_PAGE = 6;
  const [currentPage, setCurrentPage] = useState(0);
  
  // Calculate paginated questions
  const totalPages = Math.ceil(questions.length / QUESTIONS_PER_PAGE);
  const currentQuestions = questions.slice(
    currentPage * QUESTIONS_PER_PAGE,
    (currentPage + 1) * QUESTIONS_PER_PAGE
  );

  // Load static questions on component mount
  useEffect(() => {
    loadStaticQuestions();
  }, []);

  const loadStaticQuestions = async () => {
    try {
      setIsLoading(true);
      setError(null);
      
      const response = await fetch(`${apiService.getBaseUrl()}/api/pre-analysis/questions`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      if (data.success && data.questions) {
        setQuestions(data.questions);
        // Initialize answers object
        const initialAnswers: { [key: string]: StaticAnswer } = {};
        data.questions.forEach((q: StaticQuestion) => {
          initialAnswers[q.question_id] = {
            question_id: q.question_id,
            answer: [],
            other_text: undefined
          };
        });
        setAnswers(initialAnswers);
      } else {
        throw new Error(data.error || 'Failed to load questions');
      }
    } catch (err: any) {
      console.error('Error loading static questions:', err);
      setError(`Failed to load questions: ${err.message}`);
      onError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAnswerChange = (questionId: string, value: string, checked: boolean = true) => {
    setAnswers(prev => {
      const currentAnswer = prev[questionId];
      const question = questions.find(q => q.question_id === questionId);
      
      if (!question) return prev;

      let newAnswer: string[];
      
      if (question.allow_multiple_selection) {
        // Multiple selection - add/remove from array
        if (checked) {
          newAnswer = [...currentAnswer.answer, value];
        } else {
          newAnswer = currentAnswer.answer.filter(a => a !== value);
        }
      } else {
        // Single selection - replace array
        newAnswer = checked ? [value] : [];
      }

      return {
        ...prev,
        [questionId]: {
          ...currentAnswer,
          answer: newAnswer
        }
      };
    });
  };

  const handleOtherTextChange = (questionId: string, text: string) => {
    setOtherTexts(prev => ({
      ...prev,
      [questionId]: text
    }));
    
    setAnswers(prev => ({
      ...prev,
      [questionId]: {
        ...prev[questionId],
        other_text: text || undefined
      }
    }));
  };

  const validateAnswers = (): { isValid: boolean; missingQuestions: string[] } => {
    const missingQuestions: string[] = [];
    
    questions.forEach(question => {
      if (question.is_mandatory) {
        const answer = answers[question.question_id];
        if (!answer || answer.answer.length === 0) {
          missingQuestions.push(question.question_text);
        }
      }
    });

    return {
      isValid: missingQuestions.length === 0,
      missingQuestions
    };
  };

  const getCompletionProgress = (): number => {
    const totalQuestions = questions.length;
    const answeredQuestions = Object.values(answers).filter(answer => answer.answer.length > 0).length;
    return totalQuestions > 0 ? (answeredQuestions / totalQuestions) * 100 : 0;
  };

  const handleSubmit = async () => {
    const validation = validateAnswers();
    
    if (!validation.isValid) {
      setError(`Please answer all mandatory questions: ${validation.missingQuestions.join(', ')}`);
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);

      // Prepare answers for submission
      const answersArray = Object.values(answers).filter(answer => answer.answer.length > 0);
      const tempSessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      
      console.log('Submitting static answers to backend for session creation...');
      
      // Submit answers to backend to create pre-analysis session
      const response = await fetch(`${apiService.getBaseUrl()}/api/pre-analysis/submit-answers`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          answers: answersArray,
          session_id: tempSessionId,
          user_id: localStorage.getItem('user_id') || undefined
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      if (!data.success) {
        throw new Error(data.error || 'Failed to create session');
      }

      console.log('✅ PRE-ANALYSIS - Answers saved, session created:', data.session_id);
      
      // Store session data for analysis phase
      sessionStorage.setItem(`static_answers_${data.session_id}`, JSON.stringify({
        sessionId: data.session_id,
        answers: answersArray,
        timestamp: new Date().toISOString(),
        user_id: localStorage.getItem('user_id') || undefined
      }));
      
      onComplete(data.session_id);

    } catch (err: any) {
      console.error('Error submitting answers:', err);
      setError(`Failed to process answers: ${err.message}`);
      onError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderQuestion = (question: StaticQuestion) => {
    const currentAnswer = answers[question.question_id] || { answer: [], other_text: undefined };
    const otherText = otherTexts[question.question_id] || '';

    return (
      <QuestionCard key={question.question_id}>
        <CardContent>
          <FormControl component="fieldset" fullWidth>
            <FormLabel component="legend" sx={{ fontWeight: 600, mb: 2, color: theme.palette.text.primary }}>
              {question.question_text}
              {question.is_mandatory && <span style={{ color: theme.palette.error.main }}> *</span>}
            </FormLabel>
            
            <Typography variant="caption" color="text.secondary" sx={{ mb: 2, display: 'block' }}>
              {question.rationale}
            </Typography>

            {question.allow_multiple_selection ? (
              <FormGroup>
                {question.options.map((option) => (
                  <FormControlLabel
                    key={option}
                    control={
                      <Checkbox
                        checked={currentAnswer.answer.includes(option)}
                        onChange={(e) => handleAnswerChange(question.question_id, option, e.target.checked)}
                        color="primary"
                      />
                    }
                    label={option}
                  />
                ))}
              </FormGroup>
            ) : (
              <RadioGroup
                value={currentAnswer.answer[0] || ''}
                onChange={(e) => handleAnswerChange(question.question_id, e.target.value)}
              >
                {question.options.map((option) => (
                  <FormControlLabel
                    key={option}
                    value={option}
                    control={<Radio color="primary" />}
                    label={option}
                  />
                ))}
              </RadioGroup>
            )}

            {question.allow_other_option && (
              <TextField
                fullWidth
                size="small"
                placeholder={question.other_placeholder || "Please specify..."}
                value={otherText}
                onChange={(e) => handleOtherTextChange(question.question_id, e.target.value)}
                sx={{ mt: 2 }}
                variant="outlined"
              />
            )}
          </FormControl>
        </CardContent>
      </QuestionCard>
    );
  };

  if (isLoading) {
    return (
      <Container maxWidth="md">
        <StyledPaper>
          <Box display="flex" flexDirection="column" alignItems="center" py={4}>
            <Typography variant="h6" gutterBottom>
              Loading Questions...
            </Typography>
            <LinearProgress sx={{ width: '100%', mt: 2 }} />
          </Box>
        </StyledPaper>
      </Container>
    );
  }

  return (
    <Container maxWidth="md">
      <Box textAlign="center" mb={3}>
        <HeaderTitle variant="h4">
          Pre-Analysis Questions
        </HeaderTitle>
        <Typography variant="body1" color="text.secondary" sx={{ maxWidth: 600, mx: 'auto' }}>
          Please answer these questions to help us provide more accurate skin analysis. 
          Your answers will help us focus on the most likely conditions and provide safer treatment recommendations.
        </Typography>
      </Box>

      <StyledPaper>
        <Box mb={3}>
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
            <Typography variant="h6" color="primary">
              Progress
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {Math.round(getCompletionProgress())}% Complete
            </Typography>
          </Box>
          <LinearProgress 
            variant="determinate" 
            value={getCompletionProgress()} 
            sx={{ height: 8, borderRadius: 4 }}
          />
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}

        {/* Pagination Header */}
        {totalPages > 1 && (
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
            <Typography variant="body2" color="text.secondary">
              Page {currentPage + 1} of {totalPages} • Questions {currentPage * QUESTIONS_PER_PAGE + 1}-{Math.min((currentPage + 1) * QUESTIONS_PER_PAGE, questions.length)} of {questions.length}
            </Typography>
            <Box display="flex" gap={1}>
              <Button
                size="small"
                variant="outlined"
                disabled={currentPage === 0}
                onClick={() => setCurrentPage(prev => prev - 1)}
              >
                Previous
              </Button>
              <Button
                size="small"
                variant="outlined"
                disabled={currentPage === totalPages - 1}
                onClick={() => setCurrentPage(prev => prev + 1)}
              >
                Next
              </Button>
            </Box>
          </Box>
        )}

        <Box>
          {currentQuestions.map(renderQuestion)}
        </Box>

        {/* Pagination Footer */}
        {totalPages > 1 && (
          <Box display="flex" justifyContent="center" mt={2}>
            <Box display="flex" gap={1}>
              {Array.from({ length: totalPages }, (_, index) => (
                <Button
                  key={index}
                  size="small"
                  variant={currentPage === index ? "contained" : "outlined"}
                  onClick={() => setCurrentPage(index)}
                  sx={{ minWidth: 40 }}
                >
                  {index + 1}
                </Button>
              ))}
            </Box>
          </Box>
        )}

        <Divider sx={{ my: 3 }} />

        <Box display="flex" justifyContent="center">
          <ActionButton
            variant="contained"
            color="primary"
            size="large"
            endIcon={isSubmitting ? null : <ArrowForwardIcon />}
            onClick={handleSubmit}
            disabled={isSubmitting || getCompletionProgress() < 50} // Require at least 50% completion
            sx={{ minWidth: 200 }}
          >
            {isSubmitting ? 'Saving Answers...' : 'Continue to Photo Capture'}
          </ActionButton>
        </Box>

        <Typography variant="caption" color="text.secondary" align="center" display="block" mt={2}>
          Complete at least the mandatory questions (marked with *) to proceed
        </Typography>
      </StyledPaper>
    </Container>
  );
};
