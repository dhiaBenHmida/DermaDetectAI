import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  Divider,
  Chip,
  Grid,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Card,
  CardContent,
  Avatar,
  Button,
  Container,
  Fade,
  Slide,
  useTheme,
  alpha,
  Tooltip,
  IconButton,
  Alert,
  AlertTitle
} from '@mui/material';
import { styled } from '@mui/material/styles';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import HealingIcon from '@mui/icons-material/Healing';
import ScienceIcon from '@mui/icons-material/Science';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import HelpOutlineIcon from '@mui/icons-material/HelpOutline';
import SpaIcon from '@mui/icons-material/Spa';
import MedicalServicesIcon from '@mui/icons-material/MedicalServices';
import PsychologyIcon from '@mui/icons-material/Psychology';
import MonitorHeartIcon from '@mui/icons-material/MonitorHeart';
import LocalHospitalIcon from '@mui/icons-material/LocalHospital';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import ChatIcon from '@mui/icons-material/Chat';
import GppGoodIcon from '@mui/icons-material/GppGood';
import FindInPageIcon from '@mui/icons-material/FindInPage';
import RuleIcon from '@mui/icons-material/Rule';
import PlaylistAddCheckIcon from '@mui/icons-material/PlaylistAddCheck';
import PhotoCameraBackIcon from '@mui/icons-material/PhotoCameraBack';
import PhotoCameraIcon from '@mui/icons-material/PhotoCamera';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import InfoIcon from '@mui/icons-material/Info';
import FitnessCenterIcon from '@mui/icons-material/FitnessCenter';
import ScheduleIcon from '@mui/icons-material/Schedule';
import ArticleIcon from '@mui/icons-material/Article';


import { AnalysisResult, MedGemmaDiagnosis, MedGemmaTreatment } from '../services/api';
import { InteractiveDiagnosis } from './InteractiveDiagnosis';

// Modern styled components
const ModernCard = styled(Card)(({ theme }) => ({
  borderRadius: theme.spacing(3),
  boxShadow: '0 8px 40px rgba(0,0,0,0.12)',
  border: `1px solid ${alpha(theme.palette.primary.main, 0.1)}`,
  background: `linear-gradient(135deg, ${alpha(theme.palette.background.paper, 0.9)} 0%, ${alpha(theme.palette.background.paper, 0.95)} 100%)`,
  backdropFilter: 'blur(20px)',
  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
  '&:hover': {
    transform: 'translateY(-4px)',
    boxShadow: '0 12px 60px rgba(0,0,0,0.15)',
  }
}));

const GradientAvatar = styled(Avatar)(({ theme }) => ({
  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  width: 56,
  height: 56,
  fontSize: '1.5rem',
  boxShadow: '0 8px 24px rgba(0,0,0,0.15)',
}));

const StyledAccordion = styled(Accordion)(({ theme }) => ({
  borderRadius: theme.spacing(2),
  marginBottom: theme.spacing(2),
  boxShadow: '0 4px 20px rgba(0,0,0,0.08)',
  border: `1px solid ${alpha(theme.palette.divider, 0.1)}`,
  '&:before': {
    display: 'none',
  },
  '&.Mui-expanded': {
    margin: `0 0 ${theme.spacing(2)}px 0`,
  }
}));

const ActionButton = styled(Button)(({ theme }) => ({
  borderRadius: theme.spacing(3),
  padding: theme.spacing(1.5, 4),
  textTransform: 'none',
  fontWeight: 600,
  fontSize: '1rem',
  boxShadow: '0 4px 14px rgba(0,0,0,0.1)',
  transition: 'all 0.2s ease',
  '&:hover': {
    transform: 'translateY(-2px)',
    boxShadow: '0 6px 20px rgba(0,0,0,0.15)',
  }
}));

// --- NEW STYLED COMPONENTS FOR "AI CLINICAL NOTES" UI ---

const SectionCard = styled(Card)(({ theme }) => ({
  borderRadius: theme.shape.borderRadius * 2,
  boxShadow: 'none',
  border: `1px solid ${theme.palette.divider}`,
  marginBottom: theme.spacing(1.5),
  background: 'transparent',
}));

const SectionHeader = styled(Box)(({ theme }) => ({
  display: 'flex',
  alignItems: 'center',
  padding: theme.spacing(2, 2),
  backgroundColor: alpha(theme.palette.primary.main, 0.05),
  borderBottom: `1px solid ${theme.palette.divider}`,
}));

const IconAvatar = styled(Avatar)(({ theme }) => ({
  background: `linear-gradient(135deg, ${theme.palette.primary.main} 0%, ${theme.palette.secondary.main} 100%)`,
  width: 48,
  height: 48,
  marginRight: theme.spacing(2),
}));

const InfoCard = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(2),
  borderRadius: theme.shape.borderRadius * 1.5,
  height: '100%',
  backgroundColor: alpha(theme.palette.background.default, 0.5),
  border: `1px solid ${theme.palette.divider}`,
  boxShadow: 'none',
}));

// --- COMPONENT TO DISPLAY THE NEW, RICH DIAGNOSIS DATA ---

const MedGemmaDiagnosisDetails: React.FC<{ diagnosis: MedGemmaDiagnosis }> = ({ diagnosis }) => {
  const theme = useTheme();
  const { 
    image_quality_assessment,
    analysis_validity, 
    primary_diagnosis, 
    severity_assessment, 
    visual_key_features, 
    critical_review_of_initial_ai, 
    final_clinical_notes 
  } = diagnosis || {};

  // Handle case when diagnosis data is incomplete or malformed
  if (!diagnosis || Object.keys(diagnosis).length === 0) {
    return (
      <Box sx={{ p: 3, textAlign: 'center' }}>
        <Alert severity="warning">
          <AlertTitle>Analysis Data Unavailable</AlertTitle>
          The analysis results could not be loaded. Please try the analysis again.
        </Alert>
      </Box>
    );
  }

  // Check if analysis was rejected due to image quality
  const isAnalysisRejected = analysis_validity?.should_proceed === false;
  const isImageQualityPoor = image_quality_assessment?.is_suitable_for_analysis === false;
  const isNormalSkin = primary_diagnosis?.condition?.toLowerCase().includes('normal') || 
                      primary_diagnosis?.condition?.toLowerCase().includes('healthy');
  const cannotAssess = primary_diagnosis?.confidence === 'Cannot Assess';

  // Handle rejected analysis cases
  if (isAnalysisRejected || isImageQualityPoor || cannotAssess) {
    return (
      <Fade in timeout={800}>
        <Box>
          {/* Image Quality Issues Alert */}
          <Alert 
            severity="warning" 
            sx={{ mb: 3, p: 3 }}
            icon={<PhotoCameraIcon />}
          >
            <AlertTitle sx={{ fontWeight: 700, mb: 1 }}>
              {isImageQualityPoor ? 'Image Quality Assessment' : 'Analysis Limitation'}
            </AlertTitle>
            <Typography variant="body1" sx={{ mb: 2 }}>
              {analysis_validity?.rejection_reason || image_quality_assessment?.recommendation || primary_diagnosis?.detailed_reasoning}
            </Typography>
            
            {image_quality_assessment?.quality_issues && image_quality_assessment?.quality_issues?.length > 0 && (
              <Box sx={{ mt: 2 }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>
                  Issues Detected:
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {image_quality_assessment?.quality_issues?.map((issue, index) => (
                    <Chip 
                      key={index} 
                      label={issue.replace(/_/g, ' ')} 
                      size="small" 
                      color="warning"
                      variant="outlined"
                    />
                  ))}
                </Box>
              </Box>
            )}
          </Alert>
          
          {/* Show available information if any */}
          {primary_diagnosis?.detailed_reasoning && !image_quality_assessment?.recommendation && (
            <SectionCard>
              <SectionHeader>
                <IconAvatar><InfoIcon /></IconAvatar>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>Assessment Notes</Typography>
              </SectionHeader>
              <CardContent sx={{ p: 3 }}>
                <Typography variant="body1" sx={{ fontStyle: 'italic', color: 'text.secondary' }}>
                  "{primary_diagnosis?.detailed_reasoning}"
                </Typography>
              </CardContent>
            </SectionCard>
          )}
        </Box>
      </Fade>
    );
  }

  // Handle normal skin case
  if (isNormalSkin) {
    return (
      <Fade in timeout={800}>
        <Box>
          {/* Normal Skin Reassurance */}
          <Alert 
            severity="success" 
            sx={{ mb: 3, p: 3 }}
            icon={<CheckCircleIcon />}
          >
            <AlertTitle sx={{ fontWeight: 700, mb: 1 }}>
              Normal Skin Assessment
            </AlertTitle>
            <Typography variant="body1">
              {primary_diagnosis?.detailed_reasoning}
            </Typography>
          </Alert>

          {/* Assessment Details */}
          <SectionCard>
            <SectionHeader>
              <IconAvatar><GppGoodIcon /></IconAvatar>
              <Typography variant="h5" sx={{ fontWeight: 700 }}>Assessment Details</Typography>
            </SectionHeader>
            <CardContent sx={{ p: 3 }}>
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <InfoCard>
                    <Typography variant="overline" color="text.secondary">Assessment</Typography>
                    <Typography variant="h4" component="h3" sx={{ fontWeight: 'bold', mb: 1, color: 'success.main' }}>
                      {primary_diagnosis?.condition}
                    </Typography>
                    <Chip 
                      icon={<CheckCircleOutlineIcon />} 
                      label={`Confidence: ${primary_diagnosis?.confidence}`}
                      color="success" 
                      sx={{ fontWeight: 600 }}
                    />
                  </InfoCard>
                </Grid>
                <Grid item xs={12} md={6}>
                  <InfoCard>
                    <Typography variant="overline" color="text.secondary">Skin Status</Typography>
                    <Typography variant="h4" component="h3" sx={{ fontWeight: 'bold', mb: 1, color: 'success.main' }}>
                      {severity_assessment.level}
                    </Typography>
                    <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                      {severity_assessment.criteria}
                    </Typography>
                  </InfoCard>
                </Grid>
              </Grid>
            </CardContent>
          </SectionCard>

          {/* Show clinical notes if available */}
          {final_clinical_notes && (
            <SectionCard>
              <SectionHeader>
                <IconAvatar><PlaylistAddCheckIcon /></IconAvatar>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>Clinical Notes</Typography>
              </SectionHeader>
              <CardContent sx={{ p: 3 }}>
                <Typography variant="body1" sx={{ fontStyle: 'italic', color: 'text.secondary' }}>
                  "{final_clinical_notes}"
                </Typography>
              </CardContent>
            </SectionCard>
          )}
        </Box>
      </Fade>
    );
  }

  // Standard medical condition analysis (existing logic with enhancements)
  return (
    <Fade in timeout={800}>
      <Box>
        {/* Image Quality Confirmation (if available) */}
        {image_quality_assessment?.is_suitable_for_analysis && (
          <Alert severity="info" sx={{ mb: 2 }}>
            <Typography variant="body2">
              ✅ Image quality confirmed suitable for preliminary assessment
            </Typography>
          </Alert>
        )}

        {/* Primary Diagnosis & Severity Section */}
        <SectionCard>
          <SectionHeader>
            <HealingIcon sx={{ mr: 1, color: 'primary.main' }} />
            <Typography variant="h5" sx={{ fontWeight: 700 }}>Initial Visual Assessment</Typography>
          </SectionHeader>
          
          {/* Preliminary Assessment Notice */}
          <Alert severity="info" sx={{ mb: 3, mt: 2 }}>
            <AlertTitle sx={{ fontWeight: 600 }}>Preliminary Assessment Only</AlertTitle>
            This is an initial visual assessment based on the image. Patient interaction is required for diagnostic confirmation.
          </Alert>
          
          {/* Clean Condition Display */}
          <Box sx={{ 
            backgroundColor: 'background.paper',
            borderRadius: 2,
            p: 3,
            mb: 3,
            border: '1px solid',
            borderColor: 'divider'
          }}>
            {/* Condition Name */}
            <Typography variant="overline" color="text.secondary" sx={{ fontWeight: 600, display: 'block', mb: 1 }}>
              Detected Condition
            </Typography>
            <Typography 
              variant="h4" 
              sx={{ 
                fontWeight: 700,
                color: 'text.primary',
                mb: 2,
                lineHeight: 1.2
              }}
            >
              {primary_diagnosis?.condition}
            </Typography>
            
            {/* Confidence */}
            <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 600, mb: 1 }}>
              Assessment Confidence:
            </Typography>
            <Typography variant="body1" sx={{ fontWeight: 600, color: 'text.primary' }}>
              {primary_diagnosis?.confidence}
            </Typography>
          </Box>

          {/* Assessment Summary */}
          <Box sx={{ 
            backgroundColor: 'success.light',
            borderRadius: 2,
            p: 2.5,
            mb: 2,
            border: '1px solid',
            borderColor: 'success.main'
          }}>
            <Typography variant="subtitle2" color="success.contrastText" sx={{ fontWeight: 600, mb: 1 }}>
              Key Finding
            </Typography>
            <Typography 
              variant="body1" 
              sx={{ 
                fontWeight: 600,
                lineHeight: 1.5,
                color: 'success.contrastText'
              }}
            >
              {primary_diagnosis?.assessment_summary}
            </Typography>
          </Box>
          
          {/* Detailed Reasoning */}
          <Box sx={{ 
            backgroundColor: 'background.paper',
            borderRadius: 2,
            p: 2.5,
            mb: 3,
            border: '1px solid',
            borderColor: 'divider'
          }}>
            <Typography variant="subtitle2" color="text.secondary" sx={{ fontWeight: 600, mb: 1 }}>
              Clinical Reasoning
            </Typography>
            <Typography 
              variant="body1" 
              sx={{ 
                lineHeight: 1.6,
                color: 'text.primary'
              }}
            >
              {primary_diagnosis?.detailed_reasoning}
            </Typography>
          </Box>
        </SectionCard>

        {/* Visual Evidence Section */}
        <SectionCard>
          <SectionHeader>
            <IconAvatar><FindInPageIcon /></IconAvatar>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>Visual Evidence</Typography>
          </SectionHeader>
          <CardContent sx={{ p: 3 }}>
            {visual_key_features?.length > 0 ? (
              <List>
                {visual_key_features?.map((feature, index) => (
                  <ListItem key={index} disableGutters>
                    <ListItemIcon sx={{ minWidth: 40 }}><ScienceIcon color="action" /></ListItemIcon>
                    <ListItemText primary={feature} primaryTypographyProps={{ fontWeight: 500 }} />
                  </ListItem>
                ))}
              </List>
            ) : (
              <Typography variant="body2" color="text.secondary" sx={{ fontStyle: 'italic' }}>
                No specific visual features identified
              </Typography>
            )}
          </CardContent>
        </SectionCard>

        {/* AI Peer Review Section */}
        {critical_review_of_initial_ai && (
          <SectionCard>
            <SectionHeader>
              <IconAvatar><RuleIcon /></IconAvatar>
              <Typography variant="h5" sx={{ fontWeight: 700 }}>AI Peer Review</Typography>
            </SectionHeader>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="overline" color="text.secondary">Stage 2 AI Evaluation</Typography>
              <Typography variant="h6" sx={{ fontWeight: 'bold', mb: 1 }}>
                {critical_review_of_initial_ai?.evaluation || 'Evaluation not available'}
              </Typography>
              <Typography variant="body1" sx={{ fontStyle: 'italic', color: 'text.secondary', mb: 3 }}>
                "{critical_review_of_initial_ai?.justification || 'Justification not available'}"
              </Typography>
              <Divider sx={{ my: 2 }} />
              <Typography variant="subtitle1" sx={{ fontWeight: 'bold', mb: 1 }}>
                Refined Differential Diagnoses
              </Typography>
              <List dense>
                {critical_review_of_initial_ai?.refined_differential_diagnoses?.map((diff, index) => (
                  <ListItem key={index} disableGutters>
                    <ListItemIcon sx={{ minWidth: 40 }}><HelpOutlineIcon color="action" /></ListItemIcon>
                    <ListItemText primary={diff} />
                  </ListItem>
                ))}
              </List>
            </CardContent>
          </SectionCard>
        )}
        
        {/* Final Clinical Notes */}
        <SectionCard>
          <SectionHeader>
            <IconAvatar><PlaylistAddCheckIcon /></IconAvatar>
                            <Typography variant="h5" sx={{ fontWeight: 700 }}>Clinical Notes</Typography>
          </SectionHeader>
          <CardContent sx={{ p: 3 }}>
            <Typography variant="body1">{final_clinical_notes}</Typography>
          </CardContent>
        </SectionCard>

      </Box>
    </Fade>
  );
};

const MedGemmaTreatmentPlan: React.FC<{ treatment: MedGemmaTreatment }> = ({ treatment }) => {
  const theme = useTheme();

  // Check if treatment is not valid due to diagnosis issues
  const cannotProvideTreatment = treatment.treatment_validity?.can_provide_treatment === false;
  const isPreventiveCareOnly = typeof treatment.topical_therapy?.first_line === 'string' && 
                             (treatment.topical_therapy.first_line.toLowerCase().includes('not applicable') ||
                              treatment.topical_therapy.first_line.toLowerCase().includes('standard skincare') ||
                              treatment.topical_therapy.first_line.toLowerCase().includes('normal skin'));

  // Handle cases where treatment cannot be provided
  if (cannotProvideTreatment) {
    return (
      <Slide direction="up" in timeout={800}>
        <ModernCard elevation={0}>
          <CardContent sx={{ p: 4 }}>
            <Alert 
              severity="info" 
              sx={{ mb: 3, p: 3 }}
              icon={<InfoIcon />}
            >
              <AlertTitle sx={{ fontWeight: 700, mb: 1 }}>
                Treatment Plan Status
              </AlertTitle>
              <Typography variant="body1">
                {treatment.treatment_validity?.reason}
              </Typography>
            </Alert>

            {/* Show adjunctive therapy if available */}
            {treatment.adjunctive_therapy?.skincare_routine && (
              <StyledAccordion defaultExpanded>
                <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                  <Box sx={{ display: 'flex', alignItems: 'center' }}>
                    <SpaIcon sx={{ mr: 2, color: 'info.main' }} />
                    <Typography variant="h6" sx={{ fontWeight: 600 }}>General Skincare</Typography>
                  </Box>
                </AccordionSummary>
                <AccordionDetails sx={{ pt: 0 }}>
                  <Typography variant="body1">
                    {typeof treatment.adjunctive_therapy.skincare_routine === 'object' && treatment.adjunctive_therapy.skincare_routine !== null
                      ? `Morning: ${treatment.adjunctive_therapy.skincare_routine.morning} | Evening: ${treatment.adjunctive_therapy.skincare_routine.evening}`
                      : treatment.adjunctive_therapy.skincare_routine}
                  </Typography>
                </AccordionDetails>
              </StyledAccordion>
            )}
          </CardContent>
        </ModernCard>
      </Slide>
    );
  }

  // Handle preventive care for normal skin
  if (isPreventiveCareOnly) {
    return (
      <Slide direction="up" in timeout={800}>
        <ModernCard elevation={0}>
          <CardContent sx={{ p: 4 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
              <GradientAvatar sx={{ mr: 2 }}>
                <CheckCircleIcon />
              </GradientAvatar>
              <Box>
                <Typography variant="h4" sx={{ fontWeight: 700, color: 'success.main' }}>
                  Preventive Care Plan
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Maintaining healthy skin
                </Typography>
              </Box>
            </Box>

            <Box sx={{ space: 2 }}>
              {treatment.adjunctive_therapy?.skincare_routine && (
                <StyledAccordion defaultExpanded>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <SpaIcon sx={{ mr: 2, color: 'success.main' }} />
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>Daily Skincare</Typography>
                    </Box>
                  </AccordionSummary>
                  <AccordionDetails sx={{ pt: 0 }}>
                    <Typography variant="body1">
                      {typeof treatment.adjunctive_therapy.skincare_routine === 'object' && treatment.adjunctive_therapy.skincare_routine !== null
                        ? `Morning: ${treatment.adjunctive_therapy.skincare_routine.morning} | Evening: ${treatment.adjunctive_therapy.skincare_routine.evening}`
                        : treatment.adjunctive_therapy.skincare_routine}
                    </Typography>
                  </AccordionDetails>
                </StyledAccordion>
              )}

              {treatment.adjunctive_therapy?.lifestyle_modifications && (
                <StyledAccordion>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <FitnessCenterIcon sx={{ mr: 2, color: 'success.main' }} />
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>Lifestyle</Typography>
                    </Box>
                  </AccordionSummary>
                  <AccordionDetails sx={{ pt: 0 }}>
                    <Typography variant="body1">
                      {treatment.adjunctive_therapy.lifestyle_modifications}
                    </Typography>
                  </AccordionDetails>
                </StyledAccordion>
              )}

              {treatment.follow_up_care?.monitoring_parameters && (
                <StyledAccordion>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      <ScheduleIcon sx={{ mr: 2, color: 'success.main' }} />
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>Follow-up</Typography>
                    </Box>
                  </AccordionSummary>
                  <AccordionDetails sx={{ pt: 0 }}>
                    <Typography variant="body1" sx={{ mb: 1 }}>
                      {treatment.follow_up_care.monitoring_parameters}
                    </Typography>
                    {treatment.follow_up_care.initial_follow_up && (
                      <Typography variant="body2" color="text.secondary">
                        <strong>Schedule:</strong> {treatment.follow_up_care.initial_follow_up}
                      </Typography>
                    )}
                  </AccordionDetails>
                </StyledAccordion>
              )}
            </Box>
          </CardContent>
        </ModernCard>
      </Slide>
    );
  }

  // Standard treatment plan for medical conditions (existing logic)
  return (
    <Slide direction="up" in timeout={800}>
      <ModernCard elevation={0}>
        <CardContent sx={{ p: 4 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 3 }}>
            <GradientAvatar sx={{ mr: 2 }}>
              <MedicalServicesIcon />
            </GradientAvatar>
            <Box>
              <Typography variant="h4" sx={{ fontWeight: 700, color: 'primary.main' }}>
                Treatment Plan
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Personalized medical recommendations
              </Typography>
            </Box>
          </Box>

          {/* Treatment Validity Confirmation */}
          {treatment.treatment_validity?.can_provide_treatment && (
            <Alert severity="success" sx={{ mb: 3 }}>
              <Typography variant="body2">
                ✅ {treatment.treatment_validity.reason}
              </Typography>
            </Alert>
          )}

          <Box sx={{ space: 2 }}>
            <StyledAccordion defaultExpanded>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <SpaIcon sx={{ mr: 2, color: 'success.main' }} />
                  <Typography variant="h6" sx={{ fontWeight: 600 }}>Topical Therapy</Typography>
                </Box>
              </AccordionSummary>
              <AccordionDetails sx={{ pt: 0 }}>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={6}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'success.main', mb: 1 }}>
                      First-Line Treatment:
                    </Typography>
                    <Typography variant="body1" sx={{ mb: 2 }}>
                      {typeof treatment.topical_therapy.first_line === 'object' && treatment.topical_therapy.first_line !== null
                        ? `${treatment.topical_therapy.first_line.medication} (${treatment.topical_therapy.first_line.concentration}) - ${treatment.topical_therapy.first_line.frequency}`
                        : treatment.topical_therapy.first_line}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={6}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'success.main', mb: 1 }}>
                      Alternative Option:
                    </Typography>
                    <Typography variant="body1" sx={{ mb: 2 }}>
                      {typeof treatment.topical_therapy.second_line === 'object' && treatment.topical_therapy.second_line !== null
                        ? `${treatment.topical_therapy.second_line.medication} (${treatment.topical_therapy.second_line.concentration}) - ${treatment.topical_therapy.second_line.frequency}`
                        : treatment.topical_therapy.second_line}
                    </Typography>
                  </Grid>
                  <Grid item xs={12}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'success.main', mb: 1 }}>
                      Application Instructions:
                    </Typography>
                    <Typography variant="body1">
                      {treatment.topical_therapy.application_instructions}
                    </Typography>
                  </Grid>
                </Grid>
              </AccordionDetails>
            </StyledAccordion>

            <StyledAccordion>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <HealingIcon sx={{ mr: 2, color: 'warning.main' }} />
                  <Typography variant="h6" sx={{ fontWeight: 600 }}>Systemic Therapy</Typography>
                </Box>
              </AccordionSummary>
              <AccordionDetails sx={{ pt: 0 }}>
                <Grid container spacing={2}>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'warning.main', mb: 1 }}>
                      Indication:
                    </Typography>
                    <Typography variant="body1">
                      {treatment.systemic_therapy.indication}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'warning.main', mb: 1 }}>
                      First-Line:
                    </Typography>
                    <Typography variant="body1">
                      {typeof treatment.systemic_therapy.first_line === 'object' && treatment.systemic_therapy.first_line !== null
                        ? `${treatment.systemic_therapy.first_line.medication} - ${treatment.systemic_therapy.first_line.dosing}`
                        : treatment.systemic_therapy.first_line}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'warning.main', mb: 1 }}>
                      Monitoring:
                    </Typography>
                    <Typography variant="body1">
                      {treatment.systemic_therapy.monitoring}
                    </Typography>
                  </Grid>
                </Grid>
              </AccordionDetails>
            </StyledAccordion>

            <StyledAccordion>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <LocalHospitalIcon sx={{ mr: 2, color: 'info.main' }} />
                  <Typography variant="h6" sx={{ fontWeight: 600 }}>Adjunctive Care & Monitoring</Typography>
                </Box>
              </AccordionSummary>
              <AccordionDetails sx={{ pt: 0 }}>
                <Grid container spacing={3}>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Skincare Routine:
                    </Typography>
                    <Typography variant="body1" sx={{ mb: 2 }}>
                      {typeof treatment.adjunctive_therapy.skincare_routine === 'object' && treatment.adjunctive_therapy.skincare_routine !== null
                        ? `Morning: ${treatment.adjunctive_therapy.skincare_routine.morning} | Evening: ${treatment.adjunctive_therapy.skincare_routine.evening}`
                        : treatment.adjunctive_therapy.skincare_routine}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Lifestyle Modifications:
                    </Typography>
                    <Typography variant="body1" sx={{ mb: 2 }}>
                      {treatment.adjunctive_therapy.lifestyle_modifications}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Cosmetic Considerations:
                    </Typography>
                    <Typography variant="body1" sx={{ mb: 2 }}>
                      {treatment.adjunctive_therapy.cosmetic_considerations}
                    </Typography>
                  </Grid>
                </Grid>
                
                <Divider sx={{ my: 3 }} />
                
                <Grid container spacing={2}>
                  <Grid item xs={12} md={3}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Follow-up:
                    </Typography>
                    <Typography variant="body2">
                      {treatment.follow_up_care.initial_follow_up}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Monitoring:
                    </Typography>
                    <Typography variant="body2">
                      {treatment.follow_up_care.monitoring_parameters}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Duration:
                    </Typography>
                    <Typography variant="body2">
                      {treatment.follow_up_care.duration_of_treatment}
                    </Typography>
                  </Grid>
                  <Grid item xs={12} md={3}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'info.main', mb: 1 }}>
                      Referral Criteria:
                    </Typography>
                    <Typography variant="body2">
                      {treatment.follow_up_care.referral_criteria}
                    </Typography>
                  </Grid>
                </Grid>
              </AccordionDetails>
            </StyledAccordion>

            {/* Active Agents Section */}
            {treatment?.active_agents && treatment?.active_agents?.length > 0 && (
              <StyledAccordion>
                <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                  <Box sx={{ display: 'flex', alignItems: 'center' }}>
                    <ScienceIcon sx={{ mr: 2, color: 'primary.main' }} />
                    <Box>
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>Active Ingredients</Typography>
                      <Typography variant="caption" color="text.secondary">
                        Specific molecules recommended for treatment
                      </Typography>
                    </Box>
                  </Box>
                </AccordionSummary>
                <AccordionDetails sx={{ pt: 0 }}>
                  <Box sx={{ mb: 2 }}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'primary.main', mb: 2 }}>
                      Recommended Active Compounds:
                    </Typography>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1.5 }}>
                      {treatment?.active_agents?.map((agent, index) => (
                        <Chip
                          key={index}
                          label={agent}
                          variant="filled"
                          color="primary"
                          sx={{
                            fontWeight: 600,
                            fontSize: '0.875rem',
                            '& .MuiChip-label': {
                              px: 2
                            }
                          }}
                        />
                      ))}
                    </Box>
                  </Box>
                  <Typography variant="body2" color="text.secondary" sx={{ fontStyle: 'italic' }}>
                    These specific molecular compounds have been identified for your treatment. 
                    You can use this information to find products containing these active ingredients.
                  </Typography>
                </AccordionDetails>
              </StyledAccordion>
            )}

            <StyledAccordion>
              <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <PsychologyIcon sx={{ mr: 2, color: 'secondary.main' }} />
                  <Typography variant="h6" sx={{ fontWeight: 600 }}>Patient Education</Typography>
                </Box>
              </AccordionSummary>
              <AccordionDetails sx={{ pt: 0 }}>
                <Grid container spacing={3}>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'secondary.main', mb: 2 }}>
                      Key Points
                    </Typography>
                    <List dense>
                      {treatment?.patient_education?.key_points?.map((point, index) => (
                        <ListItem key={index} disableGutters>
                          <ListItemIcon sx={{ minWidth: 24 }}>
                            <CheckCircleOutlineIcon color="secondary" fontSize="small" />
                          </ListItemIcon>
                          <ListItemText 
                            primary={point}
                            primaryTypographyProps={{ variant: 'body2' }}
                          />
                        </ListItem>
                      ))}
                    </List>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'error.main', mb: 2 }}>
                      Warning Signs
                    </Typography>
                    <List dense>
                      {treatment?.patient_education?.warning_signs?.map((sign, index) => (
                        <ListItem key={index} disableGutters>
                          <ListItemIcon sx={{ minWidth: 24 }}>
                            <HelpOutlineIcon color="error" fontSize="small" />
                          </ListItemIcon>
                          <ListItemText 
                            primary={sign}
                            primaryTypographyProps={{ variant: 'body2' }}
                          />
                        </ListItem>
                      ))}
                    </List>
                  </Grid>
                  <Grid item xs={12} md={4}>
                    <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'success.main', mb: 1 }}>
                      Prognosis:
                    </Typography>
                    <Typography variant="body1">
                      {treatment.patient_education.prognosis}
                    </Typography>
                  </Grid>
                </Grid>
              </AccordionDetails>
            </StyledAccordion>
          </Box>
        </CardContent>
      </ModernCard>
    </Slide>
  );
};

export const AnalysisResults: React.FC<{ result: AnalysisResult }> = ({ result }) => {
  const theme = useTheme();
  const [showChat, setShowChat] = React.useState(false);
  const [treatmentData, setTreatmentData] = React.useState<MedGemmaTreatment | null>(null);
  const [refinedDiagnosis, setRefinedDiagnosis] = React.useState<any>(null);
  
  // Initialize treatment data from result or stored data
  React.useEffect(() => {
    console.log('🧬 AnalysisResults - Initializing with result:', {
      hasTreatment: !!result.medgemma_treatment,
      treatmentKeys: result.medgemma_treatment ? Object.keys(result.medgemma_treatment) : 'none'
    });
    
    if (result.medgemma_treatment) {
      setTreatmentData(result.medgemma_treatment);
    }
  }, [result]);
  
  if (!result) return null;

  const hasChatbotQuestions = result.chatbot_questions?.available === true;

  const handleInteractiveDiagnosisComplete = (refinedDiag: any, treatmentRecommendations?: any) => {
    console.log('🧬 AnalysisResults - Received refined diagnosis:', refinedDiag);
    console.log('🧬 AnalysisResults - Received treatment recommendations:', treatmentRecommendations);
    console.log('🧬 AnalysisResults - Treatment data type:', typeof treatmentRecommendations);
    console.log('🧬 AnalysisResults - Treatment data keys:', treatmentRecommendations ? Object.keys(treatmentRecommendations) : 'null');
    console.log('🧬 AnalysisResults - Treatment structure validation:', {
      isObject: typeof treatmentRecommendations === 'object' && treatmentRecommendations !== null,
      hasTopicalTherapy: !!treatmentRecommendations?.topical_therapy,
      hasSystemicTherapy: !!treatmentRecommendations?.systemic_therapy,
      topicalTherapyStructure: treatmentRecommendations?.topical_therapy ? Object.keys(treatmentRecommendations.topical_therapy) : 'missing'
    });
    
    setRefinedDiagnosis(refinedDiag);
    if (treatmentRecommendations) {
      console.log('🧬 AnalysisResults - Setting treatment data:', treatmentRecommendations);
      setTreatmentData(treatmentRecommendations);
    } else {
      console.log('❌ AnalysisResults - No treatment recommendations provided');
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: { xs: 1, sm: 1.5, md: 2 }, px: { xs: 0.5, sm: 1, md: 2 } }}>
      <Fade in timeout={500}>
        <Box sx={{ textAlign: 'center', mb: { xs: 1, sm: 1.5, md: 2 } }}>
          <Typography variant="h3" sx={{ fontWeight: 'bold', mb: 0.5, fontSize: { xs: '1.8rem', sm: '2.2rem', md: '3rem' } }}>
            Skin Analysis Complete
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Review your detailed AI-powered dermatological assessment.
          </Typography>
        </Box>
      </Fade>

      {/* Analyzed Image Section */}
      {result.originalImage && (
        <Fade in timeout={600}>
          <SectionCard sx={{ mb: 2 }}>
            <SectionHeader>
              <IconAvatar><PhotoCameraBackIcon /></IconAvatar>
              <Typography variant="h5" sx={{ fontWeight: 700 }}>Your Analyzed Image</Typography>
            </SectionHeader>
            <CardContent sx={{ p: { xs: 1, sm: 1.5, md: 2 }, display: 'flex', justifyContent: 'center' }}>
              <Box
                component="img"
                src={`data:image/jpeg;base64,${result.originalImage}`}
                alt="Your analyzed skin"
                sx={{
                  maxWidth: '100%',
                  maxHeight: { xs: 300, md: 500 },
                  borderRadius: 2,
                  boxShadow: '0 8px 24px rgba(0,0,0,0.12)',
                  border: `1px solid ${theme.palette.divider}`,
                }}
              />
            </CardContent>
          </SectionCard>
        </Fade>
      )}

      {/* Stage 1: Foundational AI Analysis */}
      <Slide direction="up" in timeout={600}>
        <SectionCard>
            <SectionHeader>
                <IconAvatar sx={{ background: 'linear-gradient(135deg, #1976d2 0%, #42a5f5 100%)' }}>
                  <Typography variant="h6" sx={{ fontWeight: 'bold', color: 'white' }}>1</Typography>
                </IconAvatar>
                <Box>
                  <Typography variant="h5" sx={{ fontWeight: 700 }}>Stage 1: Foundational Analysis</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Initial machine learning model assessment based on image features
                  </Typography>
                </Box>
            </SectionHeader>
            <CardContent sx={{ p: { xs: 1.5, sm: 2, md: 2.5 } }}>
                {result?.conditions?.length > 0 ? (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <CheckCircleIcon sx={{ color: 'success.main', fontSize: 28 }} />
                        <Box>
                            <Typography variant="subtitle1" sx={{ fontWeight: 600, color: 'success.main' }}>
                                Foundation Model Analysis Complete
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                                Initial assessment completed successfully. Proceeding to advanced AI evaluation for detailed analysis.
                            </Typography>
                        </Box>
                    </Box>
                ) : (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <InfoIcon sx={{ color: 'info.main', fontSize: 28 }} />
                        <Box>
                            <Typography variant="subtitle1" sx={{ fontWeight: 600, color: 'info.main' }}>
                                Foundation Model Processing
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                                Initial assessment requires additional analysis. Advanced AI evaluation will provide detailed insights.
                            </Typography>
                        </Box>
                    </Box>
                )}
            </CardContent>
        </SectionCard>
      </Slide>

      {/* Stage 2: Advanced AI Diagnosis */}
      {result.medgemma_diagnosis && (
        <Slide direction="up" in timeout={700}>
          <SectionCard sx={{ my: 4 }}>
            <SectionHeader>
              <IconAvatar sx={{ background: 'linear-gradient(135deg, #7b1fa2 0%, #9c27b0 100%)' }}>
                <Typography variant="h6" sx={{ fontWeight: 'bold', color: 'white' }}>2</Typography>
              </IconAvatar>
              <Box>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>Stage 2: Initial Visual Assessment</Typography>
                <Typography variant="body2" color="text.secondary">
                  AI performs preliminary visual assessment - patient interaction required for diagnostic confirmation
                </Typography>
              </Box>
            </SectionHeader>
            <CardContent sx={{ p: 0 }}>
              <MedGemmaDiagnosisDetails diagnosis={result.medgemma_diagnosis} />
            </CardContent>
          </SectionCard>
        </Slide>
      )}

      {/* Stage 3: Interactive Refinement */}
      {hasChatbotQuestions && !showChat && (
        <Box sx={{ my: 4, textAlign: 'center' }}>
          <Slide direction="up" in timeout={800}>
            <SectionCard>
              <SectionHeader>
                <IconAvatar sx={{ background: 'linear-gradient(135deg, #f57c00 0%, #ff9800 100%)' }}>
                  <Typography variant="h6" sx={{ fontWeight: 'bold', color: 'white' }}>3</Typography>
                </IconAvatar>
                <Box>
                  <Typography variant="h5" sx={{ fontWeight: 700 }}>Stage 3: Diagnostic Refinement</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Answer targeted questions to confirm the diagnosis with your specific symptoms and history
                  </Typography>
                </Box>
              </SectionHeader>
              <CardContent sx={{ p: 4, textAlign: 'center' }}>
                <Typography color="text.secondary" sx={{ mb: 3 }}>
                  Help our AI confirm the diagnosis by answering targeted questions about your symptoms, medical history, and condition specifics.
                </Typography>
                <Button variant="contained" size="large" color="primary" onClick={() => setShowChat(true)}>
                  Start Interactive Q&A
                </Button>
              </CardContent>
            </SectionCard>
          </Slide>
        </Box>
      )}

      {/* The Chatbot Component Itself */}
      {showChat && hasChatbotQuestions && result.chatbot_questions && (
          <InteractiveDiagnosis 
              sessionId={result.chatbot_questions.session_id!}
              initialQuestions={result.chatbot_questions.questions!}
              initialReasoning={result.chatbot_questions.overall_reasoning || result.chatbot_questions.reasoning}
              onComplete={handleInteractiveDiagnosisComplete}
          />
      )}



      {/* Stage 4: Treatment Plan - Now shows after interactive diagnosis */}
      {(() => { console.log('🧬 AnalysisResults - Rendering treatment section, treatmentData:', treatmentData); return null; })()}
      {treatmentData && (
        <Slide direction="up" in timeout={900}>
          <SectionCard sx={{ my: 4 }}>
            <SectionHeader>
              <IconAvatar sx={{ background: 'linear-gradient(135deg, #388e3c 0%, #4caf50 100%)' }}>
                <Typography variant="h6" sx={{ fontWeight: 'bold', color: 'white' }}>4</Typography>
              </IconAvatar>
              <Box>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>Stage 4: Treatment Plan</Typography>
                <Typography variant="body2" color="text.secondary">
                  Personalized medical recommendations based on confirmed diagnosis
                </Typography>
              </Box>
            </SectionHeader>
            <CardContent sx={{ p: 0 }}>
              <MedGemmaTreatmentPlan treatment={treatmentData} />
            </CardContent>
          </SectionCard>
        </Slide>
      )}


      
    </Container>
  );
};