import React, { useState, useEffect } from 'react';
import {
  Container,
  Typography,
  Box,
  Paper,
  Grid,
  Card,
  CardContent,
  Button,
  IconButton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  TextField,
  InputAdornment,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  FormLabel,
  Switch,
  FormControlLabel,
  Alert,
  CircularProgress,
  Fab,
  useTheme,
  alpha,
  Tab,
  Tabs,
  Chip,
  Tooltip,
  InputLabel,
  Select,
  MenuItem,
  Divider
} from '@mui/material';
import {
  Search as SearchIcon,
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Person as PersonIcon,
  PersonAdd as PersonAddIcon,
  MedicalServices as MedicalServicesIcon,
  Dashboard as DashboardIcon,
  Refresh as RefreshIcon,
  Close as CloseIcon,
  Visibility as VisibilityIcon,
  LocalHospital as LocalHospitalIcon,
  FilterList as FilterListIcon,
  Image as ImageIcon,
  History as HistoryIcon,
  Schedule as ScheduleIcon,
  VpnKey as VpnKeyIcon,
  Timeline as TimelineIcon
} from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import apiService, { Doctor, CreateDoctorRequest, UpdateDoctorRequest } from '../services/api';
import SessionHistoryViewer from '../components/SessionHistoryViewer';

interface DoctorFormData {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  specialization: string;
  license_number: string;
  phone: string;
  address_line1: string;
  address_line2: string;
  city: string;
  state_province: string;
  postal_code: string;
  country: string;
  is_active: boolean;
  can_access_all_analyses: boolean;
}

interface Case {
  id: number;
  created_at: string;
  user_id: string;
  user_email: string;
  user_name: string;
  summary: string;
  face_detected: boolean;
  num_conditions: number;
  has_image: boolean;
  skin_type?: string;
  skin_tone?: string;
  review_count: number;
  has_medgemma_diagnosis: boolean;
  has_medgemma_treatment: boolean;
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

const AdminDashboard: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  
  // State management
  const [tabValue, setTabValue] = useState(0);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [totalCount, setTotalCount] = useState(0);
  const [activeOnly, setActiveOnly] = useState(false);
  
  // Case management states
  const [cases, setCases] = useState<Case[]>([]);
  const [casePage, setCasePage] = useState(1);
  const [casePerPage, setCasePerPage] = useState(50);
  const [caseTotalCount, setCaseTotalCount] = useState(0);
  const [caseTotalPages, setCaseTotalPages] = useState(1);
  const [caseSearchTerm, setCaseSearchTerm] = useState('');
  const [caseDateFilter, setCaseDateFilter] = useState('all');
  const [caseConditionFilter, setCaseConditionFilter] = useState('');
  const [caseUserFilter, setCaseUserFilter] = useState('');
  const [reviewedOnly, setReviewedOnly] = useState(false);
  
  // Case details states
  const [selectedAnalysis, setSelectedAnalysis] = useState<FullAnalysisData | null>(null);
  const [caseDetailsDialog, setCaseDetailsDialog] = useState(false);
  const [, setSessionHistoryDialog] = useState(false);
  const [selectedAnalysisId, setSelectedAnalysisId] = useState<number | null>(null);
  
  // Dialog states
  const [openCreateDialog, setOpenCreateDialog] = useState(false);
  const [openEditDialog, setOpenEditDialog] = useState(false);
  const [openDeleteDialog, setOpenDeleteDialog] = useState(false);
  const [selectedDoctor, setSelectedDoctor] = useState<Doctor | null>(null);
  
  // Review history states
  const [reviewHistoryDialog, setReviewHistoryDialog] = useState(false);
  const [formData, setFormData] = useState<DoctorFormData>({
    email: '',
    password: '',
    first_name: '',
    last_name: '',
    specialization: '',
    license_number: '',
    phone: '',
    address_line1: '',
    address_line2: '',
    city: '',
    state_province: '',
    postal_code: '',
    country: 'Tunisia',
    is_active: true,
    can_access_all_analyses: false
  });
  const [submitting, setSubmitting] = useState(false);

  // Permission management states
  const [updatingPermissions, setUpdatingPermissions] = useState<number | null>(null);

  // Password management states
  const [passwordDialog, setPasswordDialog] = useState(false);
  const [selectedDoctorForPassword, setSelectedDoctorForPassword] = useState<Doctor | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [updatingPassword, setUpdatingPassword] = useState(false);

  // Check if user is admin
  useEffect(() => {
    if (!apiService.isAdmin()) {
      navigate('/login');
      return;
    }
    if (tabValue === 0) {
      fetchDoctors();
    } else if (tabValue === 1) {
      fetchCases();
    }
  }, [navigate, page, rowsPerPage, searchTerm, activeOnly, tabValue, casePage, casePerPage, caseSearchTerm, caseDateFilter, caseConditionFilter, caseUserFilter, reviewedOnly]);

  const fetchDoctors = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiService.getDoctors({
        skip: page * rowsPerPage,
        limit: rowsPerPage,
        search: searchTerm || undefined,
        active_only: activeOnly
      });
      
      if (response.success && response.data) {
        setDoctors(response.data);
        setTotalCount(response.data.length); // Backend should return total_count
      } else {
        setError(response.error || 'Failed to fetch doctors');
      }
    } catch (err) {
      setError('An error occurred while fetching doctors');
      console.error('Error fetching doctors:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchCases = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response = await apiService.getAdminCases({
        page: casePage,
        per_page: casePerPage,
        search: caseSearchTerm || undefined,
        date_filter: caseDateFilter === 'all' ? undefined : caseDateFilter,
        condition_filter: caseConditionFilter || undefined,
        user_filter: caseUserFilter || undefined,
        reviewed_only: reviewedOnly
      });
      
      if (response.success && response.data) {
        setCases(response.data.cases || []);
        setCaseTotalCount(response.data.total_count || 0);
        setCaseTotalPages(response.data.total_pages || 1);
      } else {
        setError(response.error || 'Failed to fetch cases');
      }
    } catch (err) {
      setError('Error fetching cases');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDoctor = async () => {
    try {
      setSubmitting(true);
      setError(null);
      
      const response = await apiService.createDoctorWithPassword(formData);
      
      if (response.success) {
        setOpenCreateDialog(false);
        resetForm();
        fetchDoctors();
        setSuccess(`Doctor ${formData.first_name} ${formData.last_name} created successfully`);
      } else {
        setError(response.error || 'Failed to create doctor');
      }
    } catch (err) {
      setError('An error occurred while creating doctor');
      console.error('Error creating doctor:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateDoctor = async () => {
    if (!selectedDoctor) return;
    
    try {
      setSubmitting(true);
      setError(null);
      
      const response = await apiService.updateDoctor(selectedDoctor.id, formData);
      
      if (response.success) {
        setOpenEditDialog(false);
        resetForm();
        setSelectedDoctor(null);
        fetchDoctors();
      } else {
        setError(response.error || 'Failed to update doctor');
      }
    } catch (err) {
      setError('An error occurred while updating doctor');
      console.error('Error updating doctor:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteDoctor = async () => {
    if (!selectedDoctor) return;
    
    try {
      setSubmitting(true);
      setError(null);
      
      const response = await apiService.deleteDoctor(selectedDoctor.id);
      
      if (response.success) {
        setOpenDeleteDialog(false);
        setSelectedDoctor(null);
        fetchDoctors();
        setSuccess(`Doctor ${selectedDoctor.first_name} ${selectedDoctor.last_name} deleted successfully`);
      } else {
        setError(response.error || 'Failed to delete doctor');
      }
    } catch (err) {
      setError('An error occurred while deleting doctor');
      console.error('Error deleting doctor:', err);
    } finally {
      setSubmitting(false);
    }
  };

  const handlePermissionToggle = async (doctorId: number, currentPermission: boolean) => {
    try {
      setUpdatingPermissions(doctorId);
      setError(null);
      
      const response = await apiService.updateDoctorPermissions(doctorId, {
        can_access_all_analyses: !currentPermission
      });
      
      if (response.success) {
        // Update local state
        setDoctors(prevDoctors => 
          prevDoctors.map(doctor => 
            doctor.id === doctorId 
              ? { ...doctor, can_access_all_analyses: !currentPermission }
              : doctor
          )
        );
      } else {
        setError(response.error || 'Failed to update doctor permissions');
      }
    } catch (err) {
      setError('An error occurred while updating permissions');
      console.error('Error updating permissions:', err);
    } finally {
      setUpdatingPermissions(null);
    }
  };

  const handleUpdatePassword = async () => {
    if (!selectedDoctorForPassword || !newPassword || newPassword.length < 8) return;
    
    try {
      setUpdatingPassword(true);
      setError(null);
      setSuccess(null);
      
      const response = await apiService.updateDoctorPassword(selectedDoctorForPassword.id, newPassword);
      
      if (response.success) {
        setPasswordDialog(false);
        setNewPassword('');
        setSelectedDoctorForPassword(null);
        // Show success message
        setSuccess(`Password updated successfully for Dr. ${selectedDoctorForPassword.first_name} ${selectedDoctorForPassword.last_name}`);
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

  const openPasswordDialog = (doctor: Doctor) => {
    setSelectedDoctorForPassword(doctor);
    setNewPassword('');
    setPasswordDialog(true);
  };

  const resetForm = () => {
    setFormData({
      email: '',
      password: '',
      first_name: '',
      last_name: '',
      specialization: '',
      license_number: '',
      phone: '',
      address_line1: '',
      address_line2: '',
      city: '',
      state_province: '',
      postal_code: '',
      country: 'Tunisia',
      is_active: true,
      can_access_all_analyses: false
    });
  };

  const openEditDialogWithDoctor = (doctor: Doctor) => {
    setSelectedDoctor(doctor);
    setFormData({
      email: doctor.email,
      password: '', // Don't show existing password for security
      first_name: doctor.first_name || '',
      last_name: doctor.last_name || '',
      specialization: doctor.specialization || '',
      license_number: doctor.license_number || '',
      phone: doctor.phone || '',
      address_line1: (doctor as any).address_line1 || '',
      address_line2: (doctor as any).address_line2 || '',
      city: (doctor as any).city || '',
      state_province: (doctor as any).state_province || '',
      postal_code: (doctor as any).postal_code || '',
      country: (doctor as any).country || 'Tunisia',
      is_active: doctor.is_active,
      can_access_all_analyses: doctor.can_access_all_analyses || false
    });
    setOpenEditDialog(true);
  };

  const openDeleteDialogWithDoctor = (doctor: Doctor) => {
    setSelectedDoctor(doctor);
    setOpenDeleteDialog(true);
  };

  const handleViewCaseDetails = async (caseId: number) => {
    try {
      setLoading(true);
      const response = await apiService.getAdminCaseDetails(caseId);
      
      if (response.success && response.data) {
        setSelectedAnalysis(response.data);
        setCaseDetailsDialog(true);
      } else {
        setError(response.error || 'Failed to load case details');
      }
    } catch (err) {
      setError('Error loading case details');
      console.error('Error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getDoctorFullName = (doctor: Doctor) => {
    if (doctor.first_name && doctor.last_name) {
      return `${doctor.first_name} ${doctor.last_name}`;
    }
    return doctor.email;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 8 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h4" component="h1" fontWeight="bold" color="primary">
            <DashboardIcon sx={{ mr: 2, verticalAlign: 'middle' }} />
            Admin Dashboard
          </Typography>
          <Typography variant="subtitle1" color="text.secondary">
            Manage doctors and system settings
          </Typography>
        </Box>
        <Button
          variant="outlined"
          startIcon={<RefreshIcon />}
          onClick={tabValue === 0 ? fetchDoctors : fetchCases}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Success Alert */}
      {success && (
        <Alert severity="success" sx={{ mb: 3 }} onClose={() => setSuccess(null)}>
          {success}
        </Alert>
      )}

      {/* Navigation Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
          <Tab icon={<PersonIcon />} label="Doctor Management" />
          {/* Case Viewing tab hidden*/}
        </Tabs>
      </Box>

      {/* Doctor Management Tab */}
      {tabValue === 0 && (
        <Box>
          {/* Stats Cards */}
          <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <PersonIcon sx={{ fontSize: 40, color: 'primary.main', mr: 2 }} />
                <Box>
                  <Typography variant="h4" fontWeight="bold">
                    {doctors.length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Total Doctors
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <MedicalServicesIcon sx={{ fontSize: 40, color: 'success.main', mr: 2 }} />
                <Box>
                  <Typography variant="h4" fontWeight="bold">
                    {doctors.filter(d => d.is_active).length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Active Doctors
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <PersonAddIcon sx={{ fontSize: 40, color: 'info.main', mr: 2 }} />
                <Box>
                  <Typography variant="h4" fontWeight="bold">
                    {doctors.filter(d => !d.last_login).length}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Never Logged In
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <MedicalServicesIcon sx={{ fontSize: 40, color: 'warning.main', mr: 2 }} />
                <Box>
                  <Typography variant="h4" fontWeight="bold">
                    {new Set(doctors.map(d => d.specialization).filter(Boolean)).size}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Specializations
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Doctors Table */}
      <Paper sx={{ borderRadius: 2, overflow: 'hidden' }}>
        {/* Table Header */}
        <Box sx={{ p: 3, borderBottom: 1, borderColor: 'divider' }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6" fontWeight="bold">
              Doctors Management
            </Typography>
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={() => setOpenCreateDialog(true)}
              sx={{ borderRadius: 2 }}
            >
              Add Doctor
            </Button>
          </Box>
          
          {/* Search and Filters */}
          <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
            <TextField
              placeholder="Search doctors..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon />
                  </InputAdornment>
                ),
              }}
              sx={{ flexGrow: 1 }}
            />
            <FormControlLabel
              control={
                <Switch
                  checked={activeOnly}
                  onChange={(e) => setActiveOnly(e.target.checked)}
                />
              }
              label="Active Only"
            />
          </Box>
        </Box>

        {/* Table */}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Email</TableCell>
                <TableCell>Specialization</TableCell>
                <TableCell>License</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Permissions</TableCell>
                <TableCell>Last Login</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={8} align="center" sx={{ py: 4 }}>
                    <CircularProgress />
                  </TableCell>
                </TableRow>
              ) : doctors.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={8} align="center" sx={{ py: 4 }}>
                    <Typography variant="body2" color="text.secondary">
                      No doctors found
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                doctors.map((doctor) => (
                  <TableRow key={doctor.id} hover>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center' }}>
                        <PersonIcon sx={{ mr: 1, color: 'text.secondary' }} />
                        <Typography variant="body2" fontWeight="medium">
                          {getDoctorFullName(doctor)}
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {doctor.email}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {doctor.specialization || 'Not specified'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {doctor.license_number || 'Not provided'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={doctor.is_active ? 'Active' : 'Inactive'}
                        color={doctor.is_active ? 'success' : 'error'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <FormControlLabel
                          control={
                            <Switch
                              checked={doctor.can_access_all_analyses || false}
                              onChange={() => handlePermissionToggle(doctor.id, doctor.can_access_all_analyses || false)}
                              disabled={updatingPermissions === doctor.id}
                              size="small"
                            />
                          }
                          label={
                            <Typography variant="caption" color="text.secondary">
                              {doctor.can_access_all_analyses ? 'Full Access' : 'Own Only'}
                            </Typography>
                          }
                          sx={{ m: 0 }}
                        />
                        {updatingPermissions === doctor.id && (
                          <CircularProgress size={16} />
                        )}
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {doctor.last_login ? formatDate(doctor.last_login) : 'Never'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', gap: 1 }}>
                        <Tooltip title="Edit Doctor">
                        <IconButton
                          size="small"
                          onClick={() => openEditDialogWithDoctor(doctor)}
                          color="primary"
                        >
                          <EditIcon />
                        </IconButton>
                        </Tooltip>
                        <Tooltip title="Update Password">
                          <IconButton
                            size="small"
                            onClick={() => openPasswordDialog(doctor)}
                            color="secondary"
                          >
                            <VpnKeyIcon />
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Delete Doctor">
                        <IconButton
                          size="small"
                          onClick={() => openDeleteDialogWithDoctor(doctor)}
                          color="error"
                        >
                          <DeleteIcon />
                        </IconButton>
                        </Tooltip>
                      </Box>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>

        {/* Pagination */}
        <TablePagination
          rowsPerPageOptions={[5, 10, 25]}
          component="div"
          count={totalCount}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={(_, newPage) => setPage(newPage)}
          onRowsPerPageChange={(e) => {
            setRowsPerPage(parseInt(e.target.value, 10));
            setPage(0);
          }}
        />
      </Paper>

      {/* Create Doctor Dialog */}
      <Dialog open={openCreateDialog} onClose={() => setOpenCreateDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">Create New Doctor</Typography>
            <IconButton onClick={() => setOpenCreateDialog(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          <Grid container spacing={3} sx={{ mt: 1 }}>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                required
                helperText="Minimum 8 characters"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="First Name"
                value={formData.first_name}
                onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Last Name"
                value={formData.last_name}
                onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Specialization"
                value={formData.specialization}
                onChange={(e) => setFormData({ ...formData, specialization: e.target.value })}
                placeholder="e.g., Dermatology, General Practice"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="License Number"
                value={formData.license_number}
                onChange={(e) => setFormData({ ...formData, license_number: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Phone"
                value={formData.phone}
                onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                placeholder="+216-XX-XXX-XXX"
              />
            </Grid>
            
            {/* Address Fields */}
            <Grid item xs={12}>
              <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 'bold' }}>Address Information</Typography>
              <Divider />
            </Grid>
            <Grid item xs={12} sm={8}>
              <TextField
                fullWidth
                label="Address Line 1"
                value={formData.address_line1}
                onChange={(e) => setFormData({ ...formData, address_line1: e.target.value })}
                placeholder="Street address"
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Address Line 2"
                value={formData.address_line2}
                onChange={(e) => setFormData({ ...formData, address_line2: e.target.value })}
                placeholder="Apt, suite, etc."
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="City"
                value={formData.city}
                onChange={(e) => setFormData({ ...formData, city: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="State/Province"
                value={formData.state_province}
                onChange={(e) => setFormData({ ...formData, state_province: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Postal Code"
                value={formData.postal_code}
                onChange={(e) => setFormData({ ...formData, postal_code: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Country"
                value={formData.country}
                onChange={(e) => setFormData({ ...formData, country: e.target.value })}
              />
            </Grid>
            
            {/* Permissions */}
            <Grid item xs={12}>
              <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 'bold' }}>Permissions</Typography>
              <Divider />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControlLabel
                control={
                  <Switch
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  />
                }
                label="Active Account"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControlLabel
                control={
                  <Switch
                    checked={formData.can_access_all_analyses}
                    onChange={(e) => setFormData({ ...formData, can_access_all_analyses: e.target.checked })}
                  />
                }
                label="Can Access All Analyses"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setOpenCreateDialog(false)} disabled={submitting}>
            Cancel
          </Button>
          <Button
            onClick={handleCreateDoctor}
            variant="contained"
            disabled={submitting || !formData.email || !formData.password || !formData.first_name || !formData.last_name || formData.password.length < 8}
          >
            {submitting ? <CircularProgress size={20} /> : 'Create Doctor'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Edit Doctor Dialog */}
      <Dialog open={openEditDialog} onClose={() => setOpenEditDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">Edit Doctor</Typography>
            <IconButton onClick={() => setOpenEditDialog(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          <Grid container spacing={3} sx={{ mt: 1 }}>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControlLabel
                control={
                  <Switch
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  />
                }
                label="Active"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="First Name"
                value={formData.first_name}
                onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Last Name"
                value={formData.last_name}
                onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Specialization"
                value={formData.specialization}
                onChange={(e) => setFormData({ ...formData, specialization: e.target.value })}
                placeholder="e.g., Dermatology, General Practice"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="License Number"
                value={formData.license_number}
                onChange={(e) => setFormData({ ...formData, license_number: e.target.value })}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Phone"
                value={formData.phone}
                onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                placeholder="+1234567890"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setOpenEditDialog(false)} disabled={submitting}>
            Cancel
          </Button>
          <Button
            onClick={handleUpdateDoctor}
            variant="contained"
            disabled={submitting || !formData.email || !formData.first_name || !formData.last_name}
          >
            {submitting ? <CircularProgress size={20} /> : 'Update Doctor'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Doctor Dialog */}
      <Dialog open={openDeleteDialog} onClose={() => setOpenDeleteDialog(false)}>
        <DialogTitle>Confirm Delete</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to deactivate Dr. {selectedDoctor && getDoctorFullName(selectedDoctor)}?
            This action will make their account inactive but preserve their data.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDeleteDialog(false)} disabled={submitting}>
            Cancel
          </Button>
          <Button
            onClick={handleDeleteDoctor}
            color="error"
            variant="contained"
            disabled={submitting}
          >
            {submitting ? <CircularProgress size={20} /> : 'Deactivate'}
          </Button>
        </DialogActions>
      </Dialog>
        </Box>
      )}

      {/* Case Viewing Tab */}
      {tabValue === 1 && (
        <Box>
          {/* Case Filters */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={3}>
                  <TextField
                    fullWidth
                    label="Search cases..."
                    value={caseSearchTerm}
                    onChange={(e) => setCaseSearchTerm(e.target.value)}
                    InputProps={{
                      startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    }}
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <FormControl fullWidth>
                    <InputLabel>Date Filter</InputLabel>
                    <Select
                      value={caseDateFilter}
                      onChange={(e) => setCaseDateFilter(e.target.value)}
                    >
                      <MenuItem value="all">All Time</MenuItem>
                      <MenuItem value="today">Today</MenuItem>
                      <MenuItem value="week">This Week</MenuItem>
                      <MenuItem value="month">This Month</MenuItem>
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} md={2}>
                  <TextField
                    fullWidth
                    label="Condition Filter"
                    value={caseConditionFilter}
                    onChange={(e) => setCaseConditionFilter(e.target.value)}
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <TextField
                    fullWidth
                    label="User Filter"
                    value={caseUserFilter}
                    onChange={(e) => setCaseUserFilter(e.target.value)}
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={reviewedOnly}
                        onChange={(e) => setReviewedOnly(e.target.checked)}
                      />
                    }
                    label="Reviewed Only"
                  />
                </Grid>
                <Grid item xs={12} md={1}>
                  <Button
                    fullWidth
                    variant="outlined"
                    startIcon={<RefreshIcon />}
                    onClick={fetchCases}
                  >
                    Refresh
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Cases Table */}
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Case ID</TableCell>
                  <TableCell>User</TableCell>
                  <TableCell>Summary</TableCell>
                  <TableCell>Details</TableCell>
                  <TableCell>Reviews</TableCell>
                  <TableCell>Date</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {cases.map((case_) => (
                  <TableRow key={case_.id}>
                    <TableCell>
                      <Typography variant="body1" fontWeight="bold">
                        #{case_.id}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Box>
                        <Typography variant="body2" fontWeight="bold">
                          {case_.user_name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {case_.user_email}
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" sx={{ maxWidth: 200 }}>
                        {case_.summary}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Box display="flex" gap={1} flexWrap="wrap">
                        <Chip
                          size="small"
                          label={case_.face_detected ? 'Face ✓' : 'No Face'}
                          color={case_.face_detected ? 'success' : 'error'}
                        />
                        <Chip
                          size="small"
                          label={`${case_.num_conditions} Conditions`}
                          color="info"
                        />
                        {case_.has_image && (
                          <Chip size="small" label="Image" color="primary" />
                        )}
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        label={`${case_.review_count} Reviews`}
                        color={case_.review_count > 0 ? 'success' : 'warning'}
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {new Date(case_.created_at).toLocaleDateString()}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Tooltip title="View Details">
                        <IconButton
                          onClick={() => handleViewCaseDetails(case_.id)}
                        >
                          <VisibilityIcon />
                        </IconButton>
                      </Tooltip>
                      
                      <Tooltip title="View Session History">
                        <IconButton
                          onClick={() => {
                            setSelectedAnalysisId(case_.id);
                            setSessionHistoryDialog(true);
                          }}
                          color="secondary"
                        >
                          <TimelineIcon />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>

          {/* Pagination */}
          <Box display="flex" justifyContent="space-between" alignItems="center" sx={{ mt: 2 }}>
            <Typography variant="body2" color="text.secondary">
              Showing {((casePage - 1) * casePerPage) + 1} to {Math.min(casePage * casePerPage, caseTotalCount)} of {caseTotalCount} cases
            </Typography>
            <Box display="flex" gap={1} alignItems="center">
              <Button
                size="small"
                onClick={() => setCasePage(casePage - 1)}
                disabled={casePage === 1}
                variant="outlined"
              >
                Previous
              </Button>
              <Typography variant="body2" sx={{ mx: 2 }}>
                Page {casePage} of {caseTotalPages}
              </Typography>
              <Button
                size="small"
                onClick={() => setCasePage(casePage + 1)}
                disabled={casePage === caseTotalPages}
                variant="outlined"
              >
                Next
              </Button>
            </Box>
          </Box>
        </Box>
      )}

      {/* Case Details Dialog */}
      <Dialog
        open={caseDetailsDialog}
        onClose={() => setCaseDetailsDialog(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6">
              Case Details - #{selectedAnalysis?.id}
            </Typography>
            <IconButton onClick={() => setCaseDetailsDialog(false)}>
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
                  Case Information
                </Typography>
                
                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Patient:</Typography>
                  <Typography variant="body1">{selectedAnalysis.patient?.email || 'N/A'}</Typography>
                </Box>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" color="text.secondary">Date:</Typography>
                  <Typography variant="body1">
                    {new Date(selectedAnalysis.created_at).toLocaleString('en-US', {
                      year: 'numeric',
                      month: 'short',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </Typography>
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

                {selectedAnalysis.skin_type && (
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="text.secondary">Skin Type:</Typography>
                    <Typography variant="body1">{selectedAnalysis.skin_type}</Typography>
                  </Box>
                )}

                {selectedAnalysis.skin_tone && (
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="body2" color="text.secondary">Skin Tone:</Typography>
                    <Typography variant="body1">{selectedAnalysis.skin_tone}</Typography>
                  </Box>
                )}

                <Divider sx={{ my: 2 }} />

                <Typography variant="subtitle2" gutterBottom>
                  AI Analysis Summary:
                </Typography>
                <Typography variant="body2" sx={{ mb: 2 }}>
                  {selectedAnalysis.summary}
                </Typography>

                {/* Doctor Review Section */}
                {selectedAnalysis.doctor_review && (
                  <>
                    <Divider sx={{ my: 2 }} />
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                    <Typography variant="subtitle2" gutterBottom>
                      Doctor Review:
                    </Typography>
                      {selectedAnalysis.review_count > 1 && (
                        <Button
                          variant="outlined"
                          size="small"
                          startIcon={<HistoryIcon />}
                          onClick={() => setReviewHistoryDialog(true)}
                        >
                          View History ({selectedAnalysis.review_count} reviews)
                        </Button>
                      )}
                    </Box>
                    <Box sx={{ mb: 1 }}>
                      <Typography variant="body2" color="text.secondary">Reviewed by:</Typography>
                      <Typography variant="body2">{selectedAnalysis.doctor_review.doctor_name}</Typography>
                    </Box>
                    <Box sx={{ mb: 1 }}>
                      <Typography variant="body2" color="text.secondary">Status:</Typography>
                      <Chip
                        size="small"
                        label={selectedAnalysis.doctor_review.verification_status}
                        color={selectedAnalysis.doctor_review.verification_status === 'correct' ? 'success' : 'warning'}
                      />
                    </Box>
                    <Box sx={{ mb: 1 }}>
                      <Typography variant="body2" color="text.secondary">Priority:</Typography>
                      <Chip
                        size="small"
                        label={selectedAnalysis.doctor_review.priority_level}
                        color={selectedAnalysis.doctor_review.priority_level === 'urgent' ? 'error' : 'info'}
                      />
                    </Box>
                    {selectedAnalysis.doctor_review.comment && (
                      <Box sx={{ mb: 1 }}>
                        <Typography variant="body2" color="text.secondary">Comments:</Typography>
                        <Typography variant="body2">{selectedAnalysis.doctor_review.comment}</Typography>
                      </Box>
                    )}
                    {selectedAnalysis.doctor_review.tags && selectedAnalysis.doctor_review.tags.length > 0 && (
                      <Box sx={{ mb: 1 }}>
                        <Typography variant="body2" color="text.secondary">Tags:</Typography>
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}>
                          {selectedAnalysis.doctor_review.tags.map((tag, index) => (
                            <Chip key={index} size="small" label={tag} variant="outlined" />
                          ))}
                        </Box>
                      </Box>
                    )}
                  </>
                )}
              </Grid>

              {/* Conditions Details */}
              {selectedAnalysis.conditions && selectedAnalysis.conditions.length > 0 && (
                <Grid item xs={12}>
                  <Divider sx={{ my: 2 }} />
                  <Typography variant="subtitle1" gutterBottom fontWeight="bold">
                    Detected Conditions
                  </Typography>
                  <Grid container spacing={2}>
                    {selectedAnalysis.conditions.map((condition, index) => (
                      <Grid item xs={12} md={6} key={index}>
                        <Paper sx={{ p: 2 }}>
                          <Typography variant="subtitle2" gutterBottom>
                            {condition.name || `Condition ${index + 1}`}
                          </Typography>
                          {condition.confidence && (
                            <Typography variant="body2" color="text.secondary">
                              Confidence: {(condition.confidence * 100).toFixed(1)}%
                            </Typography>
                          )}
                          {condition.description && (
                            <Typography variant="body2" sx={{ mt: 1 }}>
                              {condition.description}
                            </Typography>
                          )}
                        </Paper>
                      </Grid>
                    ))}
                  </Grid>
                </Grid>
              )}
            </Grid>
          )}
        </DialogContent>

        <DialogActions>
          <Button onClick={() => setCaseDetailsDialog(false)} variant="outlined">
            Close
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
                            color={review.priority_level === 'urgent' ? 'error' : 'info'}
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

      {/* Password Update Dialog */}
      <Dialog open={passwordDialog} onClose={() => setPasswordDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">Update Password</Typography>
            <IconButton onClick={() => setPasswordDialog(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          <Box sx={{ mt: 2 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Update password for: <strong>{selectedDoctorForPassword?.first_name} {selectedDoctorForPassword?.last_name}</strong>
              <br />
              Email: <strong>{selectedDoctorForPassword?.email}</strong>
            </Typography>
            <TextField
              fullWidth
              label="New Password"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              helperText="Minimum 8 characters required"
              error={newPassword.length > 0 && newPassword.length < 8}
              sx={{ mt: 1 }}
            />
          </Box>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setPasswordDialog(false)} disabled={updatingPassword}>
            Cancel
          </Button>
          <Button
            onClick={handleUpdatePassword}
            variant="contained"
            disabled={updatingPassword || !newPassword || newPassword.length < 8}
            startIcon={updatingPassword ? <CircularProgress size={20} /> : <VpnKeyIcon />}
          >
            {updatingPassword ? 'Updating...' : 'Update Password'}
          </Button>
        </DialogActions>
      </Dialog>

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
    </Container>
  );
};

export default AdminDashboard; 