import React, { useState, useEffect, useCallback } from 'react';
import {
  Container,
  Typography,
  Box,
  Paper,
  Grid,
  Card,
  CardContent,
  CardMedia,
  Button,
  TextField,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert,
  CircularProgress,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Tooltip,
  Avatar,
  Divider,
  Stack,
  Badge,
  ToggleButton,
  ToggleButtonGroup,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Fab,
  Snackbar,
  CardActions,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  InputAdornment
} from '@mui/material';
import {
  LocalHospital as LocalHospitalIcon,
  CheckCircle as CheckCircleIcon,
  Cancel as CancelIcon,
  Warning as WarningIcon,
  Schedule as ScheduleIcon,
  Visibility as VisibilityIcon,
  Comment as CommentIcon,
  Flag as FlagIcon,
  PriorityHigh as PriorityIcon,
  Person as PersonIcon,
  Image as ImageIcon,
  Settings as SettingsIcon,
  VpnKey as VpnKeyIcon,
  Refresh as RefreshIcon,
  ExpandMore as ExpandMoreIcon,
  Speed as SpeedIcon,
  Save as SaveIcon,
  Close as CloseIcon,
  History as HistoryIcon,
  Timeline as TimelineIcon,
  People as PeopleIcon,
  Search as SearchIcon,
  PersonAdd as PersonAddIcon,
  Phone as PhoneIcon,
  Email as EmailIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import apiService, { PatientSummary, PatientDetails } from '../services/api';
import SessionHistoryViewer from '../components/SessionHistoryViewer';

interface QuickReviewItem {
  id: number;
  created_at: string;
  patient_id: number;
  patient_email: string;
  face_detected: boolean;
  num_conditions: number;
  summary: string;
  has_image: boolean;
  priority_level: string;
  is_reviewed: boolean;
  verification_status: string;
  follow_up_required: boolean;
  review_count: number; // Added review count
}

interface FullAnalysisData {
  id: number;
  created_at: string;
  patient: {
    id: number;
    email: string;
    name: string;
  };
  summary: string;
  conditions: any[];
  original_image: string;
  doctor_review: {
    id: number;
    doctor_id: number;
    doctor_name: string;
    reviewed_at: string;
    comment: string;
    tags: string[];
    verification_status: string;
    priority_level: string;
    follow_up_required: boolean;
    follow_up_notes: string;
  } | null;
  doctor_reviews: {
    id: number;
    doctor_id: number;
    doctor_name: string;
    reviewed_at: string;
    comment: string;
    tags: string[];
    verification_status: string;
    priority_level: string;
    follow_up_required: boolean;
    follow_up_notes: string;
  }[];
  review_count: number;
  medgemma_diagnosis: any;
  medgemma_treatment: any;
  face_detected: boolean;
  skin_type: string;
  skin_tone: string;
}

const DoctorDashboard: React.FC = () => {
  const navigate = useNavigate();
  
  // State management
  const [reviewQueue, setReviewQueue] = useState<QuickReviewItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [currentUser, setCurrentUser] = useState<any>(null);
  
  // Filter states
  const [viewMode, setViewMode] = useState<'unreviewed' | 'all' | 'priority'>('unreviewed');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  
  // Pagination states
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(30);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [hasNext, setHasNext] = useState(false);
  const [hasPrev, setHasPrev] = useState(false);
  
  // Review states
  const [selectedAnalysis, setSelectedAnalysis] = useState<FullAnalysisData | null>(null);
  const [reviewDialog, setReviewDialog] = useState(false);
  const [reviewComments, setReviewComments] = useState('');
  const [reviewTags, setReviewTags] = useState<string[]>([]);
  const [verificationStatus, setVerificationStatus] = useState<string>('');
  const [priorityLevel, setPriorityLevel] = useState<string>('normal');
  const [followUpRequired, setFollowUpRequired] = useState(false);
  const [followUpNotes, setFollowUpNotes] = useState('');
  
  // Password change states
  const [passwordDialog, setPasswordDialog] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [updatingPassword, setUpdatingPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Review history states
  const [reviewHistoryDialog, setReviewHistoryDialog] = useState(false);
  const [, setSessionHistoryDialog] = useState(false);
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<number | null>(null);

  // Tab management
  const [activeTab, setActiveTab] = useState(0); // 0 = Case Review, 1 = Patients

  // Patient management states
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [patientsLoading, setPatientsLoading] = useState(false);
  const [patientsError, setPatientsError] = useState<string | null>(null);
  const [patientSearchTerm, setPatientSearchTerm] = useState('');
  const [patientsPage, setPatientsPage] = useState(1);
  const [patientsPerPage, setPatientsPerPage] = useState(10);
  const [totalPatients, setTotalPatients] = useState(0);
  const [selectedPatient, setSelectedPatient] = useState<PatientDetails | null>(null);
  const [patientDetailsDialog, setPatientDetailsDialog] = useState(false);
  const [patientAnalysisHistory, setPatientAnalysisHistory] = useState<QuickReviewItem[]>([]);
  const [analysisHistoryDialog, setAnalysisHistoryDialog] = useState(false);
  const [loadingAnalysisHistory, setLoadingAnalysisHistory] = useState(false);

  // Stats
  const [stats, setStats] = useState({
    total: 0,
    unreviewed: 0,
    urgent: 0,
    needsFollowup: 0
  });

  // Available tags for quick selection
  const availableTags = [
    'Accurate Diagnosis',
    'Needs Follow-up',
    'Incorrect Analysis',
    'Good Image Quality',
    'Poor Image Quality',
    'Urgent Case',
    'Routine Case',
    'Educational Case',
    'Complex Case',
    'Clear Diagnosis'
  ];

  // Check authentication
  useEffect(() => {
    if (!apiService.isDoctor() && !apiService.isAdmin()) {
      navigate('/login');
      return;
    }
    
    apiService.getCurrentUser().then(response => {
      if (response.success) {
        setCurrentUser(response.data);
      }
    });
    
    loadReviewQueue();
  }, [navigate, viewMode, priorityFilter, currentPage, itemsPerPage]);

  const loadReviewQueue = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const params = {
        page: currentPage,
        per_page: itemsPerPage,
        unreviewed_only: viewMode === 'unreviewed',
        priority_filter: priorityFilter === 'all' ? undefined : priorityFilter
      };
      
      const response = await apiService.getQuickReviewQueue(params);
      
      if (response.success && response.data) {
        setReviewQueue(response.data.queue || []);
        
        // Update pagination info
        setTotalPages(response.data.total_pages || 1);
        setTotalCount(response.data.total_count || 0);
        setHasNext(response.data.has_next || false);
        setHasPrev(response.data.has_prev || false);
        
        // Calculate stats from current page
        const queue = response.data.queue || [];
        setStats({
          total: response.data.total_count || 0, // Use total count from server
          unreviewed: queue.filter((item: QuickReviewItem) => !item.is_reviewed).length,
          urgent: queue.filter((item: QuickReviewItem) => item.priority_level === 'urgent').length,
          needsFollowup: queue.filter((item: QuickReviewItem) => item.follow_up_required).length
        });
      } else {
        setError(response.error || 'Failed to load review queue');
      }
    } catch (err) {
      setError('Error loading review queue');
      console.error('Error:', err);
    } finally {
      setLoading(false);
    }
  }, [viewMode, priorityFilter, currentPage, itemsPerPage]);

  // Pagination handlers
  const handlePageChange = (newPage: number) => {
    setCurrentPage(newPage);
  };

  const handleItemsPerPageChange = (newPerPage: number) => {
    setItemsPerPage(newPerPage);
    setCurrentPage(1); // Reset to first page when changing items per page
  };

  const handleFilterChange = (newViewMode: typeof viewMode, newPriorityFilter: string) => {
    setViewMode(newViewMode);
    setPriorityFilter(newPriorityFilter);
    setCurrentPage(1); // Reset to first page when changing filters
  };

  const handleQuickReview = async (analysisId: number) => {
    try {
      setLoading(true);
      const response = await apiService.getFullAnalysisDetails(analysisId);
      
      if (response.success && response.data) {
        setSelectedAnalysis(response.data);
        
        // Pre-populate form with existing review data
        const review = response.data.doctor_review;
        if (review) {
          setReviewComments(review.comment || '');
          setReviewTags(review.tags || []);
          setVerificationStatus(review.verification_status || '');
          setPriorityLevel(review.priority_level || 'normal');
          setFollowUpRequired(review.follow_up_required || false);
          setFollowUpNotes(review.follow_up_notes || '');
        } else {
          // Reset form for new review
          setReviewComments('');
          setReviewTags([]);
          setVerificationStatus('');
          setPriorityLevel('normal');
          setFollowUpRequired(false);
          setFollowUpNotes('');
        }
        
        setReviewDialog(true);
      } else {
        setError(response.error || 'Failed to load analysis details');
      }
    } catch (err) {
      setError('Error loading analysis details');
      console.error('Error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!selectedAnalysis) return;
    
    try {
      setSubmitting(true);
      
      const reviewData = {
        comment: reviewComments,
        tags: reviewTags,
        verification_status: verificationStatus as 'correct' | 'incorrect' | 'needs_review' | 'followup_required',
        priority_level: priorityLevel as 'low' | 'normal' | 'high' | 'urgent',
        follow_up_required: followUpRequired,
        follow_up_notes: followUpNotes
      };
      
      let response;
      const existingReview = selectedAnalysis.doctor_review;
      
      if (existingReview && existingReview.id) {
        // Update existing review
        response = await apiService.updateDoctorReview(selectedAnalysis.id, existingReview.id, reviewData);
      } else {
        // Create new review
        response = await apiService.addDoctorReview(selectedAnalysis.id, reviewData);
      }
      
      if (response.success) {
        setSuccess(existingReview ? 'Review updated successfully' : 'Review submitted successfully');
        setReviewDialog(false);
        loadReviewQueue(); // Refresh the queue
      } else {
        setError(response.error || 'Failed to submit review');
      }
    } catch (err) {
      setError('Error submitting review');
      console.error('Error:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleTagToggle = (tag: string) => {
    setReviewTags(prev => 
      prev.includes(tag) 
        ? prev.filter(t => t !== tag)
        : [...prev, tag]
    );
  };

  const handlePasswordChange = async () => {
    if (!currentPassword || !newPassword || !confirmPassword) {
      setError('Please fill in all password fields');
      return;
    }
    
    if (newPassword !== confirmPassword) {
      setError('New passwords do not match');
      return;
    }
    
    if (newPassword.length < 8) {
      setError('New password must be at least 8 characters long');
      return;
    }
    
    try {
      setUpdatingPassword(true);
      setError(null);
      
      const response = await apiService.changeDoctorOwnPassword(currentPassword, newPassword);
      
      if (response.success) {
        setPasswordDialog(false);
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
        setSuccess('Password updated successfully');
      } else {
        setError(response.error || 'Failed to update password');
      }
    } catch (err) {
      setError('An error occurred while updating password');
      console.error('Error updating password:', err);
    } finally {
      setUpdatingPassword(false);
    }
  };

  const resetPasswordForm = () => {
    setCurrentPassword('');
    setNewPassword('');
    setConfirmPassword('');
    setError(null);
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'urgent': return '#f44336';
      case 'high': return '#ff9800';
      case 'normal': return '#4caf50';
      case 'low': return '#9e9e9e';
      default: return '#4caf50';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'correct': return <CheckCircleIcon color="success" />;
      case 'incorrect': return <CancelIcon color="error" />;
      case 'needs_review': return <WarningIcon color="warning" />;
      case 'followup_required': return <ScheduleIcon color="info" />;
      default: return <WarningIcon color="disabled" />;
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  // Load patients
  const loadPatients = useCallback(async () => {
    try {
      setPatientsLoading(true);
      setPatientsError(null);
      
      const response = await apiService.getDoctorPatients(patientsPage, patientsPerPage, patientSearchTerm);
      
      setPatients(response.patients || []);
      setTotalPatients(response.total_count || 0);
    } catch (error) {
      console.error('Error loading patients:', error);
      setPatientsError('Failed to load patients');
    } finally {
      setPatientsLoading(false);
    }
  }, [patientsPage, patientsPerPage, patientSearchTerm]);

  // Load patient details
  const loadPatientDetails = async (patientId: number) => {
    try {
      const response = await apiService.getPatientDetails(patientId);
      setSelectedPatient(response);
      setPatientDetailsDialog(true);
    } catch (error) {
      console.error('Error loading patient details:', error);
      setPatientsError('Failed to load patient details');
    }
  };

  // Load patient analysis history
  const loadPatientAnalysisHistory = async (patientId: number) => {
    try {
      setLoadingAnalysisHistory(true);
      // Using the existing API that can filter by patient
      const params = {
        view_mode: 'all',
        priority_filter: 'all',
        page: 1,
        per_page: 100,
        patient_id: patientId
      };
      
      const response = await apiService.getQuickReviewQueue(params);
      if (response.success) {
        setPatientAnalysisHistory(response.data.analyses || []);
        setAnalysisHistoryDialog(true);
      } else {
        setPatientsError('Failed to load patient analysis history');
      }
    } catch (error) {
      console.error('Error loading patient analysis history:', error);
      setPatientsError('Failed to load patient analysis history');
    } finally {
      setLoadingAnalysisHistory(false);
    }
  };

  // Load patients when patient tab is active
  useEffect(() => {
    if (activeTab === 1) {
      loadPatients();
    }
  }, [activeTab, loadPatients]);

  return (
    <Container maxWidth="xl" sx={{ mt: 2, mb: 4 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Box>
          <Typography variant="h4" component="h1" fontWeight="bold" color="primary">
            <SpeedIcon sx={{ mr: 2, verticalAlign: 'middle' }} />
            Fast Review Dashboard
          </Typography>
          <Typography variant="subtitle1" color="text.secondary">
            {currentUser ? `Dr. ${currentUser.first_name} ${currentUser.last_name}` : 'Quick Case Review'}
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Button
            variant="outlined"
            startIcon={<SettingsIcon />}
            onClick={() => {
              resetPasswordForm();
              setPasswordDialog(true);
            }}
          >
            Settings
          </Button>
        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={loadReviewQueue}
          disabled={loading}
        >
          Refresh
        </Button>
        </Box>
      </Box>

      {/* Navigation Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs 
          value={activeTab} 
          onChange={(event, newValue) => setActiveTab(newValue)}
          aria-label="dashboard tabs"
        >
          <Tab 
            icon={<SpeedIcon />} 
            label="Case Review" 
            id="tab-0"
            aria-controls="tabpanel-0"
          />
          <Tab 
            icon={<PeopleIcon />} 
            label="Patients" 
            id="tab-1"
            aria-controls="tabpanel-1"
          />
        </Tabs>
      </Box>

      {/* Alerts */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Case Review Tab Content */}
      {activeTab === 0 && (
        <>
          {/* Stats Bar */}
          <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={3}>
          <Card>
            <CardContent sx={{ py: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Avatar sx={{ bgcolor: 'primary.main', mr: 2 }}>
                  <LocalHospitalIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {stats.total}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Total Cases
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Card>
            <CardContent sx={{ py: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Badge badgeContent={stats.unreviewed} color="warning">
                  <Avatar sx={{ bgcolor: 'warning.main', mr: 2 }}>
                    <WarningIcon />
                  </Avatar>
                </Badge>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {stats.unreviewed}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Unreviewed
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Card>
            <CardContent sx={{ py: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Avatar sx={{ bgcolor: 'error.main', mr: 2 }}>
                  <PriorityIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {stats.urgent}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Urgent
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Card>
            <CardContent sx={{ py: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Avatar sx={{ bgcolor: 'info.main', mr: 2 }}>
                  <ScheduleIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {stats.needsFollowup}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Follow-up
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Controls */}
      <Paper sx={{ p: 2, mb: 3 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={6}>
            <ToggleButtonGroup
              value={viewMode}
              exclusive
              onChange={(_, newMode) => newMode && handleFilterChange(newMode, priorityFilter)}
              size="small"
            >
              <ToggleButton value="unreviewed">
                <Badge badgeContent={stats.unreviewed} color="warning">
                  Unreviewed Only
                </Badge>
              </ToggleButton>
              <ToggleButton value="all">All Cases</ToggleButton>
              <ToggleButton value="priority">Priority Cases</ToggleButton>
            </ToggleButtonGroup>
          </Grid>
          <Grid item xs={12} md={3}>
            <FormControl fullWidth size="small">
              <InputLabel>Priority Filter</InputLabel>
              <Select
                value={priorityFilter}
                label="Priority Filter"
                onChange={(e) => handleFilterChange(viewMode, e.target.value)}
              >
                <MenuItem value="all">All Priorities</MenuItem>
                <MenuItem value="urgent">Urgent</MenuItem>
                <MenuItem value="high">High</MenuItem>
                <MenuItem value="normal">Normal</MenuItem>
                <MenuItem value="low">Low</MenuItem>
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} md={3}>
            <FormControl fullWidth size="small">
              <InputLabel>Cases per page</InputLabel>
              <Select
                value={itemsPerPage}
                label="Cases per page"
                onChange={(e) => handleItemsPerPageChange(Number(e.target.value))}
              >
                <MenuItem value={10}>10 per page</MenuItem>
                <MenuItem value={20}>20 per page</MenuItem>
                <MenuItem value={30}>30 per page</MenuItem>
                <MenuItem value={50}>50 per page</MenuItem>
                <MenuItem value={100}>100 per page</MenuItem>
              </Select>
            </FormControl>
          </Grid>
        </Grid>
      </Paper>

      {/* Pagination Controls */}
      {totalCount > 0 && (
        <Paper sx={{ p: 2, mb: 3 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="body2" color="text.secondary">
              Showing {((currentPage - 1) * itemsPerPage) + 1} to {Math.min(currentPage * itemsPerPage, totalCount)} of {totalCount} cases
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              <Button
                size="small"
                onClick={() => handlePageChange(currentPage - 1)}
                disabled={!hasPrev}
                variant="outlined"
              >
                Previous
              </Button>
              <Typography variant="body2" sx={{ mx: 2 }}>
                Page {currentPage} of {totalPages}
              </Typography>
              <Button
                size="small"
                onClick={() => handlePageChange(currentPage + 1)}
                disabled={!hasNext}
                variant="outlined"
              >
                Next
              </Button>
            </Box>
          </Box>
        </Paper>
      )}

      {/* Review Queue */}
      {loading && (
        <Box display="flex" justifyContent="center" py={4}>
          <CircularProgress />
        </Box>
      )}

      {!loading && reviewQueue.length === 0 && (
        <Paper sx={{ p: 4, textAlign: 'center' }}>
          <Typography variant="h6" color="text.secondary">
            No cases to review
          </Typography>
          <Typography variant="body2" color="text.secondary">
            All caught up! Great work, Doctor.
          </Typography>
        </Paper>
      )}

      {!loading && reviewQueue.length > 0 && (
        <Grid container spacing={2}>
          {reviewQueue.map((item) => (
            <Grid item xs={12} md={6} lg={4} key={item.id}>
              <Card 
                sx={{ 
                  height: '100%',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  cursor: 'pointer',
                  transition: 'all 0.3s ease-in-out',
                  border: item.priority_level === 'urgent' ? '2px solid #f44336' : '1px solid rgba(0, 0, 0, 0.12)',
                  boxShadow: item.priority_level === 'urgent' ? '0 4px 12px rgba(244, 67, 54, 0.3)' : '0 2px 10px rgba(0, 0, 0, 0.05)',
                  '&:hover': {
                    boxShadow: item.priority_level === 'urgent' ? '0 6px 16px rgba(244, 67, 54, 0.4)' : '0 4px 15px rgba(0, 0, 0, 0.1)',
                    transform: 'translateY(-3px)',
                  }
                }}
                onClick={() => handleQuickReview(item.id)} // Make the whole card clickable
              >
                <CardContent sx={{ flexGrow: 1 }}>
                  {/* Header */}
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                    <Typography variant="h6" fontWeight="bold">
                      Case #{item.id}
                    </Typography>
                    <Chip
                      size="small"
                      label={item.priority_level.toUpperCase()}
                      sx={{ 
                        bgcolor: getPriorityColor(item.priority_level),
                        color: 'white',
                        fontWeight: 'bold'
                      }}
                    />
                  </Box>

                  {/* Patient Info */}
                  <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                    <PersonIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    <Typography variant="body2" color="text.secondary">
                      {item.patient_email}
                    </Typography>
                  </Box>

                  {/* Case Info */}
                  <Box sx={{ display: 'flex', gap: 1, mb: 2, flexWrap: 'wrap' }}>
                    <Chip
                      size="small"
                      icon={item.face_detected ? <CheckCircleIcon /> : <CancelIcon />}
                      label={item.face_detected ? 'Face Detected' : 'No Face'}
                      color={item.face_detected ? 'success' : 'error'}
                    />
                    {item.num_conditions > 0 && (
                      <Chip
                        size="small"
                        label={`${item.num_conditions} Condition${item.num_conditions > 1 ? 's' : ''}`}
                        color="warning"
                      />
                    )}
                    <Box sx={{ display: 'flex', alignItems: 'center', ml: 1 }}>
                      <CommentIcon fontSize="small" sx={{ mr: 0.5, color: 'text.secondary' }} />
                      <Typography variant="body2" color="text.secondary">
                        {item.review_count} Reviews
                      </Typography>
                    </Box>
                    {item.has_image && (
                      <Chip
                        size="small"
                        icon={<ImageIcon />}
                        label="Image"
                        color="info"
                      />
                    )}
                  </Box>

                  {/* Summary */}
                  <Typography variant="body2" sx={{ mb: 2, minHeight: 40 }}>
                    {item.summary}
                  </Typography>

                  {/* Status */}
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      {getStatusIcon(item.verification_status)}
                      <Typography variant="caption" sx={{ ml: 1 }}>
                        {item.is_reviewed ? 'Reviewed' : 'Pending Review'}
                      </Typography>
                    </Box>
                    <Typography variant="caption" color="text.secondary">
                      {formatDate(item.created_at)}
                    </Typography>
                  </Box>
                </CardContent>
                <CardActions sx={{ p: 2, pt: 0, display: 'flex', justifyContent: 'space-between' }}>
                  <Button
                    variant="outlined"
                    size="small"
                    startIcon={<VisibilityIcon />}
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/analysis/${item.id}`);
                    }}
                  >
                    View Full Analysis
                  </Button>
                  <Button
                    variant="contained"
                    size="small"
                    color="primary"
                    startIcon={<VisibilityIcon />}
                    onClick={(e) => {
                      e.stopPropagation();
                      handleQuickReview(item.id);
                    }}
                  >
                    Quick Review
                  </Button>
                </CardActions>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      {/* Review Dialog */}
      <Dialog 
        open={reviewDialog} 
        onClose={() => setReviewDialog(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6">
              Quick Review - Case #{selectedAnalysis?.id}
            </Typography>
            <IconButton onClick={() => setReviewDialog(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        
        <DialogContent>
          {selectedAnalysis && (
            <Grid container spacing={3}>
              {/* Image Section */}
              <Grid item xs={12} md={6}>
                <Typography variant="subtitle1" gutterBottom fontWeight="bold">
                  Patient Image
                </Typography>
                {selectedAnalysis.original_image ? (
                  <img
                    src={`data:image/jpeg;base64,${selectedAnalysis.original_image}`}
                    alt="Analysis"
                    style={{ width: '100%', height: 'auto', borderRadius: 8, maxHeight: 400 }}
                  />
                ) : (
                  <Paper sx={{ p: 4, textAlign: 'center' }}>
                    <ImageIcon sx={{ fontSize: 48, color: 'text.secondary' }} />
                    <Typography>No image available</Typography>
                  </Paper>
                )}
              </Grid>

              {/* Case Details */}
              <Grid item xs={12} md={6}>
                <Typography variant="subtitle1" gutterBottom fontWeight="bold">
                  Case Details
                </Typography>
                
                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Patient:</Typography>
                  <Typography variant="body1">{selectedAnalysis.patient.email}</Typography>
                </Box>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Date:</Typography>
                  <Typography variant="body1">{formatDate(selectedAnalysis.created_at)}</Typography>
                </Box>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Face Detection:</Typography>
                  <Chip
                    size="small"
                    label={selectedAnalysis.face_detected ? 'Detected' : 'Not Detected'}
                    color={selectedAnalysis.face_detected ? 'success' : 'error'}
                  />
                </Box>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Conditions Found:</Typography>
                  <Typography variant="body1">{selectedAnalysis.conditions?.length || 0}</Typography>
                </Box>

                <Divider sx={{ my: 2 }} />

                <Typography variant="subtitle2" gutterBottom>
                  AI Analysis Summary:
                </Typography>
                <Typography variant="body2" sx={{ mb: 2 }}>
                  {selectedAnalysis.summary}
                </Typography>
              </Grid>

              {/* Review Form */}
              <Grid item xs={12}>
                <Divider sx={{ mb: 3 }} />
                <Typography variant="h6" gutterBottom>
                  Doctor Review
                </Typography>

                {/* Review History Button */}
                {selectedAnalysis && selectedAnalysis.review_count > 1 && (
                  <Box sx={{ mb: 2 }}>
                    <Button
                      variant="outlined"
                      size="small"
                      startIcon={<HistoryIcon />}
                      onClick={() => setReviewHistoryDialog(true)}
                      sx={{ mb: 2, mr: 2 }}
                    >
                      View Review History ({selectedAnalysis.review_count} reviews)
                    </Button>
                    
                    {/* Session History Button */}
                    <Button
                      variant="outlined"
                      size="small"
                      startIcon={<TimelineIcon />}
                      onClick={() => {
                        setSelectedAnalysisId(selectedAnalysis.id);
                        setSessionHistoryDialog(true);
                      }}
                      sx={{ mb: 2 }}
                      color="secondary"
                    >
                      View Session History
                    </Button>
                  </Box>
                )}
                
                {/* Session History Button for cases without review history */}
                {selectedAnalysis && (!selectedAnalysis.review_count || selectedAnalysis.review_count <= 1) && (
                  <Box sx={{ mb: 2 }}>
                    <Button
                      variant="outlined"
                      size="small"
                      startIcon={<TimelineIcon />}
                      onClick={() => {
                        setSelectedAnalysisId(selectedAnalysis.id);
                        setSessionHistoryDialog(true);
                      }}
                      sx={{ mb: 2 }}
                      color="secondary"
                    >
                      View Session History
                    </Button>
                  </Box>
                )}

                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <FormControl fullWidth sx={{ mb: 2 }}>
                      <InputLabel>Verification Status</InputLabel>
                      <Select
                        value={verificationStatus}
                        label="Verification Status"
                        onChange={(e) => setVerificationStatus(e.target.value)}
                      >
                        <MenuItem value="correct">✅ Correct Analysis</MenuItem>
                        <MenuItem value="incorrect">❌ Incorrect Analysis</MenuItem>
                        <MenuItem value="needs_review">⚠️ Needs Further Review</MenuItem>
                        <MenuItem value="followup_required">📅 Follow-up Required</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>

                  <Grid item xs={12} md={6}>
                    <FormControl fullWidth sx={{ mb: 2 }}>
                      <InputLabel>Priority Level</InputLabel>
                      <Select
                        value={priorityLevel}
                        label="Priority Level"
                        onChange={(e) => setPriorityLevel(e.target.value)}
                      >
                        <MenuItem value="low">🟢 Low</MenuItem>
                        <MenuItem value="normal">🟡 Normal</MenuItem>
                        <MenuItem value="high">🟠 High</MenuItem>
                        <MenuItem value="urgent">🔴 Urgent</MenuItem>
                      </Select>
                    </FormControl>
                  </Grid>

                  <Grid item xs={12}>
                    <Typography variant="subtitle2" gutterBottom>
                      Quick Tags:
                    </Typography>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 2 }}>
                      {availableTags.map((tag) => (
                        <Chip
                          key={tag}
                          label={tag}
                          onClick={() => handleTagToggle(tag)}
                          color={reviewTags.includes(tag) ? 'primary' : 'default'}
                          variant={reviewTags.includes(tag) ? 'filled' : 'outlined'}
                          size="small"
                        />
                      ))}
                    </Box>
                  </Grid>

                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      multiline
                      rows={3}
                      label="Professional Comments"
                      value={reviewComments}
                      onChange={(e) => setReviewComments(e.target.value)}
                      placeholder="Add your professional assessment and recommendations..."
                      sx={{ mb: 2 }}
                    />
                  </Grid>

                  <Grid item xs={12}>
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                      <input
                        type="checkbox"
                        checked={followUpRequired}
                        onChange={(e) => setFollowUpRequired(e.target.checked)}
                        style={{ marginRight: 8 }}
                      />
                      <Typography variant="body2">
                        Follow-up appointment required
                      </Typography>
                    </Box>

                    {followUpRequired && (
                      <TextField
                        fullWidth
                        multiline
                        rows={2}
                        label="Follow-up Notes"
                        value={followUpNotes}
                        onChange={(e) => setFollowUpNotes(e.target.value)}
                        placeholder="Specify follow-up requirements..."
                      />
                    )}
                  </Grid>
                </Grid>
              </Grid>
            </Grid>
          )}
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setReviewDialog(false)}>
            Cancel
          </Button>
          <Button
            onClick={handleSubmitReview}
            variant="contained"
            disabled={submitting}
            startIcon={submitting ? <CircularProgress size={16} /> : <SaveIcon />}
          >
            {submitting ? 'Saving...' : 'Submit Review'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Review History Dialog */}
      <Dialog
        open={reviewHistoryDialog}
        onClose={() => setReviewHistoryDialog(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6">
              Review History - Case #{selectedAnalysis?.id}
            </Typography>
            <IconButton onClick={() => setReviewHistoryDialog(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        
        <DialogContent>
          {selectedAnalysis && selectedAnalysis.doctor_reviews && (
            <Box sx={{ maxHeight: '60vh', overflow: 'auto' }}>
              {selectedAnalysis.doctor_reviews.map((review, index) => (
                <Card key={review.id} sx={{ mb: 2, border: index === 0 ? '2px solid #1976d2' : '1px solid #e0e0e0' }}>
                  <CardContent>
                    {index === 0 && (
                      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                        <Chip size="small" label="Latest Review" color="primary" />
                      </Box>
                    )}
                    
                    <Grid container spacing={2}>
                      <Grid item xs={12} md={6}>
                        <Box sx={{ mb: 1 }}>
                          <Typography variant="body2" color="text.secondary">Reviewed by:</Typography>
                          <Typography variant="body1" fontWeight="bold">{review.doctor_name}</Typography>
                        </Box>
                        
                        <Box sx={{ mb: 1 }}>
                          <Typography variant="body2" color="text.secondary">Date:</Typography>
                          <Typography variant="body2">
                            {new Date(review.reviewed_at).toLocaleString('en-US', {
                              year: 'numeric',
                              month: 'short',
                              day: 'numeric',
                              hour: '2-digit',
                              minute: '2-digit'
                            })}
                          </Typography>
                        </Box>
                      </Grid>
                      
                      <Grid item xs={12} md={6}>
                        <Box sx={{ mb: 1 }}>
                          <Typography variant="body2" color="text.secondary">Status:</Typography>
                          <Chip
                            size="small"
                            label={review.verification_status}
                            color={review.verification_status === 'correct' ? 'success' : 'warning'}
                          />
                        </Box>
                        
                        <Box sx={{ mb: 1 }}>
                          <Typography variant="body2" color="text.secondary">Priority:</Typography>
                          <Chip
                            size="small"
                            label={review.priority_level}
                            sx={{ 
                              bgcolor: getPriorityColor(review.priority_level),
                              color: 'white'
                            }}
                          />
                        </Box>
                      </Grid>
                      
                      <Grid item xs={12}>
                        <Typography variant="body2" color="text.secondary">Comments:</Typography>
                        <Paper sx={{ p: 2, bgcolor: 'grey.50', mt: 1 }}>
                          <Typography variant="body2">
                            {review.comment && review.comment.trim() !== '' 
                              ? review.comment 
                              : <em style={{ color: '#888' }}>No comments provided</em>
                            }
                          </Typography>
                        </Paper>
                      </Grid>
                      
                      {review.tags && review.tags.length > 0 && (
                        <Grid item xs={12}>
                          <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>Tags:</Typography>
                          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                            {review.tags.map((tag, tagIndex) => (
                              <Chip key={tagIndex} size="small" label={tag} variant="outlined" />
                            ))}
                          </Box>
                        </Grid>
                      )}
                      
                      {review.follow_up_required && (
                        <Grid item xs={12}>
                          <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                            <ScheduleIcon color="warning" sx={{ mr: 1 }} />
                            <Typography variant="body2" color="warning.main" fontWeight="bold">
                              Follow-up Required
                            </Typography>
                          </Box>
                          {review.follow_up_notes && (
                            <Paper sx={{ p: 2, bgcolor: 'warning.light', opacity: 0.1, mt: 1 }}>
                              <Typography variant="body2">{review.follow_up_notes}</Typography>
                            </Paper>
                          )}
                        </Grid>
                      )}
                    </Grid>
                  </CardContent>
                </Card>
              ))}
            </Box>
          )}
        </DialogContent>
        
        <DialogActions>
          <Button onClick={() => setReviewHistoryDialog(false)}>
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Password Change Dialog */}
      <Dialog open={passwordDialog} onClose={() => setPasswordDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">
              <VpnKeyIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
              Change Password
            </Typography>
            <IconButton onClick={() => setPasswordDialog(false)}>
              <CancelIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          <Box sx={{ mt: 2 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
              Update your account password. You'll need to provide your current password for security.
            </Typography>
            
            <TextField
              fullWidth
              label="Current Password"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
              sx={{ mb: 2 }}
            />
            
            <TextField
              fullWidth
              label="New Password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
              helperText="Minimum 8 characters required"
              error={newPassword.length > 0 && newPassword.length < 8}
              sx={{ mb: 2 }}
            />
            
            <TextField
              fullWidth
              label="Confirm New Password"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              error={confirmPassword.length > 0 && newPassword !== confirmPassword}
              helperText={confirmPassword.length > 0 && newPassword !== confirmPassword ? "Passwords don't match" : ""}
            />
          </Box>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button 
            onClick={() => setPasswordDialog(false)} 
            disabled={updatingPassword}
          >
            Cancel
          </Button>
          <Button
            onClick={handlePasswordChange}
            variant="contained"
            disabled={updatingPassword || !currentPassword || !newPassword || !confirmPassword || newPassword !== confirmPassword || newPassword.length < 8}
            startIcon={updatingPassword ? <CircularProgress size={20} /> : <VpnKeyIcon />}
          >
            {updatingPassword ? 'Updating...' : 'Update Password'}
          </Button>
        </DialogActions>
      </Dialog>
        </>
      )}

      {/* Patient Management Tab Content */}
      {activeTab === 1 && (
        <Box>
          {/* Patient Search and Add */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
            <TextField
              placeholder="Search patients..."
              value={patientSearchTerm}
              onChange={(e) => setPatientSearchTerm(e.target.value)}
              sx={{ minWidth: 300 }}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon />
                  </InputAdornment>
                ),
              }}
            />
            <Button
              variant="contained"
              startIcon={<PersonAddIcon />}
              onClick={() => navigate('/analysis')}
            >
              Add New Patient
            </Button>
          </Box>

          {/* Patient Error Alert */}
          {patientsError && (
            <Alert severity="error" sx={{ mb: 2 }} onClose={() => setPatientsError(null)}>
              {patientsError}
            </Alert>
          )}

          {/* Patients Table */}
          <Paper sx={{ mb: 3 }}>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Patient</TableCell>
                    <TableCell>Age</TableCell>
                    <TableCell>Gender</TableCell>
                    <TableCell>MRN</TableCell>
                    <TableCell>Last Analysis</TableCell>
                    <TableCell>Total Analyses</TableCell>
                    <TableCell>Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {patientsLoading ? (
                    <TableRow>
                      <TableCell colSpan={7} align="center">
                        <CircularProgress />
                      </TableCell>
                    </TableRow>
                  ) : patients.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={7} align="center">
                        <Typography variant="body2" color="text.secondary">
                          No patients found
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ) : (
                    patients.map((patient) => (
                      <TableRow key={patient.id}>
                        <TableCell>
                          <Box sx={{ display: 'flex', alignItems: 'center' }}>
                            <Avatar sx={{ mr: 2, bgcolor: 'primary.main' }}>
                              <PersonIcon />
                            </Avatar>
                            <Box>
                              <Typography variant="body2" fontWeight="bold">
                                {patient.full_name}
                              </Typography>
                            </Box>
                          </Box>
                        </TableCell>
                        <TableCell>{patient.age || '-'}</TableCell>
                        <TableCell>{patient.gender || '-'}</TableCell>
                        <TableCell>{patient.medical_record_number || '-'}</TableCell>
                        <TableCell>
                          {patient.last_analysis_date 
                            ? formatDate(patient.last_analysis_date)
                            : '-'
                          }
                        </TableCell>
                        <TableCell>{patient.total_analyses}</TableCell>
                        <TableCell>
                          <Button
                            size="small"
                            variant="outlined"
                            onClick={() => loadPatientDetails(patient.id)}
                          >
                            View Details
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </TableContainer>
            
            {/* Pagination */}
            <TablePagination
              component="div"
              count={totalPatients}
              page={patientsPage - 1}
              onPageChange={(event, newPage) => setPatientsPage(newPage + 1)}
              rowsPerPage={patientsPerPage}
              onRowsPerPageChange={(event) => {
                setPatientsPerPage(parseInt(event.target.value, 10));
                setPatientsPage(1);
              }}
              rowsPerPageOptions={[5, 10, 25, 50]}
            />
          </Paper>
        </Box>
      )}

      {/* Success Snackbar */}
      <Snackbar
        open={!!success}
        autoHideDuration={3000}
        onClose={() => setSuccess(null)}
        message={success}
      />

      {/* Session History Dialog */}
      {selectedAnalysisId && (
        <SessionHistoryViewer
          analysisId={selectedAnalysisId}
          isDialog={true}
          onClose={() => {
            setSessionHistoryDialog(false);
            setSelectedAnalysisId(null);
          }}
        />
      )}

      {/* Patient Details Dialog */}
      <Dialog
        open={patientDetailsDialog}
        onClose={() => setPatientDetailsDialog(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            <PersonIcon sx={{ mr: 1 }} />
            Patient Details
          </Box>
        </DialogTitle>
        <DialogContent>
          {selectedPatient && (
            <Grid container spacing={3} sx={{ mt: 1 }}>
              {/* Basic Info */}
              <Grid item xs={12} md={6}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Personal Information
                    </Typography>
                    <Stack spacing={2}>
                      <Box>
                        <Typography variant="body2" color="text.secondary">
                          Full Name
                        </Typography>
                        <Typography variant="body1">
                          {selectedPatient.full_name}
                        </Typography>
                      </Box>
                      <Box>
                        <Typography variant="body2" color="text.secondary">
                          Age
                        </Typography>
                        <Typography variant="body1">
                          {selectedPatient.age || 'Not specified'}
                        </Typography>
                      </Box>
                      <Box>
                        <Typography variant="body2" color="text.secondary">
                          Gender
                        </Typography>
                        <Typography variant="body1">
                          {selectedPatient.gender || 'Not specified'}
                        </Typography>
                      </Box>
                      <Box>
                        <Typography variant="body2" color="text.secondary">
                          Medical Record Number
                        </Typography>
                        <Typography variant="body1">
                          {selectedPatient.medical_record_number || 'Not assigned'}
                        </Typography>
                      </Box>
                    </Stack>
                  </CardContent>
                </Card>
              </Grid>

              {/* Contact Info */}
              <Grid item xs={12} md={6}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Contact Information
                    </Typography>
                    <Stack spacing={2}>
                      {selectedPatient.email && (
                        <Box sx={{ display: 'flex', alignItems: 'center' }}>
                          <EmailIcon sx={{ mr: 1, color: 'text.secondary' }} />
                          <Typography variant="body1">
                            {selectedPatient.email}
                          </Typography>
                        </Box>
                      )}
                      {selectedPatient.phone_number && (
                        <Box sx={{ display: 'flex', alignItems: 'center' }}>
                          <PhoneIcon sx={{ mr: 1, color: 'text.secondary' }} />
                          <Typography variant="body1">
                            {selectedPatient.phone_number}
                          </Typography>
                        </Box>
                      )}
                      {(selectedPatient.address_line1 || selectedPatient.city) && (
                        <Box>
                          <Typography variant="body2" color="text.secondary">
                            Address
                          </Typography>
                          <Typography variant="body1">
                            {[
                              selectedPatient.address_line1,
                              selectedPatient.address_line2,
                              selectedPatient.city,
                              selectedPatient.state_province,
                              selectedPatient.postal_code,
                              selectedPatient.country
                            ].filter(Boolean).join(', ') || 'Not provided'}
                          </Typography>
                        </Box>
                      )}
                    </Stack>
                  </CardContent>
                </Card>
              </Grid>

              {/* Analysis History */}
              <Grid item xs={12}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Analysis History
                    </Typography>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <Typography variant="body1">
                        Total Analyses: <strong>{selectedPatient.total_analyses}</strong>
                      </Typography>
                      <Typography variant="body1">
                        Last Analysis: {selectedPatient.last_analysis_date 
                          ? formatDate(selectedPatient.last_analysis_date)
                          : 'None'
                        }
                      </Typography>
                    </Box>
                    <Box sx={{ mt: 2 }}>
                      <Button
                        variant="outlined"
                        startIcon={<HistoryIcon />}
                        onClick={() => loadPatientAnalysisHistory(selectedPatient.id)}
                        disabled={loadingAnalysisHistory}
                      >
                        {loadingAnalysisHistory ? 'Loading...' : 'View Analysis History'}
                      </Button>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>
            </Grid>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPatientDetailsDialog(false)}>
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Patient Analysis History Dialog */}
      <Dialog
        open={analysisHistoryDialog}
        onClose={() => setAnalysisHistoryDialog(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            <HistoryIcon sx={{ mr: 1 }} />
            Analysis History
            {selectedPatient && (
              <Chip 
                label={selectedPatient.full_name} 
                sx={{ ml: 2 }} 
                variant="outlined" 
              />
            )}
          </Box>
        </DialogTitle>
        <DialogContent>
          {patientAnalysisHistory.length === 0 ? (
            <Box sx={{ textAlign: 'center', py: 4 }}>
              <Typography variant="body1" color="text.secondary">
                No analysis history found for this patient.
              </Typography>
            </Box>
          ) : (
            <Box sx={{ mt: 2 }}>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Total analyses: {patientAnalysisHistory.length}
              </Typography>
              <Grid container spacing={2}>
                {patientAnalysisHistory.map((analysis) => (
                  <Grid item xs={12} key={analysis.id}>
                    <Card>
                      <CardContent>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                          <Typography variant="h6">
                            Analysis #{analysis.id}
                          </Typography>
                          <Chip
                            label={formatDate(analysis.created_at)}
                            size="small"
                            variant="outlined"
                          />
                        </Box>
                        
                        <Grid container spacing={2}>
                          <Grid item xs={12} md={8}>
                            <Typography variant="body2" sx={{ mb: 1 }}>
                              <strong>Summary:</strong> {analysis.summary}
                            </Typography>
                            
                            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
                              <Chip
                                size="small"
                                label={`${analysis.num_conditions} condition(s)`}
                                color="primary"
                                variant="outlined"
                              />
                              <Chip
                                size="small"
                                label={analysis.face_detected ? 'Face Detected' : 'No Face'}
                                color={analysis.face_detected ? 'success' : 'warning'}
                                variant="outlined"
                              />
                              <Chip
                                size="small"
                                label={analysis.priority_level || 'Normal'}
                                color={analysis.priority_level === 'high' ? 'error' : 'default'}
                                variant="outlined"
                              />
                            </Box>
                          </Grid>
                          
                          <Grid item xs={12} md={4}>
                            <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end' }}>
                              <Button
                                size="small"
                                variant="outlined"
                                startIcon={<TimelineIcon />}
                                onClick={() => {
                                  setSelectedAnalysisId(analysis.id);
                                  setAnalysisHistoryDialog(false);
                                }}
                              >
                                Session History
                              </Button>
                              <Button
                                size="small"
                                variant="outlined"
                                startIcon={<VisibilityIcon />}
                                onClick={() => {
                                  // Open the full analysis review
                                  handleQuickReview(analysis.id);
                                }}
                              >
                                Details
                              </Button>
                            </Box>
                          </Grid>
                        </Grid>
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAnalysisHistoryDialog(false)}>
            Close
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default DoctorDashboard; 