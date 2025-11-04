# API Configuration

This folder contains the centralized API configuration for DermaDetectAISkinAI.

## Switching Between Environments

To switch between local development and production backends, edit `src/config/api.ts`:

### For Production (DigitalOcean GPU Backend)
```typescript
export const API_CONFIG = {
  PRODUCTION_URL: 'http://159.203.62.54:8000',
  LOCAL_URL: 'http://localhost:8000',
  CURRENT_ENV: 'production', // ← Set to 'production'
};
```

### For Local Development
```typescript
export const API_CONFIG = {
  PRODUCTION_URL: 'http://159.203.62.54:8000',
  LOCAL_URL: 'http://localhost:8000',
  CURRENT_ENV: 'local', // ← Set to 'local'
};
```

### For Different Production Server
```typescript
export const API_CONFIG = {
  PRODUCTION_URL: 'http://your-new-server:8000', // ← Change this URL
  LOCAL_URL: 'http://localhost:8000',
  CURRENT_ENV: 'production',
};
```

## Environment Variables (Optional)

You can also use environment variables by creating a `.env` file:

```bash
REACT_APP_API_URL=http://159.203.62.54:8000
REACT_APP_API_ENV=production
```

Then update `api.ts` to use:
```typescript
const PRODUCTION_URL = process.env.REACT_APP_API_URL || 'http://159.203.62.54:8000';
const CURRENT_ENV = process.env.REACT_APP_API_ENV || 'production';
```

## All Components Updated

The following components now use this centralized configuration:
- ✅ `src/services/api.ts`
- ✅ `src/api/skinAnalysisApi.ts`
- ✅ `src/hooks/useSystemMetrics.ts`

Any new API calls should use:
- `getApiBaseUrl()` for the base URL
- `buildApiUrl(endpoint)` for full URLs
- `API_ENDPOINTS` constants for endpoint paths 