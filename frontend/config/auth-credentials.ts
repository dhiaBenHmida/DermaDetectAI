/**
 * Development Authentication Credentials
 * FOR DEVELOPMENT/TESTING ONLY - DO NOT USE IN PRODUCTION
 * 
 * These credentials are for development and testing purposes.
 * In production, users should be created through proper admin interfaces.
 */

export const DEV_CREDENTIALS = {
  SUPER_ADMIN: {
    email: 'bigdaddy@DermaDetectAI.com',
    password: 'bigdaddy123',
    role: 'super_admin',
    permissions: 'Full system access, can manage all users'
  },
  
  ADMIN: {
    email: 'admin@DermaDetectAI.com', 
    password: 'DermaDetectAIadmin2025',
    role: 'admin',
    permissions: 'Can manage doctors, view all analyses'
  }
} as const;

/**
 * Quick login helper for development
 * Usage: Use these credentials in the login form during development
 */
export const getDevCredentials = (role: 'super_admin' | 'admin') => {
  return role === 'super_admin' ? DEV_CREDENTIALS.SUPER_ADMIN : DEV_CREDENTIALS.ADMIN;
};

// API Endpoints for Doctor and Password Management
export const MANAGEMENT_ENDPOINTS = {
  // Doctor Creation
  CREATE_DOCTOR: '/api/admin/doctors/create',
  
  // Password Management - Initial Setup
  SET_DOCTOR_PASSWORD: '/api/admin/doctors/{doctor_id}/set-password',
  SET_USER_PASSWORD: '/api/super-admin/users/{user_id}/set-password',
  
  // Password Management - Updates
  UPDATE_DOCTOR_PASSWORD: '/api/admin/doctors/{doctor_id}/password',
  UPDATE_USER_PASSWORD: '/api/super-admin/users/{user_id}/password',
  
  // Self-Service Password Change
  DOCTOR_CHANGE_OWN_PASSWORD: '/api/doctor/password'
} as const;

// Doctor Creation Data Structure
export const DOCTOR_CREATION_TEMPLATE = {
  email: "doctor@DermaDetectAI.com",
  password: "secure_password123",
  first_name: "John",
  last_name: "Doe", 
  specialization: "Dermatology",
  license_number: "MD123456",
  phone: "+216-XX-XXX-XXX",
  address_line1: "123 Medical Street",
  address_line2: "Suite 100",
  city: "Tunis",
  state_province: "Tunis", 
  postal_code: "1000",
  country: "Tunisia",
  can_access_all_analyses: false
} as const; 