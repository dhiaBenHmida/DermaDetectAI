import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Grid,
  Box,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  OutlinedInput,
  FormControlLabel,
  Checkbox,
  Alert,
  Stepper,
  Step,
  StepLabel,
  StepContent,
  CircularProgress,
  Divider
} from '@mui/material';
import {
  PersonAdd as PersonAddIcon,
  ContactPhone as ContactPhoneIcon,
  Home as HomeIcon,
  LocalHospital as MedicalIcon,
  Save as SaveIcon
} from '@mui/icons-material';
// Removed complex MUI DatePicker dependencies - using simple HTML5 date input instead
import apiService from '../services/api';

interface NewPatientFormProps {
  open: boolean;
  onClose: () => void;
  onPatientCreated: (patient: any) => void;
  embedded?: boolean; // New prop for embedded mode
}

interface PatientFormData {
  // Basic Information
  first_name: string;
  last_name: string;
  date_of_birth: string;
  gender: string;
  phone_number: string;
  email: string;
  primary_language: string;
  
  // Emergency Contact
  emergency_contact_name: string;
  emergency_contact_phone: string;
  
  // Address
  address_line1: string;
  address_line2: string;
  city: string;
  state_province: string;
  postal_code: string;
  country: string;
  
  // Medical History
  allergies: string[];
  current_medications: string[];
  medical_conditions: string[];
  skin_conditions_history: string[];
  smoking_status: string;
  alcohol_use: string;
  occupation: string;
}

const initialFormData: PatientFormData = {
  first_name: '',
  last_name: '',
  date_of_birth: '',
  gender: '',
  phone_number: '',
  email: '',
  primary_language: 'English',
  emergency_contact_name: '',
  emergency_contact_phone: '',
  address_line1: '',
  address_line2: '',
  city: '',
  state_province: '',
  postal_code: '',
  country: 'Tunisia',
  allergies: [],
  current_medications: [],
  medical_conditions: [],
  skin_conditions_history: [],
  smoking_status: 'unknown',
  alcohol_use: 'unknown',
  occupation: ''
};

const steps = [
  {
    label: 'Basic Information',
    icon: <PersonAddIcon />,
    description: 'Patient personal details'
  },
  {
    label: 'Contact & Address',
    icon: <ContactPhoneIcon />,
    description: 'Contact information and address'
  },
  {
    label: 'Medical History',
    icon: <MedicalIcon />,
    description: 'Medical background and conditions'
  }
];

const NewPatientForm: React.FC<NewPatientFormProps> = ({
  open,
  onClose,
  onPatientCreated,
  embedded = false
}) => {
  const [formData, setFormData] = useState<PatientFormData>(initialFormData);
  const [activeStep, setActiveStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [newAllergy, setNewAllergy] = useState('');
  const [newMedication, setNewMedication] = useState('');
  const [newCondition, setNewCondition] = useState('');
  const [newSkinCondition, setNewSkinCondition] = useState('');

  const handleInputChange = (field: keyof PatientFormData) => (
    event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement> | { target: { value: string } }
  ) => {
    setFormData(prev => ({
      ...prev,
      [field]: event.target.value
    }));
  };

  // Removed handleDateChange - using direct input change handler for date

  const handleArrayAdd = (field: keyof PatientFormData, value: string, setter: React.Dispatch<React.SetStateAction<string>>) => {
    if (value.trim()) {
      setFormData(prev => ({
        ...prev,
        [field]: [...(prev[field] as string[]), value.trim()]
      }));
      setter('');
    }
  };

  const handleArrayRemove = (field: keyof PatientFormData, index: number) => {
    setFormData(prev => ({
      ...prev,
      [field]: (prev[field] as string[]).filter((_, i) => i !== index)
    }));
  };

  const handleNext = () => {
    if (activeStep < steps.length - 1) {
      setActiveStep(prev => prev + 1);
    }
  };

  const handleBack = () => {
    setActiveStep(prev => prev - 1);
  };

  const handleSubmit = async () => {
    try {
      setLoading(true);
      setError(null);

      // Prepare data for API - convert empty strings to undefined for optional fields
      const patientData = {
        ...formData,
        date_of_birth: formData.date_of_birth || undefined,
        email: formData.email || undefined,
        gender: formData.gender || undefined,
        phone_number: formData.phone_number || undefined,
        emergency_contact_name: formData.emergency_contact_name || undefined,
        emergency_contact_phone: formData.emergency_contact_phone || undefined,
        address_line1: formData.address_line1 || undefined,
        address_line2: formData.address_line2 || undefined,
        city: formData.city || undefined,
        state_province: formData.state_province || undefined,
        postal_code: formData.postal_code || undefined,
        country: formData.country || undefined,
        occupation: formData.occupation || undefined,
        smoking_status: formData.smoking_status === 'unknown' ? undefined : formData.smoking_status,
        alcohol_use: formData.alcohol_use === 'unknown' ? undefined : formData.alcohol_use
      };

      const response = await apiService.createPatient({
        is_new_patient: true,
        patient_id: undefined,
        new_patient_data: patientData
      });

      onPatientCreated(response.patient);
    } catch (err: any) {
      console.error('Error creating patient:', err);
      setError(err.response?.data?.detail || 'Failed to create patient');
    } finally {
      setLoading(false);
    }
  };

  const validateStep = (step: number): boolean => {
    switch (step) {
      case 0:
        return !!(formData.first_name && formData.last_name);
      case 1:
        return true; // Contact and address are optional
      case 2:
        return true; // Medical history is optional
      default:
        return true;
    }
  };

  const renderBasicInformation = () => (
    <Grid container spacing={3}>
      <Grid item xs={12} sm={6}>
        <TextField
          required
          fullWidth
          label="First Name"
          value={formData.first_name}
          onChange={handleInputChange('first_name')}
          error={!formData.first_name}
          helperText={!formData.first_name ? 'Required field' : ''}
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          required
          fullWidth
          label="Last Name"
          value={formData.last_name}
          onChange={handleInputChange('last_name')}
          error={!formData.last_name}
          helperText={!formData.last_name ? 'Required field' : ''}
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          fullWidth
          label="Date of Birth"
          type="date"
          value={formData.date_of_birth}
          onChange={handleInputChange('date_of_birth')}
          InputLabelProps={{
            shrink: true,
          }}
          inputProps={{
            max: new Date().toISOString().split('T')[0] // Prevent future dates
          }}
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <FormControl fullWidth>
          <InputLabel>Gender</InputLabel>
          <Select
            value={formData.gender}
            onChange={handleInputChange('gender')}
            label="Gender"
          >
            <MenuItem value="male">Male</MenuItem>
            <MenuItem value="female">Female</MenuItem>
            <MenuItem value="prefer_not_to_say">Prefer not to say</MenuItem>
          </Select>
        </FormControl>
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          fullWidth
          label="Phone Number"
          value={formData.phone_number}
          onChange={handleInputChange('phone_number')}
          placeholder="+216 XX XXX XXX"
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          fullWidth
          label="Email"
          type="email"
          value={formData.email}
          onChange={handleInputChange('email')}
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <FormControl fullWidth>
          <InputLabel>Primary Language</InputLabel>
          <Select
            value={formData.primary_language}
            onChange={handleInputChange('primary_language')}
            label="Primary Language"
          >
            <MenuItem value="English">English</MenuItem>
            <MenuItem value="Arabic">Arabic</MenuItem>
            <MenuItem value="French">French</MenuItem>
            <MenuItem value="Other">Other</MenuItem>
          </Select>
        </FormControl>
      </Grid>
    </Grid>
  );

  const renderContactAddress = () => (
    <Grid container spacing={3}>
      <Grid item xs={12}>
        <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <ContactPhoneIcon color="primary" />
          Emergency Contact
        </Typography>
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          fullWidth
          label="Emergency Contact Name"
          value={formData.emergency_contact_name}
          onChange={handleInputChange('emergency_contact_name')}
        />
      </Grid>
      <Grid item xs={12} sm={6}>
        <TextField
          fullWidth
          label="Emergency Contact Phone"
          value={formData.emergency_contact_phone}
          onChange={handleInputChange('emergency_contact_phone')}
        />
      </Grid>
      
      <Grid item xs={12}>
        <Divider sx={{ my: 2 }} />
        <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <HomeIcon color="primary" />
          Address Information
        </Typography>
      </Grid>
      <Grid item xs={12}>
        <TextField
          fullWidth
          label="Address Line 1"
          value={formData.address_line1}
          onChange={handleInputChange('address_line1')}
        />
      </Grid>
      <Grid item xs={12}>
        <TextField
          fullWidth
          label="Address Line 2 (Optional)"
          value={formData.address_line2}
          onChange={handleInputChange('address_line2')}
        />
      </Grid>
      <Grid item xs={12} sm={4}>
        <TextField
          fullWidth
          label="City"
          value={formData.city}
          onChange={handleInputChange('city')}
        />
      </Grid>
      <Grid item xs={12} sm={4}>
        <TextField
          fullWidth
          label="State/Province"
          value={formData.state_province}
          onChange={handleInputChange('state_province')}
        />
      </Grid>
      <Grid item xs={12} sm={4}>
        <TextField
          fullWidth
          label="Postal Code"
          value={formData.postal_code}
          onChange={handleInputChange('postal_code')}
        />
      </Grid>
      <Grid item xs={12}>
        <TextField
          fullWidth
          label="Country"
          value={formData.country}
          onChange={handleInputChange('country')}
        />
      </Grid>
    </Grid>
  );

  const renderArrayField = (
    label: string,
    field: keyof PatientFormData,
    newValue: string,
    setNewValue: React.Dispatch<React.SetStateAction<string>>,
    placeholder: string
  ) => (
    <Grid item xs={12}>
      <Typography variant="subtitle2" gutterBottom>
        {label}
      </Typography>
      <Box display="flex" gap={1} mb={1}>
        <TextField
          fullWidth
          size="small"
          placeholder={placeholder}
          value={newValue}
          onChange={(e) => setNewValue(e.target.value)}
          onKeyPress={(e) => {
            if (e.key === 'Enter') {
              handleArrayAdd(field, newValue, setNewValue);
            }
          }}
        />
        <Button
          variant="outlined"
          size="small"
          onClick={() => handleArrayAdd(field, newValue, setNewValue)}
          disabled={!newValue.trim()}
        >
          Add
        </Button>
      </Box>
      <Box display="flex" flexWrap="wrap" gap={0.5}>
        {(formData[field] as string[]).map((item, index) => (
          <Chip
            key={index}
            label={item}
            onDelete={() => handleArrayRemove(field, index)}
            size="small"
            color="primary"
            variant="outlined"
          />
        ))}
      </Box>
    </Grid>
  );

  const renderMedicalHistory = () => (
    <Grid container spacing={3}>
      <Grid item xs={12}>
        <Typography variant="h6" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <MedicalIcon color="primary" />
          Medical History
        </Typography>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          Add relevant medical information to help with diagnosis
        </Typography>
      </Grid>

      {renderArrayField(
        'Allergies',
        'allergies',
        newAllergy,
        setNewAllergy,
        'e.g., Penicillin, Peanuts, Latex'
      )}

      {renderArrayField(
        'Current Medications',
        'current_medications',
        newMedication,
        setNewMedication,
        'e.g., Aspirin, Insulin, Birth control'
      )}

      {renderArrayField(
        'Medical Conditions',
        'medical_conditions',
        newCondition,
        setNewCondition,
        'e.g., Diabetes, Hypertension, Asthma'
      )}

      {renderArrayField(
        'Previous Skin Conditions',
        'skin_conditions_history',
        newSkinCondition,
        setNewSkinCondition,
        'e.g., Eczema, Psoriasis, Acne'
      )}

      <Grid item xs={12} sm={6}>
        <FormControl fullWidth>
          <InputLabel>Smoking Status</InputLabel>
          <Select
            value={formData.smoking_status}
            onChange={handleInputChange('smoking_status')}
            label="Smoking Status"
          >
            <MenuItem value="never">Never</MenuItem>
            <MenuItem value="former">Former smoker</MenuItem>
            <MenuItem value="current">Current smoker</MenuItem>
            <MenuItem value="unknown">Unknown</MenuItem>
          </Select>
        </FormControl>
      </Grid>

      <Grid item xs={12} sm={6}>
        <FormControl fullWidth>
          <InputLabel>Alcohol Use</InputLabel>
          <Select
            value={formData.alcohol_use}
            onChange={handleInputChange('alcohol_use')}
            label="Alcohol Use"
          >
            <MenuItem value="none">None</MenuItem>
            <MenuItem value="occasional">Occasional</MenuItem>
            <MenuItem value="regular">Regular</MenuItem>
            <MenuItem value="heavy">Heavy</MenuItem>
            <MenuItem value="unknown">Unknown</MenuItem>
          </Select>
        </FormControl>
      </Grid>

      <Grid item xs={12}>
        <TextField
          fullWidth
          label="Occupation"
          value={formData.occupation}
          onChange={handleInputChange('occupation')}
          placeholder="Patient's current job or profession"
        />
      </Grid>
    </Grid>
  );

  const renderStepContent = (step: number) => {
    switch (step) {
      case 0:
        return renderBasicInformation();
      case 1:
        return renderContactAddress();
      case 2:
        return renderMedicalHistory();
      default:
        return null;
    }
  };

  // Content that will be rendered either in dialog or embedded
  const content = (
    <>
      <Box sx={{ pb: embedded ? 2 : 1 }}>
        <Box display="flex" alignItems="center" gap={1}>
          <PersonAddIcon color="primary" />
          <Typography variant="h6" component="div">
            Create New Patient
          </Typography>
        </Box>
      </Box>

      <Box sx={{ ...(embedded && { px: 0 }) }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        <Stepper activeStep={activeStep} orientation="vertical">
          {steps.map((step, index) => (
            <Step key={step.label}>
              <StepLabel icon={step.icon}>
                <Typography variant="subtitle1">{step.label}</Typography>
                <Typography variant="caption" color="text.secondary">
                  {step.description}
                </Typography>
              </StepLabel>
              <StepContent>
                <Box sx={{ mt: 2, mb: 2 }}>
                  {renderStepContent(index)}
                </Box>
              </StepContent>
            </Step>
          ))}
        </Stepper>

        {/* Actions */}
        <Box sx={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          alignItems: 'center',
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
          
          <Box sx={{ flex: 1 }} />
          
          <Button
            disabled={activeStep === 0 || loading}
            onClick={handleBack}
            sx={{ mr: 1 }}
          >
            Back
          </Button>
          
          {activeStep === steps.length - 1 ? (
            <Button
              variant="contained"
              onClick={handleSubmit}
              disabled={loading || !validateStep(activeStep)}
              startIcon={loading ? <CircularProgress size={20} /> : <SaveIcon />}
            >
              {loading ? 'Creating Patient...' : 'Create Patient'}
            </Button>
          ) : (
            <Button
              variant="contained"
              onClick={handleNext}
              disabled={!validateStep(activeStep)}
            >
              Next
            </Button>
          )}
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
          maxHeight: '90vh'
        }
      }}
    >
      <DialogTitle>
        <Box display="flex" alignItems="center" gap={1}>
          <PersonAddIcon color="primary" />
          <Typography variant="h6" component="div">
            Create New Patient
          </Typography>
        </Box>
      </DialogTitle>

      <DialogContent dividers>
        {content}
      </DialogContent>
    </Dialog>
  );
};

export default NewPatientForm;
