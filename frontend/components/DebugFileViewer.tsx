import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Alert,
  CircularProgress,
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
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  Badge,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid
} from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Refresh as RefreshIcon,
  Delete as DeleteIcon,
  CleaningServices as CleaningServicesIcon,
  Visibility as ViewIcon,
  Description as FileIcon,
  Schedule as ScheduleIcon,
  FilePresent as FilePresentIcon,
  GetApp as DownloadIcon,
  Close as CloseIcon
} from '@mui/icons-material';
import apiService from '../services/api';

interface DebugFile {
  filename: string;
  date: string;
  time: string;
  type: string;
  size: number;
  modified: string;
  display_name: string;
}

const StyledPaper = styled(Paper)(({ theme }) => ({
  padding: theme.spacing(3),
  marginBottom: theme.spacing(2),
  background: `linear-gradient(135deg, ${theme.palette.background.paper} 0%, ${theme.palette.grey[50]} 100%)`,
  border: `1px solid ${theme.palette.divider}`,
  borderRadius: theme.spacing(2),
}));

const FileTypeChip = styled(Chip)(({ theme }) => ({
  fontWeight: 600,
  textTransform: 'capitalize',
}));

const DebugContent = styled(Box)(({ theme }) => ({
  fontFamily: 'Monaco, Consolas, "Lucida Console", monospace',
  fontSize: '12px',
  backgroundColor: theme.palette.grey[900],
  color: theme.palette.common.white,
  padding: theme.spacing(2),
  borderRadius: theme.spacing(1),
  overflow: 'auto',
  maxHeight: '70vh',
  whiteSpace: 'pre-wrap',
  wordBreak: 'break-word'
}));

export const DebugFileViewer: React.FC = () => {
  const [debugFiles, setDebugFiles] = useState<DebugFile[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<DebugFile | null>(null);
  const [fileContent, setFileContent] = useState<string>('');
  const [viewDialogOpen, setViewDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [cleanupDialogOpen, setCleanupDialogOpen] = useState(false);
  const [cleanupDays, setCleanupDays] = useState(7);
  const [typeFilter, setTypeFilter] = useState<string>('all');

  useEffect(() => {
    fetchDebugFiles();
  }, []);

  const fetchDebugFiles = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiService.listDebugFiles();
      if (response.success && response.data) {
        setDebugFiles(response.data.files || []);
      } else {
        setError('Failed to fetch debug files');
      }
    } catch (error: any) {
      setError(error.message || 'Failed to fetch debug files');
    } finally {
      setLoading(false);
    }
  };

  const handleViewFile = async (file: DebugFile) => {
    setSelectedFile(file);
    setLoading(true);
    try {
      const response = await apiService.getDebugFileContent(file.filename);
      if (response.success && response.data) {
        setFileContent(response.data.content);
        setViewDialogOpen(true);
      } else {
        setError('Failed to load file content');
      }
    } catch (error: any) {
      setError(error.message || 'Failed to load file content');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteFile = async () => {
    if (!selectedFile) return;
    
    setLoading(true);
    try {
      const response = await apiService.deleteDebugFile(selectedFile.filename);
      if (response.success) {
        setSuccess(`File ${selectedFile.filename} deleted successfully`);
        setDeleteDialogOpen(false);
        setSelectedFile(null);
        fetchDebugFiles();
      } else {
        setError('Failed to delete file');
      }
    } catch (error: any) {
      setError(error.message || 'Failed to delete file');
    } finally {
      setLoading(false);
    }
  };

  const handleCleanupFiles = async () => {
    setLoading(true);
    try {
      const response = await apiService.cleanupDebugFiles({ days: cleanupDays });
      if (response.success && response.data) {
        setSuccess(`Cleaned up ${response.data.deleted_count} files older than ${cleanupDays} days`);
        setCleanupDialogOpen(false);
        fetchDebugFiles();
      } else {
        setError('Failed to cleanup files');
      }
    } catch (error: any) {
      setError(error.message || 'Failed to cleanup files');
    } finally {
      setLoading(false);
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDateTime = (dateStr: string, timeStr: string): string => {
    const year = '20' + dateStr.substring(0, 2);
    const month = dateStr.substring(2, 4);
    const day = dateStr.substring(4, 6);
    const hour = timeStr.substring(0, 2);
    const minute = timeStr.substring(2, 4);
    const second = timeStr.substring(4, 6);
    
    return `${year}-${month}-${day} ${hour}:${minute}:${second}`;
  };

  const getFileTypeColor = (type: string): "primary" | "secondary" | "success" | "error" | "warning" | "info" => {
    switch (type) {
      case 'diagnosis': return 'primary';
      case 'treatment': return 'success';
      case 'chatbot': return 'info';
      default: return 'secondary';
    }
  };

  const filteredFiles = typeFilter === 'all' 
    ? debugFiles 
    : debugFiles.filter(file => file.type === typeFilter);

  const fileTypes = ['all', ...Array.from(new Set(debugFiles.map(file => file.type)))];

  return (
    <Box>
      <StyledPaper>
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
          <Typography variant="h5" component="h2" fontWeight="bold">
            🐛 Debug File Viewer
          </Typography>
          <Box display="flex" gap={1}>
            <FormControl size="small" sx={{ minWidth: 120 }}>
              <InputLabel>Filter by Type</InputLabel>
              <Select
                value={typeFilter}
                label="Filter by Type"
                onChange={(e) => setTypeFilter(e.target.value)}
              >
                {fileTypes.map(type => (
                  <MenuItem key={type} value={type}>
                    {type === 'all' ? 'All Types' : type.replace('_', ' ').toUpperCase()}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <Button
              variant="outlined"
              startIcon={<CleaningServicesIcon />}
              onClick={() => setCleanupDialogOpen(true)}
              color="warning"
            >
              Cleanup
            </Button>
            <Button
              variant="contained"
              startIcon={<RefreshIcon />}
              onClick={fetchDebugFiles}
              disabled={loading}
            >
              Refresh
            </Button>
          </Box>
        </Box>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {success && (
          <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess(null)}>
            {success}
          </Alert>
        )}

        <Typography variant="body2" color="text.secondary" mb={2}>
          View and manage debug response files from MedGemma pipeline. Total files: {filteredFiles.length}
        </Typography>

        {loading && (
          <Box display="flex" justifyContent="center" p={3}>
            <CircularProgress />
          </Box>
        )}

        {!loading && (
          <TableContainer component={Paper} elevation={2}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>File</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Date & Time</TableCell>
                  <TableCell>Size</TableCell>
                  <TableCell align="center">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {filteredFiles.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={5} align="center">
                      <Typography color="text.secondary">
                        No debug files found
                      </Typography>
                    </TableCell>
                  </TableRow>
                ) : (
                  filteredFiles.map((file) => (
                    <TableRow key={file.filename} hover>
                      <TableCell>
                        <Box display="flex" alignItems="center" gap={1}>
                          <FileIcon color="primary" />
                          <Typography variant="body2" fontFamily="monospace">
                            {file.filename}
                          </Typography>
                        </Box>
                      </TableCell>
                      <TableCell>
                        <FileTypeChip 
                          label={file.type.replace('_', ' ')} 
                          color={getFileTypeColor(file.type)}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {formatDateTime(file.date, file.time)}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {formatFileSize(file.size)}
                        </Typography>
                      </TableCell>
                      <TableCell align="center">
                        <Box display="flex" gap={1} justifyContent="center">
                          <Tooltip title="View Content">
                            <IconButton 
                              size="small" 
                              color="primary"
                              onClick={() => handleViewFile(file)}
                            >
                              <ViewIcon />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Delete File">
                            <IconButton 
                              size="small" 
                              color="error"
                              onClick={() => {
                                setSelectedFile(file);
                                setDeleteDialogOpen(true);
                              }}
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
        )}
      </StyledPaper>

      {/* View File Dialog */}
      <Dialog 
        open={viewDialogOpen} 
        onClose={() => setViewDialogOpen(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          <Box display="flex" justifyContent="space-between" alignItems="center">
            <Typography variant="h6">
              Debug File: {selectedFile?.filename}
            </Typography>
            <IconButton onClick={() => setViewDialogOpen(false)}>
              <CloseIcon />
            </IconButton>
          </Box>
        </DialogTitle>
        <DialogContent>
          {selectedFile && (
            <Box mb={2}>
              <Grid container spacing={2}>
                <Grid item xs={6}>
                  <Typography variant="body2" color="text.secondary">
                    <strong>Type:</strong> {selectedFile.type.replace('_', ' ').toUpperCase()}
                  </Typography>
                </Grid>
                <Grid item xs={6}>
                  <Typography variant="body2" color="text.secondary">
                    <strong>Size:</strong> {formatFileSize(selectedFile.size)}
                  </Typography>
                </Grid>
                <Grid item xs={12}>
                  <Typography variant="body2" color="text.secondary">
                    <strong>Date:</strong> {formatDateTime(selectedFile.date, selectedFile.time)}
                  </Typography>
                </Grid>
              </Grid>
            </Box>
          )}
          <DebugContent>
            {fileContent}
          </DebugContent>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setViewDialogOpen(false)}>
            Close
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialogOpen} onClose={() => setDeleteDialogOpen(false)}>
        <DialogTitle>Confirm Deletion</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to delete the file "{selectedFile?.filename}"?
            This action cannot be undone.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleDeleteFile} 
            color="error" 
            variant="contained"
            disabled={loading}
          >
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* Cleanup Dialog */}
      <Dialog open={cleanupDialogOpen} onClose={() => setCleanupDialogOpen(false)}>
        <DialogTitle>Cleanup Old Debug Files</DialogTitle>
        <DialogContent>
          <Typography mb={2}>
            Delete all debug files older than the specified number of days.
          </Typography>
          <TextField
            label="Days"
            type="number"
            value={cleanupDays}
            onChange={(e) => setCleanupDays(Math.max(1, parseInt(e.target.value) || 1))}
            fullWidth
            inputProps={{ min: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCleanupDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleCleanupFiles} 
            color="warning" 
            variant="contained"
            disabled={loading}
          >
            Cleanup Files
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default DebugFileViewer; 