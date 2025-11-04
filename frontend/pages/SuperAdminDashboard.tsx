import React, { useState, useEffect } from 'react';
import {
  Box,
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  Button,
  Alert,
  CircularProgress,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  IconButton,
  Tooltip,
  useTheme,
  alpha,
  Tabs,
  Tab,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  Switch,
  FormControlLabel,
  LinearProgress,
  Badge,
  FormControl,
  InputLabel,
  Select,
  MenuItem
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Star as CrownIcon,
  People as PeopleIcon,
  Security as SecurityIcon,
  Computer as ComputerIcon,
  Person as PersonIcon,
  Analytics as AnalyticsIcon,
  Storage as StorageIcon,
  Memory as MemoryIcon,
  Speed as SpeedIcon,
  Settings as SettingsIcon,
  Refresh as RefreshIcon,
  Delete as DeleteIcon,
  CleaningServices as CleaningServicesIcon,
  GetApp as DownloadIcon,
  Visibility as ViewIcon,
  Description as FileIcon,
  Schedule as ScheduleIcon,
  FilePresent as FilePresentIcon,
  AdminPanelSettings as AdminIcon,
  LocalHospital as DoctorIcon,
  Person as UserIcon,
  SupervisedUserCircle as SuperAdminIcon,
  Warning as WarningIcon,
  MedicalServices as MedicalServicesIcon,
  Visibility as VisibilityIcon,
  CheckBox as CheckBoxIcon,
  CheckBoxOutlineBlank as CheckBoxOutlineBlankIcon,
  Search as SearchIcon,
  FilterList as FilterListIcon,
  Close as CloseIcon,
  Image as ImageIcon,
  PersonAdd as PersonAddIcon,
  History as HistoryIcon,
  VpnKey as VpnKeyIcon,
  Edit as EditIcon
} from '@mui/icons-material';
import apiService from '../services/api';

interface User {
  id: number;
  email: string;
  first_name?: string;
  last_name?: string;
  role: string;
  is_active: boolean;
  created_at: string;
  last_login?: string;
  specialization?: string;
  can_access_all_analyses?: boolean;
}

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

interface SystemInfo {
  database_stats: {
    total_users: number;
    super_admins: number;
    admins: number;
    doctors: number;
    regular_users: number;
    active_users: number;
    total_analyses: number;
    today_analyses: number;
  };
  system_metrics: {
    cpu_percent: number;
    memory_percent: number;
    disk_percent: number;
    memory_total: number;
    memory_used: number;
    disk_total: number;
    disk_used: number;
  };
  system_info: {
    platform: string;
    python_version: string;
    server_time: string;
  };
}

const SuperAdminDashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [users, setUsers] = useState<User[]>([]);
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [memoryStatus, setMemoryStatus] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  
  // User management states
  const [searchTerm, setSearchTerm] = useState('');
  const [roleFilter, setRoleFilter] = useState('all');
  const [activeOnly, setActiveOnly] = useState(false);
  const [selectedUsers, setSelectedUsers] = useState<number[]>([]);
  
  // Dialog states
  const [editRoleDialog, setEditRoleDialog] = useState(false);
  const [deleteUserDialog, setDeleteUserDialog] = useState(false);
  const [bulkActionDialog, setBulkActionDialog] = useState(false);
  const [cleanupDialog, setCleanupDialog] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [newRole, setNewRole] = useState('');
  const [bulkAction, setBulkAction] = useState<'activate' | 'deactivate' | 'delete' | 'change_role'>('activate');
  const [bulkNewRole, setBulkNewRole] = useState('');
  
  // Case management states
  const [cases, setCases] = useState<Case[]>([]);
  const [selectedCases, setSelectedCases] = useState<number[]>([]);
  const [casePage, setCasePage] = useState(1);
  const [casePerPage, setCasePerPage] = useState(50);
  const [caseTotalCount, setCaseTotalCount] = useState(0);
  const [caseTotalPages, setCaseTotalPages] = useState(1);
  const [caseSearchTerm, setCaseSearchTerm] = useState('');
  const [caseDateFilter, setCaseDateFilter] = useState('all');
  const [caseConditionFilter, setCaseConditionFilter] = useState('');
  const [caseUserFilter, setCaseUserFilter] = useState('');
  const [reviewedOnly, setReviewedOnly] = useState(false);
  const [deleteCaseDialog, setDeleteCaseDialog] = useState(false);
  const [bulkDeleteDialog, setBulkDeleteDialog] = useState(false);
  const [selectedCase, setSelectedCase] = useState<Case | null>(null);

  // Case details states
  const [selectedAnalysis, setSelectedAnalysis] = useState<FullAnalysisData | null>(null);
  const [caseDetailsDialog, setCaseDetailsDialog] = useState(false);

  // Doctor management states
  const [doctors, setDoctors] = useState<any[]>([]);
  const [selectedDoctors, setSelectedDoctors] = useState<number[]>([]);
  const [doctorSearchTerm, setDoctorSearchTerm] = useState('');
  const [doctorActiveOnly, setDoctorActiveOnly] = useState(false);
  const [bulkDoctorPermissionDialog, setBulkDoctorPermissionDialog] = useState(false);
  const [bulkDoctorPermission, setBulkDoctorPermission] = useState(false);
  
  // Doctor creation states
  const [openCreateDoctorDialog, setOpenCreateDoctorDialog] = useState(false);
  const [doctorFormData, setDoctorFormData] = useState<DoctorFormData>({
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
  const [submittingDoctor, setSubmittingDoctor] = useState(false);

  // Password management states for doctors
  const [passwordDialog, setPasswordDialog] = useState(false);
  const [selectedDoctorForPassword, setSelectedDoctorForPassword] = useState<any>(null);
  const [newPassword, setNewPassword] = useState('');
  const [updatingPassword, setUpdatingPassword] = useState(false);

  // Analytics states
  const [analytics, setAnalytics] = useState<any>(null);
  const [analyticsDays, setAnalyticsDays] = useState(30);

  // Health check states
  const [healthCheckResults, setHealthCheckResults] = useState<any>(null);
  const [healthCheckDialog, setHealthCheckDialog] = useState(false);
  
  // Review history states
  const [reviewHistoryDialog, setReviewHistoryDialog] = useState(false);

  const roleColors = {
    super_admin: { color: '#ff6b35', icon: <SuperAdminIcon /> },
    admin: { color: '#e74c3c', icon: <AdminIcon /> },
    doctor: { color: '#3498db', icon: <DoctorIcon /> },
    user: { color: '#95a5a6', icon: <UserIcon /> }
  };

  useEffect(() => {
    fetchUsers();
    fetchSystemInfo();
    fetchMemoryStatus();
    fetchAnalytics();
    if (tabValue === 2) { // Doctor Management tab
      fetchDoctors();
    } else if (tabValue === 3) { // Case Management tab
      fetchCases();
    }
  }, [searchTerm, roleFilter, activeOnly, tabValue, casePage, casePerPage, caseSearchTerm, caseDateFilter, caseConditionFilter, caseUserFilter, reviewedOnly, doctorSearchTerm, doctorActiveOnly, analyticsDays]);

  const fetchUsers = async () => {
    setLoading(true);
    try {
              const response = await apiService.getAllUsers({
        search: searchTerm || undefined,
        role_filter: roleFilter === 'all' ? undefined : roleFilter,
        active_only: activeOnly,
        limit: 100
      });
      
      if (response.success && response.data) {
        setUsers(response.data.users || []);
      } else {
        setError(response.error || 'Failed to fetch users');
      }
    } catch (err) {
      setError('Error fetching users');
    } finally {
      setLoading(false);
    }
  };

  const fetchSystemInfo = async () => {
    try {
      const response = await apiService.getSystemInfo();
      if (response.success && response.data) {
        setSystemInfo(response.data);
      }
    } catch (err) {
      console.error('Error fetching system info:', err);
    }
  };

  const fetchMemoryStatus = async () => {
    try {
      const response = await apiService.getMemoryStatus();
      if (response.success && response.data) {
        setMemoryStatus(response.data);
      } else {
        console.error('Failed to fetch memory status:', response.error);
      }
    } catch (err) {
      console.error('Error fetching memory status:', err);
    }
  };

  const fetchAnalytics = async () => {
    try {
      const response = await apiService.getAdvancedAnalytics(analyticsDays);
      if (response.success && response.data) {
        setAnalytics(response.data);
      } else {
        console.error('Failed to fetch analytics:', response.error);
      }
    } catch (err) {
      console.error('Error fetching analytics:', err);
    }
  };

  const fetchCases = async () => {
    setLoading(true);
    try {
      const response = await apiService.getAllCases({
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

  const fetchDoctors = async () => {
    setLoading(true);
    try {
      const response = await apiService.listDoctors({
        search: doctorSearchTerm || undefined,
        active_only: doctorActiveOnly
      });
      
      if (response.success && response.data) {
        setDoctors(response.data || []);
      } else {
        setError(response.error || 'Failed to fetch doctors');
      }
    } catch (err) {
      setError('Error fetching doctors');
    } finally {
      setLoading(false);
    }
  };

  const handleChangeRole = async () => {
    if (!selectedUser || !newRole) return;
    
    setLoading(true);
    try {
      const response = await apiService.changeUserRole(selectedUser.id, newRole);
      if (response.success) {
        setSuccess(`Successfully changed ${selectedUser.email} role to ${newRole}`);
        fetchUsers();
        setEditRoleDialog(false);
      } else {
        setError(response.error || 'Failed to change role');
      }
    } catch (err) {
      setError('Error changing user role');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteUser = async () => {
    if (!selectedUser) return;
    
    setLoading(true);
    try {
      const response = await apiService.deleteUserPermanently(selectedUser.id);
      if (response.success) {
        setSuccess(`Successfully deleted user ${selectedUser.email}`);
        fetchUsers();
        setDeleteUserDialog(false);
      } else {
        setError(response.error || 'Failed to delete user');
      }
    } catch (err) {
      setError('Error deleting user');
    } finally {
      setLoading(false);
    }
  };

  // Database cleanup function
  const handleDatabaseCleanup = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Find users with test/demo patterns
      const testUsers = users.filter(user => 
        user.email.toLowerCase().includes('doctor') ||
        user.email === 'admin@example.com' ||
        user.email.toLowerCase().includes('test') ||
        user.email.toLowerCase().includes('demo')
      );
      
      if (testUsers.length === 0) {
        setSuccess('No test/demo users found to clean up.');
        setCleanupDialog(false);
        return;
      }
      
      let deletedCount = 0;
      let errors = [];
      
      // Delete each test user
      for (const user of testUsers) {
        try {
          const response = await apiService.deleteUserPermanently(user.id);
          if (response.success) {
            deletedCount++;
          } else {
            errors.push(`Failed to delete ${user.email}: ${response.error}`);
          }
        } catch (err) {
          errors.push(`Error deleting ${user.email}: ${err}`);
        }
      }
      
      // Show results
      if (deletedCount > 0) {
        setSuccess(`🧹 Database cleanup completed! Deleted ${deletedCount} test/demo users.`);
        fetchUsers(); // Refresh the user list
      }
      
      if (errors.length > 0) {
        setError(`Some deletions failed: ${errors.join(', ')}`);
      }
      
      setCleanupDialog(false);
      
    } catch (err) {
      setError(`Database cleanup failed: ${err}`);
    } finally {
      setLoading(false);
    }
  };

  const handleUserSelection = (userId: number) => {
    setSelectedUsers(prev => 
      prev.includes(userId) 
        ? prev.filter(id => id !== userId)
        : [...prev, userId]
    );
  };

  const handleSelectAllUsers = () => {
    if (selectedUsers.length === users.length) {
      setSelectedUsers([]);
    } else {
      setSelectedUsers(users.map(u => u.id));
    }
  };

  const handleBulkAction = async () => {
    if (selectedUsers.length === 0) return;
    
    setLoading(true);
    try {
      const response = await apiService.bulkUserActions(
        bulkAction, 
        selectedUsers, 
        bulkAction === 'change_role' ? bulkNewRole : undefined
      );
      
      if (response.success) {
        const actionText = {
          activate: 'activated',
          deactivate: 'deactivated', 
          delete: 'deleted',
          change_role: `changed role to ${bulkNewRole}`
        }[bulkAction];
        
        setSuccess(`Successfully ${actionText} ${selectedUsers.length} users`);
        fetchUsers();
        setBulkActionDialog(false);
        setSelectedUsers([]);
        setBulkNewRole('');
      } else {
        setError(response.error || `Failed to ${bulkAction} users`);
      }
    } catch (err) {
      setError(`Error performing bulk ${bulkAction}`);
    } finally {
      setLoading(false);
    }
  };

  // Doctor management handlers
  const handleDoctorSelection = (doctorId: number) => {
    setSelectedDoctors(prev => 
      prev.includes(doctorId) 
        ? prev.filter(id => id !== doctorId)
        : [...prev, doctorId]
    );
  };

  const handleSelectAllDoctors = () => {
    if (selectedDoctors.length === doctors.length) {
      setSelectedDoctors([]);
    } else {
      setSelectedDoctors(doctors.map(d => d.id));
    }
  };

  const handleBulkDoctorPermissions = async () => {
    if (selectedDoctors.length === 0) return;
    
    setLoading(true);
    try {
      const operations = selectedDoctors.map(doctorId => ({
        doctor_id: doctorId,
        can_access_all_analyses: bulkDoctorPermission
      }));

      const response = await apiService.bulkUpdateDoctorPermissions(operations);
      
      if (response.success) {
        setSuccess(`Successfully updated permissions for ${selectedDoctors.length} doctors`);
        fetchDoctors();
        setBulkDoctorPermissionDialog(false);
        setSelectedDoctors([]);
      } else {
        setError(response.error || 'Failed to update doctor permissions');
      }
    } catch (err) {
      setError('Error updating doctor permissions');
    } finally {
      setLoading(false);
    }
  };

  // Doctor creation and password management handlers
  const handleCreateDoctor = async () => {
    try {
      setSubmittingDoctor(true);
      setError(null);
      
      const response = await apiService.createDoctorWithPassword(doctorFormData);
      
      if (response.success) {
        setOpenCreateDoctorDialog(false);
        resetDoctorForm();
        fetchDoctors();
        setSuccess(`Doctor ${doctorFormData.first_name} ${doctorFormData.last_name} created successfully`);
      } else {
        setError(response.error || 'Failed to create doctor');
      }
    } catch (err) {
      setError('An error occurred while creating doctor');
      console.error('Error creating doctor:', err);
    } finally {
      setSubmittingDoctor(false);
    }
  };

  const resetDoctorForm = () => {
    setDoctorFormData({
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

  const handleUpdateDoctorPassword = async () => {
    if (!selectedDoctorForPassword || !newPassword || newPassword.length < 8) return;
    
    try {
      setUpdatingPassword(true);
      setError(null);
      
      const response = await apiService.updateUserPassword(selectedDoctorForPassword.id, newPassword);
      
      if (response.success) {
        setPasswordDialog(false);
        setNewPassword('');
        setSelectedDoctorForPassword(null);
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

  const openPasswordDialog = (doctor: any) => {
    setSelectedDoctorForPassword(doctor);
    setNewPassword('');
    setPasswordDialog(true);
  };

  // System maintenance handler
  const handleSystemMaintenance = async (action: 'clear_cache' | 'cleanup_logs' | 'optimize_db' | 'backup_db' | 'health_check') => {
    // Health check doesn't need confirmation
    if (action !== 'health_check') {
      if (!window.confirm(`Are you sure you want to ${action.replace('_', ' ')}? This operation cannot be undone.`)) {
        return;
      }
    }

    setLoading(true);
    try {
      const response = await apiService.performSystemMaintenance(action);
      
      if (response.success) {
        if (action === 'health_check') {
          // Special handling for health check - show detailed results
          setHealthCheckResults(response.data.result);
          setHealthCheckDialog(true);
          setSuccess('System health check completed');
        } else {
          const actionText = {
            clear_cache: 'cleared cache',
            cleanup_logs: 'cleaned up logs',
            optimize_db: 'optimized database',
            backup_db: 'created database backup'
          }[action];
          
          // Show detailed results for log cleanup
          if (action === 'cleanup_logs' && response.data.result.files_cleaned > 0) {
            setSuccess(`Successfully ${actionText}: ${response.data.result.files_cleaned} files removed, ${response.data.result.total_size_cleaned_mb} MB freed`);
          } else {
            setSuccess(`Successfully ${actionText}`);
          }
        }
        fetchSystemInfo(); // Refresh system info
      } else {
        setError(response.error || `Failed to ${action.replace('_', ' ')}`);
      }
    } catch (err) {
      setError(`Error performing ${action.replace('_', ' ')}`);
    } finally {
      setLoading(false);
    }
  };

  // Case management handlers
  const handleDeleteCase = async () => {
    if (!selectedCase) return;
    
    setLoading(true);
    try {
      const response = await apiService.deleteCase(selectedCase.id);
      if (response.success) {
        setSuccess(`Successfully deleted case ${selectedCase.id}`);
        fetchCases();
        setDeleteCaseDialog(false);
        setSelectedCase(null);
      } else {
        setError(response.error || 'Failed to delete case');
      }
    } catch (err) {
      setError('Error deleting case');
    } finally {
      setLoading(false);
    }
  };

  const handleBulkDeleteCases = async () => {
    if (selectedCases.length === 0) return;
    
    setLoading(true);
    try {
      const response = await apiService.bulkDeleteCases(selectedCases);
      if (response.success) {
        setSuccess(`Successfully deleted ${selectedCases.length} cases`);
        fetchCases();
        setBulkDeleteDialog(false);
        setSelectedCases([]);
      } else {
        setError(response.error || 'Failed to delete cases');
      }
    } catch (err) {
      setError('Error deleting cases');
    } finally {
      setLoading(false);
    }
  };

  const handleCaseSelection = (caseId: number) => {
    setSelectedCases(prev => 
      prev.includes(caseId) 
        ? prev.filter(id => id !== caseId)
        : [...prev, caseId]
    );
  };

  const handleSelectAllCases = () => {
    if (selectedCases.length === cases.length) {
      setSelectedCases([]);
    } else {
      setSelectedCases(cases.map(c => c.id));
    }
  };

  const handleViewCaseDetails = async (caseId: number) => {
    try {
      setLoading(true);
      const response = await apiService.getFullAnalysisDetails(caseId);
      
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

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const StatCard: React.FC<{ title: string; value: string | number; icon: React.ReactNode; color: string }> = 
    ({ title, value, icon, color }) => (
    <Card sx={{ height: '100%', background: `linear-gradient(135deg, ${color}20 0%, ${color}05 100%)` }}>
      <CardContent>
        <Box display="flex" alignItems="center" justifyContent="space-between">
          <Box>
            <Typography variant="h4" fontWeight="bold" color={color}>
              {value}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {title}
            </Typography>
          </Box>
          <Box sx={{ color: color, fontSize: '2rem' }}>
            {icon}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
      {/* Header */}
      <Box display="flex" alignItems="center" mb={4}>
        <CrownIcon sx={{ fontSize: 40, color: '#ff6b35', mr: 2 }} />
        <Typography variant="h3" fontWeight="bold" color="#ff6b35">
          Big Daddy Super Admin Dashboard
        </Typography>
      </Box>

      {/* Alerts */}
      {error && (
        <Alert severity="error" onClose={() => setError(null)} sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      {success && (
        <Alert severity="success" onClose={() => setSuccess(null)} sx={{ mb: 2 }}>
          {success}
        </Alert>
      )}

      {/* Navigation Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
        <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
          <Tab icon={<ComputerIcon />} label="System Overview" />
          <Tab icon={<PeopleIcon />} label="User Management" />
          <Tab icon={<MedicalServicesIcon />} label="Doctor Management" />
                      <Tab icon={<DoctorIcon />} label="Case Management" />
          <Tab icon={<SecurityIcon />} label="Security & Logs" />
        </Tabs>
      </Box>

      {loading && <LinearProgress sx={{ mb: 2 }} />}

      {/* Tab Content */}
      {tabValue === 0 && systemInfo && (
        <Grid container spacing={3}>
          {/* Analytics Controls */}
          <Grid item xs={12}>
            <Card sx={{ mb: 3 }}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="h6">Advanced Analytics Dashboard</Typography>
                  <Box display="flex" gap={2} alignItems="center">
                    <Typography variant="body2">Time Period:</Typography>
                    <FormControl size="small">
                      <Select
                        value={analyticsDays}
                        onChange={(e) => setAnalyticsDays(Number(e.target.value))}
                      >
                        <MenuItem value={7}>Last 7 days</MenuItem>
                        <MenuItem value={30}>Last 30 days</MenuItem>
                        <MenuItem value={90}>Last 90 days</MenuItem>
                        <MenuItem value={365}>Last year</MenuItem>
                      </Select>
                    </FormControl>
                    <Button
                      variant="outlined"
                      size="small"
                      startIcon={<RefreshIcon />}
                      onClick={fetchAnalytics}
                    >
                      Refresh
                    </Button>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          </Grid>

          {/* Database Stats */}
          <Grid item xs={12} md={3}>
            <StatCard
              title="Total Users"
              value={systemInfo.database_stats.total_users}
              icon={<PeopleIcon />}
              color="#3498db"
            />
          </Grid>
          <Grid item xs={12} md={3}>
            <StatCard
              title="Super Admins"
              value={systemInfo.database_stats.super_admins}
              icon={<SuperAdminIcon />}
              color="#ff6b35"
            />
          </Grid>
          <Grid item xs={12} md={3}>
            <StatCard
              title="Total Analyses"
              value={systemInfo.database_stats.total_analyses}
              icon={<DoctorIcon />}
              color="#27ae60"
            />
          </Grid>
          <Grid item xs={12} md={3}>
            <StatCard
              title="Today's Analyses"
              value={systemInfo.database_stats.today_analyses}
              icon={<ComputerIcon />}
              color="#f39c12"
            />
          </Grid>

          {/* System Metrics */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  System Resources
                </Typography>
                <Box mb={2}>
                  <Typography variant="body2">
                    CPU Usage: {systemInfo.system_metrics.cpu_percent.toFixed(1)}%
                  </Typography>
                  <LinearProgress
                    variant="determinate"
                    value={systemInfo.system_metrics.cpu_percent}
                    sx={{ mt: 1 }}
                  />
                </Box>
                <Box mb={2}>
                  <Typography variant="body2">
                    Memory: {formatBytes(systemInfo.system_metrics.memory_used)} / {formatBytes(systemInfo.system_metrics.memory_total)} 
                    ({systemInfo.system_metrics.memory_percent.toFixed(1)}%)
                  </Typography>
                  <LinearProgress
                    variant="determinate"
                    value={systemInfo.system_metrics.memory_percent}
                    sx={{ mt: 1 }}
                  />
                </Box>
                <Box>
                  <Typography variant="body2">
                    Disk: {formatBytes(systemInfo.system_metrics.disk_used)} / {formatBytes(systemInfo.system_metrics.disk_total)} 
                    ({systemInfo.system_metrics.disk_percent.toFixed(1)}%)
                  </Typography>
                  <LinearProgress
                    variant="determinate"
                    value={systemInfo.system_metrics.disk_percent}
                    sx={{ mt: 1 }}
                  />
                </Box>
              </CardContent>
            </Card>
          </Grid>

          {/* Memory Monitoring - Big Daddy Special */}
          <Grid item xs={12} md={6}>
            <Card sx={{ border: '2px solid #ff6b35' }}>
              <CardContent>
                <Box display="flex" alignItems="center" mb={2}>
                  <WarningIcon sx={{ color: '#ff6b35', mr: 1 }} />
                  <Typography variant="h6" color="#ff6b35" fontWeight="bold">
                    🧠 GPU Memory Status
                  </Typography>
                  <Button
                    size="small"
                    startIcon={<RefreshIcon />}
                    onClick={fetchMemoryStatus}
                    sx={{ ml: 'auto' }}
                  >
                    Refresh
                  </Button>
                </Box>
                
                {memoryStatus ? (
                  <Box>
                    {/* Memory Status Indicator */}
                    <Box mb={2}>
                      <Chip
                        label={memoryStatus.status || 'Unknown'}
                        color={
                          memoryStatus.status === 'Healthy' ? 'success' :
                          memoryStatus.status === 'Warning' ? 'warning' : 'error'
                        }
                        sx={{ fontWeight: 'bold' }}
                      />
                    </Box>

                    {/* GPU Memory */}
                    {memoryStatus.gpu_allocated_gb !== undefined && (
                      <Box mb={2}>
                        <Typography variant="body2">
                          GPU Memory: {memoryStatus.gpu_allocated_gb?.toFixed(2)}GB / {memoryStatus.gpu_max_allocated_gb?.toFixed(2)}GB
                        </Typography>
                        <LinearProgress
                          variant="determinate"
                          value={Math.min(100, (memoryStatus.gpu_allocated_gb / (memoryStatus.gpu_max_allocated_gb || 16)) * 100)}
                          color={memoryStatus.gpu_allocated_gb > 8 ? 'error' : 'primary'}
                          sx={{ mt: 1 }}
                        />
                      </Box>
                    )}

                    {/* System Memory */}
                    <Box mb={2}>
                      <Typography variant="body2">
                        System Memory: {memoryStatus.system_memory_percent?.toFixed(1)}%
                      </Typography>
                      <LinearProgress
                        variant="determinate"
                        value={memoryStatus.system_memory_percent || 0}
                        color={memoryStatus.system_memory_percent > 85 ? 'error' : 'primary'}
                        sx={{ mt: 1 }}
                      />
                    </Box>

                    {/* CPU */}
                    <Box mb={2}>
                      <Typography variant="body2">
                        CPU Usage: {memoryStatus.cpu_percent?.toFixed(1)}%
                      </Typography>
                      <LinearProgress
                        variant="determinate"
                        value={memoryStatus.cpu_percent || 0}
                        color={memoryStatus.cpu_percent > 80 ? 'error' : 'primary'}
                        sx={{ mt: 1 }}
                      />
                    </Box>

                    {/* Memory Pressure Warnings */}
                    {memoryStatus.memory_pressure && memoryStatus.memory_pressure.length > 0 && memoryStatus.memory_pressure[0] !== 'Normal' && (
                      <Box mt={2}>
                        <Typography variant="body2" color="error" fontWeight="bold">
                          ⚠️ Memory Pressure Detected:
                        </Typography>
                        {memoryStatus.memory_pressure.map((issue: string, index: number) => (
                          <Typography key={index} variant="caption" display="block" color="error">
                            • {issue}
                          </Typography>
                        ))}
                      </Box>
                    )}

                    {/* Model Status */}
                    <Box mt={2}>
                      <Typography variant="body2">
                        AI Model: {memoryStatus.model_loaded ? '✅ Loaded' : '❌ Not Loaded'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Last updated: {new Date(memoryStatus.timestamp).toLocaleTimeString()}
                      </Typography>
                    </Box>
                  </Box>
                ) : (
                  <Box textAlign="center" py={2}>
                    <Typography variant="body2" color="text.secondary">
                      Loading memory status...
                    </Typography>
                  </Box>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Role Distribution */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  User Role Distribution
                </Typography>
                <Grid container spacing={2}>
                  <Grid item xs={6}>
                    <Box display="flex" alignItems="center" mb={1}>
                      <SuperAdminIcon sx={{ color: '#ff6b35', mr: 1 }} />
                      <Typography variant="body2">
                        Super Admins: {systemInfo.database_stats.super_admins}
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={6}>
                    <Box display="flex" alignItems="center" mb={1}>
                      <AdminIcon sx={{ color: '#e74c3c', mr: 1 }} />
                      <Typography variant="body2">
                        Admins: {systemInfo.database_stats.admins}
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={6}>
                    <Box display="flex" alignItems="center" mb={1}>
                      <DoctorIcon sx={{ color: '#3498db', mr: 1 }} />
                      <Typography variant="body2">
                        Doctors: {systemInfo.database_stats.doctors}
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={6}>
                    <Box display="flex" alignItems="center" mb={1}>
                      <UserIcon sx={{ color: '#95a5a6', mr: 1 }} />
                      <Typography variant="body2">
                        Users: {systemInfo.database_stats.regular_users}
                      </Typography>
                    </Box>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>

          {/* Advanced Analytics Section */}
          {analytics && (
            <>
              {/* Growth Metrics */}
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>User Growth</Typography>
                    <StatCard
                      title="New Users (Period)"
                      value={analytics.user_analytics?.new_users || 0}
                      icon={<PersonAddIcon />}
                      color="#27ae60"
                    />
                    <Box mt={2}>
                      <Typography variant="body2" color="text.secondary">
                        Growth Rate: {analytics.user_analytics?.growth_rate || 0}%
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Activity Rate: {analytics.user_analytics?.activity_rate || 0}%
                      </Typography>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              {/* Analysis Trends */}
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>Analysis Trends</Typography>
                    <StatCard
                      title="Analyses (Period)"
                      value={analytics.analysis_analytics?.period_analyses || 0}
                      icon={<ImageIcon />}
                      color="#9b59b6"
                    />
                    <Box mt={2}>
                      <Typography variant="body2" color="text.secondary">
                        Daily Average: {analytics.analysis_analytics?.daily_average || 0}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Peak Day: {analytics.analysis_analytics?.peak_day || 'N/A'}
                      </Typography>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              {/* Doctor Performance */}
              <Grid item xs={12} md={4}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>Doctor Performance</Typography>
                    <StatCard
                      title="Reviews Completed"
                      value={analytics.review_analytics?.total_reviews || 0}
                      icon={<MedicalServicesIcon />}
                      color="#e67e22"
                    />
                    <Box mt={2}>
                      <Typography variant="body2" color="text.secondary">
                        Avg Review Time: {analytics.review_analytics?.avg_review_time || 0}h
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Top Reviewer: {analytics.review_analytics?.top_reviewer || 'N/A'}
                      </Typography>
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              {/* System Performance Chart */}
              <Grid item xs={12}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>System Performance Trends</Typography>
                    <Grid container spacing={3}>
                      <Grid item xs={12} md={4}>
                        <Box>
                          <Typography variant="body2" gutterBottom>
                            Average CPU Usage: {analytics.system_performance?.avg_cpu || 0}%
                          </Typography>
                          <LinearProgress
                            variant="determinate"
                            value={analytics.system_performance?.avg_cpu || 0}
                            color={analytics.system_performance?.avg_cpu > 80 ? 'error' : analytics.system_performance?.avg_cpu > 60 ? 'warning' : 'success'}
                          />
                        </Box>
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <Box>
                          <Typography variant="body2" gutterBottom>
                            Average Memory Usage: {analytics.system_performance?.avg_memory || 0}%
                          </Typography>
                          <LinearProgress
                            variant="determinate"
                            value={analytics.system_performance?.avg_memory || 0}
                            color={analytics.system_performance?.avg_memory > 80 ? 'error' : analytics.system_performance?.avg_memory > 60 ? 'warning' : 'success'}
                          />
                        </Box>
                      </Grid>
                      <Grid item xs={12} md={4}>
                        <Box>
                          <Typography variant="body2" gutterBottom>
                            Average Response Time: {analytics.system_performance?.avg_response_time || 0}ms
                          </Typography>
                          <Chip
                            label={analytics.system_performance?.avg_response_time < 200 ? 'Excellent' : 
                                  analytics.system_performance?.avg_response_time < 500 ? 'Good' : 
                                  analytics.system_performance?.avg_response_time < 1000 ? 'Fair' : 'Poor'}
                            color={analytics.system_performance?.avg_response_time < 200 ? 'success' : 
                                  analytics.system_performance?.avg_response_time < 500 ? 'primary' : 
                                  analytics.system_performance?.avg_response_time < 1000 ? 'warning' : 'error'}
                            size="small"
                          />
                        </Box>
                      </Grid>
                    </Grid>
                  </CardContent>
                </Card>
              </Grid>
            </>
          )}
        </Grid>
      )}

      {/* User Management Tab */}
      {tabValue === 1 && (
        <Box>
          {/* Database Cleanup Section */}
          <Card sx={{ mb: 3, border: '2px solid #ff6b35' }}>
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <WarningIcon sx={{ color: '#ff6b35', mr: 1 }} />
                <Typography variant="h6" color="#ff6b35" fontWeight="bold">
                  🧹 Database Cleanup Tools
                </Typography>
              </Box>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Advanced database cleanup operations. Use with caution!
              </Typography>
              <Grid container spacing={2}>
                <Grid item xs={12} md={6}>
                  <Button
                    variant="contained"
                    color="warning"
                    startIcon={<DeleteIcon />}
                    onClick={() => setCleanupDialog(true)}
                    sx={{ 
                      bgcolor: '#ff6b35', 
                      '&:hover': { bgcolor: '#e55a2b' },
                      fontWeight: 'bold'
                    }}
                  >
                    Clean Test/Demo Users
                  </Button>
                  <Typography variant="caption" display="block" color="text.secondary" sx={{ mt: 1 }}>
                    Removes users with 'doctor', 'admin@example.com', 'test' in email
                  </Typography>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Filters */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    label="Search users..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </Grid>
                <Grid item xs={12} md={3}>
                  <FormControl fullWidth>
                    <InputLabel>Role Filter</InputLabel>
                    <Select
                      value={roleFilter}
                      onChange={(e) => setRoleFilter(e.target.value)}
                    >
                      <MenuItem value="all">All Roles</MenuItem>
                      <MenuItem value="super_admin">Super Admin</MenuItem>
                      <MenuItem value="admin">Admin</MenuItem>
                      <MenuItem value="doctor">Doctor</MenuItem>
                      <MenuItem value="user">User</MenuItem>
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} md={3}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={activeOnly}
                        onChange={(e) => setActiveOnly(e.target.checked)}
                      />
                    }
                    label="Active Only"
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <Button
                    fullWidth
                    variant="outlined"
                    startIcon={<RefreshIcon />}
                    onClick={fetchUsers}
                  >
                    Refresh
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Bulk Actions */}
          {selectedUsers.length > 0 && (
            <Card sx={{ mb: 3, bgcolor: 'primary.light', color: 'primary.contrastText' }}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="h6">
                    {selectedUsers.length} user{selectedUsers.length > 1 ? 's' : ''} selected
                  </Typography>
                  <Box display="flex" gap={2}>
                    <Button
                      variant="contained"
                      color="success"
                      onClick={() => {
                        setBulkAction('activate');
                        setBulkActionDialog(true);
                      }}
                    >
                      Activate
                    </Button>
                    <Button
                      variant="contained"
                      color="warning"
                      onClick={() => {
                        setBulkAction('deactivate');
                        setBulkActionDialog(true);
                      }}
                    >
                      Deactivate
                    </Button>
                    <Button
                      variant="contained"
                      color="info"
                      onClick={() => {
                        setBulkAction('change_role');
                        setBulkActionDialog(true);
                      }}
                    >
                      Change Role
                    </Button>
                    <Button
                      variant="contained"
                      color="error"
                      onClick={() => {
                        setBulkAction('delete');
                        setBulkActionDialog(true);
                      }}
                    >
                      Delete
                    </Button>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          )}

          {/* Users Table */}
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox">
                    <IconButton onClick={handleSelectAllUsers}>
                      {selectedUsers.length === users.length && users.length > 0 ? 
                        <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                      }
                    </IconButton>
                  </TableCell>
                  <TableCell>User</TableCell>
                  <TableCell>Role</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Last Login</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {users.map((user) => (
                  <TableRow key={user.id}>
                    <TableCell padding="checkbox">
                      <IconButton onClick={() => handleUserSelection(user.id)}>
                        {selectedUsers.includes(user.id) ? 
                          <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                        }
                      </IconButton>
                    </TableCell>
                    <TableCell>
                      <Box>
                        <Typography variant="body1" fontWeight="bold">
                          {user.first_name && user.last_name 
                            ? `${user.first_name} ${user.last_name}` 
                            : user.email}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          {user.email}
                        </Typography>
                        {user.specialization && (
                          <Typography variant="caption" color="text.secondary">
                            {user.specialization}
                          </Typography>
                        )}
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Chip
                        icon={roleColors[user.role as keyof typeof roleColors]?.icon}
                        label={user.role.replace('_', ' ').toUpperCase()}
                        size="small"
                        sx={{
                          color: roleColors[user.role as keyof typeof roleColors]?.color,
                          borderColor: roleColors[user.role as keyof typeof roleColors]?.color,
                        }}
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={user.is_active ? 'Active' : 'Inactive'}
                        size="small"
                        color={user.is_active ? 'success' : 'error'}
                      />
                    </TableCell>
                    <TableCell>
                      {user.last_login 
                        ? new Date(user.last_login).toLocaleDateString()
                        : 'Never'
                      }
                    </TableCell>
                    <TableCell>
                      <Tooltip title="Change Role">
                        <IconButton
                          onClick={() => {
                            setSelectedUser(user);
                            setNewRole(user.role);
                            setEditRoleDialog(true);
                          }}
                        >
                          <EditIcon />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete User (PERMANENT!)">
                        <IconButton
                          color="error"
                          onClick={() => {
                            setSelectedUser(user);
                            setDeleteUserDialog(true);
                          }}
                        >
                          <DeleteIcon />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}

      {/* Doctor Management Tab */}
      {tabValue === 2 && (
        <Box>
          {/* Doctor Filters */}
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    label="Search doctors..."
                    value={doctorSearchTerm}
                    onChange={(e) => setDoctorSearchTerm(e.target.value)}
                  />
                </Grid>
                <Grid item xs={12} md={3}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={doctorActiveOnly}
                        onChange={(e) => setDoctorActiveOnly(e.target.checked)}
                      />
                    }
                    label="Active Only"
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <Button
                    fullWidth
                    variant="outlined"
                    startIcon={<RefreshIcon />}
                    onClick={fetchDoctors}
                  >
                    Refresh
                  </Button>
                </Grid>
                <Grid item xs={12} md={2}>
                  <Button
                    fullWidth
                    variant="contained"
                    startIcon={<PersonAddIcon />}
                    onClick={() => setOpenCreateDoctorDialog(true)}
                    color="primary"
                  >
                    Add Doctor
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {/* Bulk Doctor Permission Actions */}
          {selectedDoctors.length > 0 && (
            <Card sx={{ mb: 3, bgcolor: 'secondary.light' }}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="h6">
                    {selectedDoctors.length} doctor{selectedDoctors.length > 1 ? 's' : ''} selected
                  </Typography>
                  <Box display="flex" gap={2}>
                    <Button
                      variant="contained"
                      color="success"
                      onClick={() => {
                        setBulkDoctorPermission(true);
                        setBulkDoctorPermissionDialog(true);
                      }}
                    >
                      Grant Full Access
                    </Button>
                    <Button
                      variant="contained"
                      color="warning"
                      onClick={() => {
                        setBulkDoctorPermission(false);
                        setBulkDoctorPermissionDialog(true);
                      }}
                    >
                      Restrict to Own Cases
                    </Button>
                  </Box>
                </Box>
              </CardContent>
            </Card>
          )}

          {/* Doctors Table */}
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox">
                    <IconButton onClick={handleSelectAllDoctors}>
                      {selectedDoctors.length === doctors.length && doctors.length > 0 ? 
                        <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                      }
                    </IconButton>
                  </TableCell>
                  <TableCell>Doctor</TableCell>
                  <TableCell>Email</TableCell>
                  <TableCell>Specialization</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Access Level</TableCell>
                  <TableCell>Last Login</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {doctors.map((doctor) => (
                  <TableRow key={doctor.id}>
                    <TableCell padding="checkbox">
                      <IconButton onClick={() => handleDoctorSelection(doctor.id)}>
                        {selectedDoctors.includes(doctor.id) ? 
                          <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                        }
                      </IconButton>
                    </TableCell>
                    <TableCell>
                      <Box>
                        <Typography variant="body1" fontWeight="bold">
                          {doctor.first_name && doctor.last_name 
                            ? `Dr. ${doctor.first_name} ${doctor.last_name}` 
                            : doctor.email}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          ID: {doctor.id}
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
                      <Chip
                        label={doctor.is_active ? 'Active' : 'Inactive'}
                        color={doctor.is_active ? 'success' : 'error'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={doctor.can_access_all_analyses ? 'Full Access' : 'Own Cases Only'}
                        color={doctor.can_access_all_analyses ? 'primary' : 'default'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {doctor.last_login ? new Date(doctor.last_login).toLocaleDateString() : 'Never'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Tooltip title="Update Password">
                        <IconButton
                          size="small"
                          onClick={() => openPasswordDialog(doctor)}
                          color="secondary"
                        >
                          <VpnKeyIcon />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}

      {/* Case Management Tab */}
      {tabValue === 3 && (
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

          {/* Case Management Actions */}
          {selectedCases.length > 0 && (
            <Card sx={{ mb: 3, bgcolor: 'warning.light' }}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="h6">
                    {selectedCases.length} case{selectedCases.length > 1 ? 's' : ''} selected
                  </Typography>
                  <Button
                    variant="contained"
                    color="error"
                    startIcon={<DeleteIcon />}
                    onClick={() => setBulkDeleteDialog(true)}
                  >
                    Delete Selected
                  </Button>
                </Box>
              </CardContent>
            </Card>
          )}

          {/* Cases Table */}
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell padding="checkbox">
                    <IconButton onClick={handleSelectAllCases}>
                      {selectedCases.length === cases.length && cases.length > 0 ? 
                        <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                      }
                    </IconButton>
                  </TableCell>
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
                    <TableCell padding="checkbox">
                      <IconButton onClick={() => handleCaseSelection(case_.id)}>
                        {selectedCases.includes(case_.id) ? 
                          <CheckBoxIcon /> : <CheckBoxOutlineBlankIcon />
                        }
                      </IconButton>
                    </TableCell>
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
                      <Tooltip title="Delete Case (PERMANENT!)">
                        <IconButton
                          color="error"
                          onClick={() => {
                            setSelectedCase(case_);
                            setDeleteCaseDialog(true);
                          }}
                        >
                          <DeleteIcon />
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

      {/* System Maintenance & Security Tab */}
      {tabValue === 4 && (
        <Grid container spacing={3}>
          {/* System Maintenance Tools */}
          <Grid item xs={12} md={6}>
        <Card>
          <CardContent>
            <Typography variant="h6" gutterBottom>
                  System Maintenance Tools
            </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                  Critical system operations. Use with caution!
                </Typography>
                
                <Grid container spacing={2}>
                  <Grid item xs={12} sm={6}>
                    <Button
                      fullWidth
                      variant="contained"
                      color="primary"
                      startIcon={<RefreshIcon />}
                      onClick={() => handleSystemMaintenance('clear_cache')}
                      sx={{ mb: 2 }}
                    >
                      Clear Cache
                    </Button>
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <Button
                      fullWidth
                      variant="contained"
                      color="warning"
                      startIcon={<DeleteIcon />}
                      onClick={() => handleSystemMaintenance('cleanup_logs')}
                      sx={{ mb: 2 }}
                    >
                      Cleanup Logs
                    </Button>
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <Button
                      fullWidth
                      variant="contained"
                      color="info"
                      startIcon={<ComputerIcon />}
                      onClick={() => handleSystemMaintenance('optimize_db')}
                      sx={{ mb: 2 }}
                    >
                      Optimize Database
                    </Button>
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <Button
                      fullWidth
                      variant="contained"
                      color="success"
                      startIcon={<SecurityIcon />}
                      onClick={() => handleSystemMaintenance('backup_db')}
                      sx={{ mb: 2 }}
                    >
                      Backup Database
                    </Button>
                  </Grid>
                  <Grid item xs={12} sm={6}>
                    <Button
                      fullWidth
                      variant="contained"
                      color="secondary"
                      startIcon={<MedicalServicesIcon />}
                      onClick={() => handleSystemMaintenance('health_check' as any)}
                      sx={{ mb: 2 }}
                    >
                      System Health Check
                    </Button>
                  </Grid>
                </Grid>

                <Alert severity="info" sx={{ mt: 2 }}>
              <Typography variant="body2">
                    Last maintenance: Never
              </Typography>
            </Alert>
              </CardContent>
            </Card>
          </Grid>

          {/* Security Overview */}
          <Grid item xs={12} md={6}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Security Overview
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
                  Current access level: <strong>SUPER ADMIN (Big Daddy)</strong>
                </Typography>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" fontWeight="bold">Available Privileges:</Typography>
                  <Chip label="Full User Management" color="primary" size="small" sx={{ m: 0.5 }} />
                  <Chip label="Doctor Permission Control" color="secondary" size="small" sx={{ m: 0.5 }} />
                  <Chip label="System Maintenance" color="warning" size="small" sx={{ m: 0.5 }} />
                  <Chip label="Database Operations" color="error" size="small" sx={{ m: 0.5 }} />
                  <Chip label="Bulk Operations" color="info" size="small" sx={{ m: 0.5 }} />
                  <Chip label="Advanced Analytics" color="success" size="small" sx={{ m: 0.5 }} />
                </Box>

                <Box sx={{ mb: 2 }}>
                  <Typography variant="body2" fontWeight="bold">Active Sessions:</Typography>
            <Typography variant="body2" color="text.secondary">
                    Total active sessions: {users.filter(u => u.is_active).length}
            </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Super admin sessions: 1 (Big Daddy)
                  </Typography>
                </Box>

                <Alert severity="success">
                  <Typography variant="body2">
                    All systems operational. No security alerts.
                  </Typography>
                </Alert>
          </CardContent>
        </Card>
          </Grid>

          {/* System Status */}
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Live System Status
                </Typography>
                <Grid container spacing={3}>
                  <Grid item xs={12} md={3}>
                    <Box textAlign="center">
                      <Typography variant="h4" color="success.main">●</Typography>
                      <Typography variant="body2">API Server</Typography>
                      <Typography variant="caption" color="text.secondary">Healthy</Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Box textAlign="center">
                      <Typography variant="h4" color="success.main">●</Typography>
                      <Typography variant="body2">Database</Typography>
                      <Typography variant="caption" color="text.secondary">Connected</Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Box textAlign="center">
                      <Typography variant="h4" color="success.main">●</Typography>
                      <Typography variant="body2">Redis Cache</Typography>
                      <Typography variant="caption" color="text.secondary">Active</Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Box textAlign="center">
                      <Typography variant="h4" color="success.main">●</Typography>
                      <Typography variant="body2">File Storage</Typography>
                      <Typography variant="caption" color="text.secondary">Available</Typography>
                    </Box>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Edit Role Dialog */}
      <Dialog open={editRoleDialog} onClose={() => setEditRoleDialog(false)}>
        <DialogTitle>Change User Role</DialogTitle>
        <DialogContent>
          <Typography variant="body2" gutterBottom>
            Changing role for: <strong>{selectedUser?.email}</strong>
          </Typography>
          <FormControl fullWidth sx={{ mt: 2 }}>
            <InputLabel>New Role</InputLabel>
            <Select
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
            >
              <MenuItem value="super_admin">Super Admin</MenuItem>
              <MenuItem value="admin">Admin</MenuItem>
              <MenuItem value="doctor">Doctor</MenuItem>
              <MenuItem value="user">User</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditRoleDialog(false)}>Cancel</Button>
          <Button onClick={handleChangeRole} variant="contained">
            Change Role
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete User Dialog */}
      <Dialog open={deleteUserDialog} onClose={() => setDeleteUserDialog(false)}>
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <WarningIcon color="error" sx={{ mr: 1 }} />
            Delete User Permanently
          </Box>
        </DialogTitle>
        <DialogContent>
          <Alert severity="error" sx={{ mb: 2 }}>
            <strong>WARNING:</strong> This action is irreversible!
          </Alert>
          <Typography variant="body2">
            Are you sure you want to permanently delete user: <strong>{selectedUser?.email}</strong>?
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            This will remove all user data from the system.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteUserDialog(false)}>Cancel</Button>
          <Button onClick={handleDeleteUser} color="error" variant="contained">
            Delete Permanently
          </Button>
        </DialogActions>
      </Dialog>

      {/* Bulk Action Dialog */}
      <Dialog open={bulkActionDialog} onClose={() => setBulkActionDialog(false)}>
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <PeopleIcon color="primary" sx={{ mr: 1 }} />
            Bulk User Action: {bulkAction.charAt(0).toUpperCase() + bulkAction.slice(1).replace('_', ' ')}
          </Box>
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" gutterBottom>
            You are about to <strong>{bulkAction.replace('_', ' ')}</strong> {selectedUsers.length} user{selectedUsers.length > 1 ? 's' : ''}:
          </Typography>
          
          <Box sx={{ maxHeight: 200, overflow: 'auto', mt: 2, mb: 2 }}>
            {users.filter(user => selectedUsers.includes(user.id)).map(user => (
              <Typography key={user.id} variant="body2" sx={{ ml: 2 }}>
                • {user.email} ({user.role})
              </Typography>
            ))}
          </Box>

          {bulkAction === 'change_role' && (
            <FormControl fullWidth sx={{ mt: 2 }}>
              <InputLabel>New Role</InputLabel>
              <Select
                value={bulkNewRole}
                onChange={(e) => setBulkNewRole(e.target.value)}
              >
                <MenuItem value="super_admin">Super Admin</MenuItem>
                <MenuItem value="admin">Admin</MenuItem>
                <MenuItem value="doctor">Doctor</MenuItem>
                <MenuItem value="user">User</MenuItem>
              </Select>
            </FormControl>
          )}

          {bulkAction === 'delete' && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <strong>WARNING:</strong> This action is irreversible! All user data will be permanently deleted.
            </Alert>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBulkActionDialog(false)}>Cancel</Button>
          <Button 
            onClick={handleBulkAction} 
            variant="contained"
            color={bulkAction === 'delete' ? 'error' : 'primary'}
            disabled={bulkAction === 'change_role' && !bulkNewRole}
          >
            {bulkAction === 'delete' ? 'Delete Permanently' : 'Apply Action'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Case Dialog */}
      <Dialog open={deleteCaseDialog} onClose={() => setDeleteCaseDialog(false)}>
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <WarningIcon color="error" sx={{ mr: 1 }} />
            Delete Case Permanently
          </Box>
        </DialogTitle>
        <DialogContent>
          <Alert severity="error" sx={{ mb: 2 }}>
            <strong>WARNING:</strong> This action is irreversible!
          </Alert>
          <Typography variant="body2">
            Are you sure you want to permanently delete case: <strong>#{selectedCase?.id}</strong>?
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            This will remove the case and all associated reviews from the system.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteCaseDialog(false)}>Cancel</Button>
          <Button onClick={handleDeleteCase} color="error" variant="contained">
            Delete Permanently
          </Button>
        </DialogActions>
      </Dialog>

      {/* Bulk Delete Cases Dialog */}
      <Dialog open={bulkDeleteDialog} onClose={() => setBulkDeleteDialog(false)}>
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <WarningIcon color="error" sx={{ mr: 1 }} />
            Bulk Delete Cases
          </Box>
        </DialogTitle>
        <DialogContent>
          <Alert severity="error" sx={{ mb: 2 }}>
            <strong>DANGER:</strong> This action is irreversible!
          </Alert>
          <Typography variant="body2">
            Are you sure you want to permanently delete <strong>{selectedCases.length} cases</strong>?
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            This will remove all selected cases and their associated reviews from the system.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBulkDeleteDialog(false)}>Cancel</Button>
          <Button onClick={handleBulkDeleteCases} color="error" variant="contained">
            Delete {selectedCases.length} Cases
          </Button>
        </DialogActions>
      </Dialog>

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

      {/* Bulk Doctor Permission Dialog */}
      <Dialog open={bulkDoctorPermissionDialog} onClose={() => setBulkDoctorPermissionDialog(false)}>
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <MedicalServicesIcon color="primary" sx={{ mr: 1 }} />
            Bulk Update Doctor Permissions
          </Box>
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" gutterBottom>
            You are about to <strong>{bulkDoctorPermission ? 'grant full access' : 'restrict to own cases'}</strong> for {selectedDoctors.length} doctor{selectedDoctors.length > 1 ? 's' : ''}:
          </Typography>
          
          <Box sx={{ maxHeight: 200, overflow: 'auto', mt: 2, mb: 2 }}>
            {doctors.filter(doctor => selectedDoctors.includes(doctor.id)).map(doctor => (
              <Typography key={doctor.id} variant="body2" sx={{ ml: 2 }}>
                • Dr. {doctor.first_name} {doctor.last_name} ({doctor.email})
              </Typography>
            ))}
          </Box>

          <Alert severity={bulkDoctorPermission ? 'info' : 'warning'} sx={{ mt: 2 }}>
            <Typography variant="body2">
              {bulkDoctorPermission 
                ? 'Selected doctors will be able to access ALL patient analyses in the system.'
                : 'Selected doctors will only be able to access their own analyses.'
              }
            </Typography>
          </Alert>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setBulkDoctorPermissionDialog(false)}>Cancel</Button>
          <Button 
            onClick={handleBulkDoctorPermissions} 
            variant="contained"
            color={bulkDoctorPermission ? 'primary' : 'warning'}
          >
            {bulkDoctorPermission ? 'Grant Full Access' : 'Restrict Access'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Health Check Results Dialog */}
      <Dialog 
        open={healthCheckDialog} 
        onClose={() => setHealthCheckDialog(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>
          <Box display="flex" alignItems="center">
            <MedicalServicesIcon color="primary" sx={{ mr: 1 }} />
            System Health Check Results
          </Box>
        </DialogTitle>
        <DialogContent>
          {healthCheckResults && (
            <Box>
              {/* Overall Health Status */}
              <Alert 
                severity={
                  healthCheckResults.overall_health === 'healthy' ? 'success' :
                  healthCheckResults.overall_health === 'warning' ? 'warning' : 'error'
                }
                sx={{ mb: 2 }}
              >
                <Typography variant="body2" fontWeight="bold">
                  Overall System Health: {healthCheckResults.overall_health.toUpperCase()}
                </Typography>
              </Alert>

              {/* Component Status */}
              <Typography variant="h6" gutterBottom>Component Status</Typography>
              <Grid container spacing={2} sx={{ mb: 2 }}>
                {Object.entries(healthCheckResults.components || {}).map(([component, status]: [string, any]) => (
                  <Grid item xs={12} sm={6} key={component}>
                    <Card variant="outlined">
                      <CardContent sx={{ py: 1 }}>
                        <Box display="flex" alignItems="center" justifyContent="space-between">
                          <Typography variant="body2" fontWeight="bold">
                            {component.replace('_', ' ').toUpperCase()}
                          </Typography>
                          <Chip 
                            label={status.status}
                            size="small"
                            color={
                              status.status === 'healthy' ? 'success' :
                              status.status === 'warning' ? 'warning' : 'error'
                            }
                          />
                        </Box>
                        <Typography variant="caption" color="text.secondary">
                          {status.message}
                        </Typography>
                        {status.usage_percent && (
                          <LinearProgress 
                            variant="determinate" 
                            value={status.usage_percent} 
                            sx={{ mt: 1 }}
                            color={
                              status.usage_percent > 90 ? 'error' :
                              status.usage_percent > 80 ? 'warning' : 'primary'
                            }
                          />
                        )}
                        {status.file_count && (
                          <Typography variant="caption" display="block">
                            Files: {status.file_count} ({status.size_mb?.toFixed(2)} MB)
                          </Typography>
                        )}
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>

              {/* Critical Issues */}
              {healthCheckResults.critical_issues && healthCheckResults.critical_issues.length > 0 && (
                <Box sx={{ mb: 2 }}>
                  <Typography variant="h6" color="error" gutterBottom>Critical Issues</Typography>
                  {healthCheckResults.critical_issues.map((issue: string, index: number) => (
                    <Alert severity="error" key={index} sx={{ mb: 1 }}>
                      {issue}
                    </Alert>
                  ))}
                </Box>
              )}

              {/* Warnings */}
              {healthCheckResults.warnings && healthCheckResults.warnings.length > 0 && (
                <Box sx={{ mb: 2 }}>
                  <Typography variant="h6" color="warning.main" gutterBottom>Warnings</Typography>
                  {healthCheckResults.warnings.map((warning: string, index: number) => (
                    <Alert severity="warning" key={index} sx={{ mb: 1 }}>
                      {warning}
                    </Alert>
                  ))}
                </Box>
              )}

              {/* Recommendations */}
              {healthCheckResults.recommendations && healthCheckResults.recommendations.length > 0 && (
                <Box>
                  <Typography variant="h6" color="info.main" gutterBottom>Recommendations</Typography>
                  {healthCheckResults.recommendations.map((rec: string, index: number) => (
                    <Alert severity="info" key={index} sx={{ mb: 1 }}>
                      {rec}
                    </Alert>
                  ))}
                </Box>
              )}

              {/* Show success if everything is healthy */}
              {healthCheckResults.overall_health === 'healthy' && 
               (!healthCheckResults.critical_issues || healthCheckResults.critical_issues.length === 0) &&
               (!healthCheckResults.warnings || healthCheckResults.warnings.length === 0) && (
                <Alert severity="success" sx={{ mt: 2 }}>
                  <Typography variant="body2">
                    🎉 All systems are running optimally! No issues detected.
                  </Typography>
                </Alert>
              )}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setHealthCheckDialog(false)}>Close</Button>
          <Button 
            onClick={() => {
              setHealthCheckDialog(false);
              handleSystemMaintenance('health_check' as any);
            }}
            variant="outlined"
            startIcon={<RefreshIcon />}
          >
            Run Again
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

      {/* Create Doctor Dialog */}
      <Dialog open={openCreateDoctorDialog} onClose={() => setOpenCreateDoctorDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Typography variant="h6">Create New Doctor</Typography>
            <IconButton onClick={() => setOpenCreateDoctorDialog(false)}>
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
                value={doctorFormData.email}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, email: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Password"
                type="password"
                value={doctorFormData.password}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, password: e.target.value })}
                required
                helperText="Minimum 8 characters"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="First Name"
                value={doctorFormData.first_name}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, first_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Last Name"
                value={doctorFormData.last_name}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, last_name: e.target.value })}
                required
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Specialization"
                value={doctorFormData.specialization}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, specialization: e.target.value })}
                placeholder="e.g., Dermatology, General Practice"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="License Number"
                value={doctorFormData.license_number}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, license_number: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Phone"
                value={doctorFormData.phone}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, phone: e.target.value })}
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
                value={doctorFormData.address_line1}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, address_line1: e.target.value })}
                placeholder="Street address"
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Address Line 2"
                value={doctorFormData.address_line2}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, address_line2: e.target.value })}
                placeholder="Apt, suite, etc."
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="City"
                value={doctorFormData.city}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, city: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="State/Province"
                value={doctorFormData.state_province}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, state_province: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                label="Postal Code"
                value={doctorFormData.postal_code}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, postal_code: e.target.value })}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                label="Country"
                value={doctorFormData.country}
                onChange={(e) => setDoctorFormData({ ...doctorFormData, country: e.target.value })}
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
                    checked={doctorFormData.is_active}
                    onChange={(e) => setDoctorFormData({ ...doctorFormData, is_active: e.target.checked })}
                  />
                }
                label="Active Account"
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControlLabel
                control={
                  <Switch
                    checked={doctorFormData.can_access_all_analyses}
                    onChange={(e) => setDoctorFormData({ ...doctorFormData, can_access_all_analyses: e.target.checked })}
                  />
                }
                label="Can Access All Analyses"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setOpenCreateDoctorDialog(false)} disabled={submittingDoctor}>
            Cancel
          </Button>
          <Button
            onClick={handleCreateDoctor}
            variant="contained"
            disabled={submittingDoctor || !doctorFormData.email || !doctorFormData.password || !doctorFormData.first_name || !doctorFormData.last_name || doctorFormData.password.length < 8}
          >
            {submittingDoctor ? 'Creating...' : 'Create Doctor'}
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
            onClick={handleUpdateDoctorPassword}
            variant="contained"
            disabled={updatingPassword || !newPassword || newPassword.length < 8}
            startIcon={updatingPassword ? null : <VpnKeyIcon />}
          >
            {updatingPassword ? 'Updating...' : 'Update Password'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Database Cleanup Dialog */}
      <Dialog open={cleanupDialog} onClose={() => setCleanupDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ bgcolor: '#fff3e0', color: '#ff6b35' }}>
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            <WarningIcon sx={{ mr: 1 }} />
            🧹 Database Cleanup Confirmation
          </Box>
        </DialogTitle>
        <DialogContent sx={{ mt: 2 }}>
          <Alert severity="warning" sx={{ mb: 2 }}>
            <Typography variant="body2" fontWeight="bold">
              ⚠️ This action will permanently delete test/demo users and ALL their data!
            </Typography>
          </Alert>
          
          <Typography variant="body2" sx={{ mb: 2 }}>
            <strong>Users that will be deleted:</strong>
          </Typography>
          
          <Box sx={{ bgcolor: 'grey.100', p: 2, borderRadius: 1, mb: 2 }}>
            {users.filter(user => 
              user.email.toLowerCase().includes('doctor') ||
              user.email === 'admin@example.com' ||
              user.email.toLowerCase().includes('test') ||
              user.email.toLowerCase().includes('demo')
            ).map(user => (
              <Typography key={user.id} variant="body2" sx={{ mb: 0.5 }}>
                • {user.email} ({user.role})
              </Typography>
            ))}
            {users.filter(user => 
              user.email.toLowerCase().includes('doctor') ||
              user.email === 'admin@example.com' ||
              user.email.toLowerCase().includes('test') ||
              user.email.toLowerCase().includes('demo')
            ).length === 0 && (
              <Typography variant="body2" color="text.secondary" fontStyle="italic">
                No test/demo users found
              </Typography>
            )}
          </Box>
          
          <Typography variant="body2" color="text.secondary">
            This will also delete all their analysis results, reviews, and related data.
            <br />
            <strong>This action cannot be undone!</strong>
          </Typography>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setCleanupDialog(false)} disabled={loading}>
            Cancel
          </Button>
          <Button
            onClick={handleDatabaseCleanup}
            variant="contained"
            color="warning"
            disabled={loading || users.filter(user => 
              user.email.toLowerCase().includes('doctor') ||
              user.email === 'admin@example.com' ||
              user.email.toLowerCase().includes('test') ||
              user.email.toLowerCase().includes('demo')
            ).length === 0}
            sx={{ 
              bgcolor: '#ff6b35', 
              '&:hover': { bgcolor: '#e55a2b' },
              fontWeight: 'bold'
            }}
          >
            {loading ? '🧹 Cleaning...' : '🗑️ Delete Test Users'}
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default SuperAdminDashboard; 