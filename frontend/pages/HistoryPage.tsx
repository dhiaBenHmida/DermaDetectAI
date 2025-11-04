import React, { useState, useEffect } from 'react';
import { 
  Container, 
  Typography, 
  Paper, 
  Box, 
  CircularProgress, 
  IconButton,
  Chip,
  Button,
  useTheme,
  Alert,
  Grid,
  Card,
  CardContent,
  CardMedia,
  CardActions
} from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { ArrowBack, Visibility, Logout } from '@mui/icons-material';
import apiService from '../services/api';
import { 
  MedGemmaDiagnosis, 
  MedGemmaTreatment, 
  SkinCondition 
} from '../services/api';

interface AnalysisHistoryItem {
  id: number;
  user_id: string;
  created_at: string;
  summary: string;
  face_detected: boolean;
  num_conditions: number;
  originalImage?: string;
  medgemma_diagnosis?: MedGemmaDiagnosis;
  medgemma_treatment?: MedGemmaTreatment;
  conditions: SkinCondition[];
  skin_type?: string;
  skin_tone?: string;
}

const HistoryPage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const [historyData, setHistoryData] = useState<AnalysisHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Check authentication
    const token = localStorage.getItem('auth_token');
    if (!token) {
      navigate('/login');
      return;
    }

    // Fetch history data
    const fetchHistoryData = async () => {
      try {
        setLoading(true);
        // Get current user ID (if available)
        const userId = localStorage.getItem('user_id');
        console.log('PERSISTENCE DEBUG - Fetching history with userId:', userId || 'No user ID (will fetch all)');
        
        // Fetch all history data - no need to filter by userId as we now support anonymous users
        const response = await apiService.getAnalysisHistory();
        
        if (response.success && response.data) {
          // Directly use the data array from the response
          setHistoryData(response.data);
          console.log('History data loaded:', response.data.length, 'records');
        } else {
          setError(response.error || 'Failed to load analysis history');
          // Set empty array to show empty state
          setHistoryData([]);
        }
      } catch (err) {
        console.error('Error fetching history:', err);
        setError('An error occurred while fetching analysis history');
        // Set empty array to show empty state
        setHistoryData([]);
      } finally {
        setLoading(false);
      }
    };

    fetchHistoryData();
  }, [navigate]);

  const handleLogout = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user_role');
    navigate('/login');
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const truncateSummary = (summary: string, maxLength = 100) => {
    if (summary.length <= maxLength) return summary;
    return summary.substring(0, maxLength) + '...';
  };

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 8 }}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box sx={{ display: 'flex', alignItems: 'center' }}>
          <IconButton 
            onClick={() => navigate('/')} 
            color="primary" 
            sx={{ mr: 2 }}
            aria-label="back to home"
          >
            <ArrowBack />
          </IconButton>
          <Typography variant="h4" component="h1" fontWeight="bold" color="primary">
            Analysis History
          </Typography>
        </Box>
        <Button 
          variant="outlined" 
          color="primary" 
          startIcon={<Logout />}
          onClick={handleLogout}
        >
          Logout
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 4 }}>
          {error}
        </Alert>
      )}

      <Paper 
        elevation={2} 
        sx={{ 
          p: 3, 
          borderRadius: theme.shape.borderRadius * 2,
          background: `linear-gradient(145deg, ${theme.palette.background.paper} 0%, ${theme.palette.primary.dark}05 100%)` 
        }}
      >
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : historyData.length === 0 ? (
          <Typography variant="body1" color="text.secondary" align="center" sx={{ py: 4 }}>
            No analysis history found
          </Typography>
        ) : (
          <Grid container spacing={3}>
                {historyData.map((item) => (
              <Grid item xs={12} sm={6} md={4} key={item.id}>
                <Card 
                  sx={{ 
                    height: '100%', 
                    display: 'flex', 
                    flexDirection: 'column',
                    cursor: 'pointer',
                    transition: 'all 0.3s ease',
                    '&:hover': {
                      transform: 'translateY(-4px)',
                      boxShadow: theme.shadows[8]
                    }
                  }}
                  onClick={() => navigate(`/analysis/${item.id}`)}
                >
                  {item.originalImage && (
                    <CardMedia
                      component="img"
                      height="200"
                      image={`data:image/jpeg;base64,${item.originalImage}`}
                      alt={`Analysis ${item.id}`}
                      sx={{ 
                        objectFit: 'cover',
                        borderBottom: `1px solid ${theme.palette.divider}`
                      }}
                    />
                  )}
                  <CardContent sx={{ flexGrow: 1, p: 2 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                      <Typography variant="h6" component="h3" fontWeight="bold">
                        Analysis #{item.id}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {formatDate(item.created_at)}
                      </Typography>
                    </Box>
                    
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 2, minHeight: '2.5em' }}>
                      {truncateSummary(item.summary, 80)}
                    </Typography>
                    
                    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                      <Chip 
                        label={item.face_detected ? "Face Detected" : "No Face"} 
                        color={item.face_detected ? "success" : "error"}
                        size="small"
                      />
                      {item.num_conditions > 0 && (
                        <Chip 
                          label={`${item.num_conditions} Condition${item.num_conditions > 1 ? 's' : ''}`} 
                          color="primary"
                          size="small"
                        />
                      )}
                    </Box>
                  </CardContent>
                  
                  <CardActions sx={{ p: 2, pt: 0 }}>
                    <Button 
                      variant="outlined" 
                      fullWidth 
                      startIcon={<Visibility />}
                      onClick={(e) => {
                        e.stopPropagation();
                        navigate(`/analysis/${item.id}`);
                      }}
                    >
                      View Details
                    </Button>
                  </CardActions>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Paper>
    </Container>
  );
};

export { HistoryPage }; 