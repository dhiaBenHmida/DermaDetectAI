import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Box,
  Typography,
  Card,
  CardContent,
  CardActions,
  Radio,
  RadioGroup,
  FormControlLabel,
  FormControl,
  FormLabel,
  List,
  ListItem,
  ListItemText,
  ListItemButton,
  Avatar,
  Chip,
  TextField,
  InputAdornment,
  CircularProgress,
  Alert,
  Divider
} from '@mui/material';
import {
  PersonAdd as PersonAddIcon,
  Person as PersonIcon,
  Search as SearchIcon,
  LocalHospital as MedicalIcon,
  AccessTime as AccessTimeIcon
} from '@mui/icons-material';
import apiService from '../services/api';

interface Patient {
  id: number;
  full_name: string;
  age?: number;
  gender?: string;
  medical_record_number?: string;
  last_analysis_date?: string;
  total_analyses: number;
}

interface PatientSelectionDialogProps {
  open: boolean;
  onClose: () => void;
  onPatientSelected: (patient: any, isNew: boolean) => void;
  embedded?: boolean; // New prop for embedded mode
}

const PatientSelectionDialog: React.FC<PatientSelectionDialogProps> = ({
  open,
  onClose,
  onPatientSelected,
  embedded = false
}) => {
  const [selectionType, setSelectionType] = useState<'existing' | 'new'>('existing');
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loadingPatients, setLoadingPatients] = useState(false);

  // Load doctor's patients when dialog opens
  useEffect(() => {
    if (open && selectionType === 'existing') {
      loadPatients();
    }
  }, [open, selectionType]);

  const loadPatients = async () => {
    try {
      setLoadingPatients(true);
      setError(null);
      
      const response = await apiService.getDoctorPatients(1, 50, searchTerm);
      setPatients(response.patients);
    } catch (err: any) {
      console.error('Error loading patients:', err);
      setError(err.response?.data?.detail || 'Failed to load patients');
    } finally {
      setLoadingPatients(false);
    }
  };

  // Search patients with debounce
  useEffect(() => {
    if (selectionType === 'existing') {
      const timeoutId = setTimeout(() => {
        loadPatients();
      }, 300);
      return () => clearTimeout(timeoutId);
    }
  }, [searchTerm, selectionType]);

  const handleSelectionTypeChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const newType = event.target.value as 'existing' | 'new';
    setSelectionType(newType);
    setSelectedPatient(null);
    setError(null);
  };

  const handlePatientSelect = (patient: Patient) => {
    setSelectedPatient(patient);
  };

  const handleConfirmSelection = async () => {
    if (selectionType === 'existing' && selectedPatient) {
      try {
        setLoading(true);
        setError(null);

        const response = await apiService.selectPatient({
          is_new_patient: false,
          patient_id: selectedPatient.id
        });

        onPatientSelected(response.patient, false);
      } catch (err: any) {
        console.error('Error selecting patient:', err);
        setError(err.response?.data?.detail || 'Failed to select patient');
      } finally {
        setLoading(false);
      }
    } else if (selectionType === 'new') {
      // Navigate to new patient form
      onPatientSelected(null, true);
    }
  };

  const formatLastAnalysis = (dateString?: string) => {
    if (!dateString) return 'No previous analyses';
    
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now.getTime() - date.getTime());
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays === 1) return '1 day ago';
    if (diffDays < 7) return `${diffDays} days ago`;
    if (diffDays < 30) return `${Math.ceil(diffDays / 7)} weeks ago`;
    return `${Math.ceil(diffDays / 30)} months ago`;
  };

  const getGenderColor = (gender?: string) => {
    switch (gender?.toLowerCase()) {
      case 'male': return '#2196f3';
      case 'female': return '#e91e63';
      default: return '#9e9e9e';
    }
  };

  // Content that will be rendered either in dialog or embedded
  const content = (
    <>
      <Box sx={{ pb: embedded ? 2 : 1 }}>
        <Box display="flex" alignItems="center" gap={1}>
          <MedicalIcon color="primary" />
          <Typography variant="h6" component="div">
            Select Patient for Analysis
          </Typography>
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          Choose an existing patient or create a new patient record
        </Typography>
      </Box>

      <Box sx={{ ...(embedded && { px: 0 }) }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        <FormControl component="fieldset" sx={{ mb: 3 }}>
          <FormLabel component="legend">Patient Selection</FormLabel>
          <RadioGroup
            value={selectionType}
            onChange={handleSelectionTypeChange}
            row
          >
            <FormControlLabel 
              value="existing" 
              control={<Radio />} 
              label={
                <Box display="flex" alignItems="center" gap={1}>
                  <PersonIcon fontSize="small" />
                  Existing Patient
                </Box>
              }
            />
            <FormControlLabel 
              value="new" 
              control={<Radio />} 
              label={
                <Box display="flex" alignItems="center" gap={1}>
                  <PersonAddIcon fontSize="small" />
                  New Patient
                </Box>
              }
            />
          </RadioGroup>
        </FormControl>

        {selectionType === 'existing' && (
          <>
            <TextField
              fullWidth
              placeholder="Search patients by name or MRN..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon color="action" />
                  </InputAdornment>
                ),
              }}
              sx={{ mb: 2 }}
            />

            {loadingPatients ? (
              <Box display="flex" justifyContent="center" py={4}>
                <CircularProgress />
              </Box>
            ) : patients.length === 0 ? (
              <Box textAlign="center" py={4}>
                <Typography variant="body1" color="text.secondary">
                  {searchTerm ? 'No patients found matching your search' : 'No patients found'}
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                  Create a new patient to get started
                </Typography>
              </Box>
            ) : (
              <List sx={{ maxHeight: 300, overflow: 'auto' }}>
                {patients.map((patient) => (
                  <ListItem 
                    key={patient.id} 
                    disablePadding
                    sx={{ mb: 1 }}
                  >
                    <Card 
                      variant={selectedPatient?.id === patient.id ? "elevation" : "outlined"}
                      sx={{ 
                        width: '100%',
                        cursor: 'pointer',
                        transition: 'all 0.2s',
                        border: selectedPatient?.id === patient.id ? 2 : 1,
                        borderColor: selectedPatient?.id === patient.id ? 'primary.main' : 'divider',
                        '&:hover': {
                          boxShadow: 2
                        }
                      }}
                      onClick={() => handlePatientSelect(patient)}
                    >
                      <CardContent sx={{ pb: 1 }}>
                        <Box display="flex" alignItems="center" gap={2}>
                          <Avatar 
                            sx={{ 
                              bgcolor: getGenderColor(patient.gender),
                              width: 48,
                              height: 48
                            }}
                          >
                            {patient.full_name.charAt(0).toUpperCase()}
                          </Avatar>
                          
                          <Box flex={1}>
                            <Typography variant="h6" component="div" sx={{ mb: 0.5 }}>
                              {patient.full_name}
                            </Typography>
                            
                            <Box display="flex" alignItems="center" gap={1} flexWrap="wrap">
                              {patient.age && (
                                <Chip 
                                  label={`${patient.age} years`} 
                                  size="small" 
                                  variant="outlined"
                                />
                              )}
                              {patient.gender && (
                                <Chip 
                                  label={patient.gender} 
                                  size="small" 
                                  variant="outlined"
                                  sx={{ color: getGenderColor(patient.gender) }}
                                />
                              )}
                              {patient.medical_record_number && (
                                <Chip 
                                  label={`MRN: ${patient.medical_record_number}`} 
                                  size="small" 
                                  variant="outlined"
                                />
                              )}
                            </Box>
                          </Box>

                          <Box textAlign="right">
                            <Box display="flex" alignItems="center" gap={0.5} mb={0.5}>
                              <AccessTimeIcon fontSize="small" color="action" />
                              <Typography variant="caption" color="text.secondary">
                                {formatLastAnalysis(patient.last_analysis_date)}
                              </Typography>
                            </Box>
                            <Typography variant="caption" color="primary">
                              {patient.total_analyses} analyses
                            </Typography>
                          </Box>
                        </Box>
                      </CardContent>
                    </Card>
                  </ListItem>
                ))}
              </List>
            )}
          </>
        )}

        {selectionType === 'new' && (
          <Card variant="outlined" sx={{ p: 3, textAlign: 'center' }}>
            <PersonAddIcon sx={{ fontSize: 64, color: 'primary.main', mb: 2 }} />
            <Typography variant="h6" gutterBottom>
              Create New Patient
            </Typography>
            <Typography variant="body2" color="text.secondary">
              You'll be guided through a form to collect the patient's basic information and medical history.
            </Typography>
          </Card>
        )}

        {/* Actions */}
        <Box sx={{ 
          display: 'flex', 
          justifyContent: embedded ? 'flex-end' : 'space-between', 
          gap: 2, 
          mt: 3,
          pt: embedded ? 2 : 0,
          borderTop: embedded ? 1 : 0,
          borderColor: 'divider'
        }}>
          {!embedded && (
            <Button onClick={onClose} disabled={loading}>
              Cancel
            </Button>
          )}
          <Button
            variant="contained"
            onClick={handleConfirmSelection}
            disabled={
              loading || 
              (selectionType === 'existing' && !selectedPatient)
            }
            startIcon={loading ? <CircularProgress size={20} /> : null}
          >
            {loading ? 'Processing...' : selectionType === 'existing' ? 'Select Patient' : 'Create New Patient'}
          </Button>
        </Box>
      </Box>
    </>
  );

  // Render as dialog or embedded
  if (embedded) {
    return open ? (
      <Box sx={{ width: '100%', maxWidth: 'md', mx: 'auto' }}>
        {content}
      </Box>
    ) : null;
  }

  return (
    <Dialog 
      open={open} 
      onClose={onClose}
      maxWidth="md"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 2,
          maxHeight: '85vh'
        }
      }}
    >
      <DialogContent dividers>
        {content}
      </DialogContent>
    </Dialog>
  );
};

export default PatientSelectionDialog;
