import React, { createContext, useContext, useState, useEffect, useMemo } from 'react';
import { ThemeProvider as MuiThemeProvider, createTheme, responsiveFontSizes } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

type ThemeMode = 'light' | 'dark';
type ThemeContextType = {
  mode: ThemeMode;
  toggleTheme: () => void;
};

const ThemeContext = createContext<ThemeContextType>({
  mode: 'light',
  toggleTheme: () => {},
});

export const useThemeContext = () => useContext(ThemeContext);

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Get saved theme preference from localStorage or use system preference
  const getInitialMode = (): ThemeMode => {
    const savedMode = localStorage.getItem('themeMode') as ThemeMode;
    if (savedMode && ['light', 'dark'].includes(savedMode)) {
      return savedMode;
    }
    
    // Use system preference as fallback
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  };

  const [mode, setMode] = useState<ThemeMode>(getInitialMode);

  // Listen for system theme changes
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');
    const handleChange = (e: MediaQueryListEvent) => {
      if (!localStorage.getItem('themeMode')) {
        setMode(e.matches ? 'dark' : 'light');
      }
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, []);

  // Save theme preference to localStorage
  useEffect(() => {
    localStorage.setItem('themeMode', mode);
    
    // Update meta theme-color on theme change
    const metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (metaThemeColor) {
      metaThemeColor.setAttribute(
        'content', 
        mode === 'dark' ? '#1e293b' : '#008B8B'
      );
    }
  }, [mode]);

  // Toggle between light and dark mode
  const toggleTheme = () => {
    setMode(prevMode => (prevMode === 'light' ? 'dark' : 'light'));
  };

  // Create theme object
  const theme = useMemo(() => {
    const baseTheme = createTheme({
      palette: {
        mode,
        primary: {
          main: '#008B8B', // Teal color for DermaDetectAI
          light: mode === 'dark' ? '#00BEBE' : '#00AFAF',
          dark: mode === 'dark' ? '#005C5C' : '#006666',
          contrastText: '#fff',
        },
        secondary: {
          main: '#805AD5', // Purple color for accents
          light: mode === 'dark' ? '#C4A8FF' : '#B794F4', 
          dark: mode === 'dark' ? '#6B46C1' : '#553C9A',
          contrastText: '#fff',
        },
        background: {
          default: mode === 'dark' ? '#0f172a' : '#f7fafc',
          paper: mode === 'dark' ? '#1e293b' : '#fff',
        },
        text: {
          primary: mode === 'dark' ? '#f8fafc' : '#1a202c',
          secondary: mode === 'dark' ? '#cbd5e1' : '#4a5568',
        },
      },
      typography: {
        fontFamily: 'Inter, system-ui, sans-serif',
        button: {
          textTransform: 'none',
          fontWeight: 600,
        },
        h1: {
          fontWeight: 700,
        },
        h2: {
          fontWeight: 700,
        },
        h3: {
          fontWeight: 600,
        },
      },
      shape: {
        borderRadius: 8,
      },
      components: {
        MuiButton: {
          styleOverrides: {
            root: {
              borderRadius: 50, // Rounded buttons
              padding: '10px 20px', // More padding for better touch targets
              minHeight: '48px', // Minimum height for touch targets
            },
          },
        },
        MuiIconButton: {
          styleOverrides: {
            root: {
              padding: 12, // Larger touch target for icon buttons
            },
          },
        },
        MuiTouchRipple: {
          defaultProps: {
            center: false, // Make ripple effect start from touch point
          },
        },
        MuiMenu: {
          styleOverrides: {
            paper: {
              marginTop: 8, // Adds space between trigger and menu
            },
          },
        },
        MuiInputBase: {
          styleOverrides: {
            root: {
              fontSize: 16, // Prevents iOS zooming on input focus
            },
          },
        },
        MuiPaper: {
          styleOverrides: {
            root: {
              backgroundImage: 'none', // Remove the background image in dark mode
            },
          },
        },
      },
    });

    return responsiveFontSizes(baseTheme);
  }, [mode]);

  return (
    <ThemeContext.Provider value={{ mode, toggleTheme }}>
      <MuiThemeProvider theme={theme}>
        <CssBaseline />
        {children}
      </MuiThemeProvider>
    </ThemeContext.Provider>
  );
}; 