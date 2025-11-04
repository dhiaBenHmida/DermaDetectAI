import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  CardHeader,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Chip,
  Divider,
  Alert,
  CircularProgress,
  Badge,
  Paper,
  Grid,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,


  useTheme
} from '@mui/material';
// Custom Timeline components using MUI core
import {
  ExpandMore as ExpandMoreIcon,
  QuestionAnswer as QuestionAnswerIcon,
  PhotoCamera as PhotoCameraIcon,
  Psychology as PsychologyIcon,
  LocalHospital as LocalHospitalIcon,
  Schedule as ScheduleIcon,
  CheckCircle as CheckCircleIcon,
  Info as InfoIcon,
  Close as CloseIcon,

  Assignment as AssignmentIcon
} from '@mui/icons-material';
import apiService from '../services/api';

// Types for session history data
interface StaticAnswer {
  question_id: string;
  answer?: string[];
  other_text?: string;
}

interface AIQuestion {
  question_text: string;
  answer: string;
  rationale?: string;
}

interface TimelineStep {
  step: number;
  stage: string;
  timestamp: string;
  duration_seconds?: number | null;
  notes?: string;
  image_quality?: string;
  face_detected?: boolean;
}

interface SessionTimeline {
  steps: TimelineStep[];
}

interface StaticQuestionsData {
  answers: StaticAnswer[];
  completion_time_seconds?: number | null;
  completion_rate: number;
  total_questions: number;
}

interface AIQuestionsData {
  batches: AIQuestion[][];
}

interface SessionHistory {
  id: number;
  session_id: string;
  analysis_id: number;
  static_questions_answers: StaticQuestionsData;
  ai_questions_answers: AIQuestionsData | null;
  session_timeline: SessionTimeline;
  total_questions_asked: number;
  session_duration_seconds: number;
  completion_status: string;
  started_at: string;
  completed_at?: string;
  created_by_doctor_id?: number;
  last_accessed_by?: number;
  access_count: number;
  analysis_info?: {
    id: number;
    created_at: string;
    summary: string;
    face_detected: boolean;
    patient_id?: number;
  };
}

interface SessionHistoryViewerProps {
  analysisId: number;
  onClose?: () => void;
  isDialog?: boolean;
}

const SessionHistoryViewer: React.FC<SessionHistoryViewerProps> = ({ 
  analysisId, 
  onClose, 
  isDialog = false 
}) => {
  const theme = useTheme();
  const [sessionHistory, setSessionHistory] = useState<SessionHistory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedPanel, setExpandedPanel] = useState<string | false>('timeline');

  const loadSessionHistory = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiService.getAnalysisSessionHistory(analysisId);
      
      if (response.success && response.data) {
        setSessionHistory(response.data);
      } else {
        setError(response.error || 'No session history found');
      }
    } catch (err: any) {
      console.error('Error loading session history:', err);
      setError('Failed to load session history');
    } finally {
      setLoading(false);
    }
  }, [analysisId]);

  useEffect(() => {
    loadSessionHistory();
  }, [loadSessionHistory]);

  const handleAccordionChange = (panel: string) => (
    event: React.SyntheticEvent, 
    isExpanded: boolean
  ) => {
    setExpandedPanel(isExpanded ? panel : false);
  };

  const formatDuration = (seconds: number): string => {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}m ${remainingSeconds}s`;
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleString();
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'in_progress': return 'warning';
      case 'abandoned': return 'error';
      default: return 'default';
    }
  };

  const getTimelineIcon = (stage: string) => {
    if (stage.includes('static_questions')) return <QuestionAnswerIcon />;
    if (stage.includes('image_capture')) return <PhotoCameraIcon />;
    if (stage.includes('ai_questions')) return <PsychologyIcon />;
    if (stage.includes('final_diagnosis')) return <LocalHospitalIcon />;
    return <InfoIcon />;
  };

  const renderContent = () => {
    if (loading) {
      return (
        <Box display="flex" justifyContent="center" alignItems="center" minHeight="200px">
          <CircularProgress />
          <Typography variant="body2" sx={{ ml: 2 }}>
            Loading session history...
          </Typography>
        </Box>
      );
    }

    if (error) {
      return (
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography variant="h6">No Session History Available</Typography>
          <Typography variant="body2">
            {error === 'No session history found for this analysis' 
              ? 'This analysis was performed before session tracking was implemented.'
              : error}
          </Typography>
        </Alert>
      );
    }

    if (!sessionHistory) {
      return (
        <Alert severity="info">
          <Typography>No session data available for this analysis.</Typography>
        </Alert>
      );
    }

    return (
      <Box>
        {/* Session Overview */}
        <Card sx={{ mb: 3 }}>
          <CardHeader
            title={
              <Box display="flex" alignItems="center" gap={2}>
                <AssignmentIcon color="primary" />
                <Typography variant="h6">Session Overview</Typography>
                <Chip 
                  label={sessionHistory.completion_status} 
                  color={getStatusColor(sessionHistory.completion_status) as any}
                  size="small"
                />
              </Box>
            }
          />
          <CardContent>
            <Grid container spacing={2}>
              <Grid item xs={12} sm={6} md={3}>
                <Typography variant="body2" color="text.secondary">Session ID</Typography>
                <Typography variant="body1" fontFamily="monospace" fontSize="0.875rem">
                  {sessionHistory.session_id}
                </Typography>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Typography variant="body2" color="text.secondary">Total Questions</Typography>
                <Typography variant="h6">{sessionHistory.total_questions_asked}</Typography>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Typography variant="body2" color="text.secondary">Duration</Typography>
                <Typography variant="h6">
                  {sessionHistory.session_duration_seconds 
                    ? formatDuration(sessionHistory.session_duration_seconds)
                    : 'N/A'}
                </Typography>
              </Grid>
              <Grid item xs={12} sm={6} md={3}>
                <Typography variant="body2" color="text.secondary">Started</Typography>
                <Typography variant="body1">{formatDate(sessionHistory.started_at)}</Typography>
              </Grid>
            </Grid>
          </CardContent>
        </Card>

        {/* Session Timeline */}
        <Accordion 
          expanded={expandedPanel === 'timeline'} 
          onChange={handleAccordionChange('timeline')}
          sx={{ mb: 2 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Box display="flex" alignItems="center" gap={2}>
              <ScheduleIcon color="primary" />
              <Typography variant="h6">Session Timeline</Typography>
              <Badge badgeContent={sessionHistory.session_timeline?.steps?.length || 0} color="primary">
                <Box />
              </Badge>
            </Box>
          </AccordionSummary>
          <AccordionDetails>
            <Box sx={{ pl: 2 }}>
              {sessionHistory.session_timeline?.steps?.map((event: TimelineStep, index: number) => (
                <Box key={index} sx={{ display: 'flex', mb: 2 }}>
                  {/* Timeline Icon */}
                  <Box sx={{ mr: 2, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                    <Box 
                      sx={{ 
                        width: 40, 
                        height: 40, 
                        borderRadius: '50%', 
                        backgroundColor: theme.palette.primary.main,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: 'white'
                      }}
                    >
                      {getTimelineIcon(event.stage)}
                    </Box>
                    {index < (sessionHistory.session_timeline?.steps?.length || 0) - 1 && (
                      <Box 
                        sx={{ 
                          width: 2, 
                          height: 40, 
                          backgroundColor: theme.palette.divider,
                          mt: 1
                        }}
                      />
                    )}
                  </Box>
                  
                  {/* Timeline Content */}
                  <Box sx={{ flex: 1 }}>
                    <Paper elevation={1} sx={{ p: 2 }}>
                      <Typography variant="subtitle2" sx={{ fontWeight: 'bold' }}>
                        {event.stage.replace(/_/g, ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                      </Typography>
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                        {formatDate(event.timestamp)}
                      </Typography>
                      <Typography variant="body2">
                        {event.notes || `${event.stage.replace(/_/g, ' ')} completed`}
                      </Typography>
                    </Paper>
                  </Box>
                </Box>
              ))}
            </Box>
          </AccordionDetails>
        </Accordion>

        {/* Static Questions */}
        <Accordion 
          expanded={expandedPanel === 'static'} 
          onChange={handleAccordionChange('static')}
          sx={{ mb: 2 }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />}>
            <Box display="flex" alignItems="center" gap={2}>
              <QuestionAnswerIcon color="primary" />
              <Typography variant="h6">Pre-Analysis Questions</Typography>
              <Badge badgeContent={sessionHistory.static_questions_answers?.answers?.length || 0} color="primary">
                <Box />
              </Badge>
            </Box>
          </AccordionSummary>
          <AccordionDetails>
            <List>
              {sessionHistory.static_questions_answers?.answers?.map((qa, index) => (
                <React.Fragment key={index}>
                  <ListItem alignItems="flex-start">
                    <ListItemIcon>
                      <CheckCircleIcon color="success" />
                    </ListItemIcon>
                    <ListItemText
                      primary={
                        <Typography variant="subtitle2" sx={{ fontWeight: 'bold' }}>
                          {qa.question_id.replace(/_/g, ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                        </Typography>
                      }
                      secondary={
                        <Box sx={{ mt: 1 }}>
                          {qa.answer?.map((ans, ansIndex) => (
                            <Chip 
                              key={ansIndex}
                              label={ans} 
                              size="small" 
                              sx={{ mr: 1, mb: 0.5 }}
                              color="primary"
                              variant="outlined"
                            />
                          ))}
                          {qa.other_text && (
                            <Typography variant="body2" sx={{ mt: 1, fontStyle: 'italic' }}>
                              Additional: {qa.other_text}
                            </Typography>
                          )}
                        </Box>
                      }
                    />
                  </ListItem>
                  {index < (sessionHistory.static_questions_answers?.answers?.length || 0) - 1 && <Divider />}
                </React.Fragment>
              ))}
            </List>
          </AccordionDetails>
        </Accordion>

        {/* AI Questions */}
        {sessionHistory.ai_questions_answers && sessionHistory.ai_questions_answers?.batches?.length > 0 && (
          <Accordion 
            expanded={expandedPanel === 'ai'} 
            onChange={handleAccordionChange('ai')}
            sx={{ mb: 2 }}
          >
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Box display="flex" alignItems="center" gap={2}>
                <PsychologyIcon color="primary" />
                <Typography variant="h6">AI-Generated Questions</Typography>
                <Badge 
                  badgeContent={sessionHistory.ai_questions_answers?.batches?.reduce(
                    (total, batch) => total + batch.length, 0
                  ) || 0} 
                  color="primary"
                >
                  <Box />
                </Badge>
              </Box>
            </AccordionSummary>
            <AccordionDetails>
              {sessionHistory.ai_questions_answers?.batches?.map((batch, batchIndex) => (
                <Box key={batchIndex} sx={{ mb: 3 }}>
                  <Typography variant="subtitle1" sx={{ fontWeight: 'bold', mb: 2 }}>
                    Question Batch {batchIndex + 1}
                  </Typography>
                  <List>
                    {batch.map((qa, index) => (
                      <React.Fragment key={index}>
                        <ListItem alignItems="flex-start">
                          <ListItemIcon>
                            <PsychologyIcon color="secondary" />
                          </ListItemIcon>
                          <ListItemText
                            primary={
                              <Typography variant="body1" sx={{ fontWeight: 'bold' }}>
                                {qa.question_text}
                              </Typography>
                            }
                            secondary={
                              <Box sx={{ mt: 1 }}>
                                <Chip 
                                  label={qa.answer} 
                                  color="secondary"
                                  variant="outlined"
                                  sx={{ mb: 1 }}
                                />
                                {qa.rationale && (
                                  <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                                    <strong>Rationale:</strong> {qa.rationale}
                                  </Typography>
                                )}
                              </Box>
                            }
                          />
                        </ListItem>
                        {index < batch.length - 1 && <Divider />}
                      </React.Fragment>
                    ))}
                  </List>
                </Box>
              ))}
            </AccordionDetails>
          </Accordion>
        )}
      </Box>
    );
  };

  if (isDialog) {
    return (
      <Dialog 
        open={true} 
        onClose={onClose} 
        maxWidth="lg" 
        fullWidth
        sx={{ '& .MuiDialog-paper': { height: '90vh' } }}
      >
        <DialogTitle>
          <Box display="flex" alignItems="center" justifyContent="space-between">
            <Typography variant="h6">
              Session History - Analysis #{analysisId}
            </Typography>
            <IconButton onClick={onClose}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent dividers>
          {renderContent()}
        </DialogContent>
        <DialogActions>
          <Button onClick={onClose}>Close</Button>
        </DialogActions>
      </Dialog>
    );
  }

  return (
    <Box sx={{ p: 2 }}>
      <Typography variant="h5" gutterBottom>
        Session History - Analysis #{analysisId}
      </Typography>
      {renderContent()}
    </Box>
  );
};

export default SessionHistoryViewer;
