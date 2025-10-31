// Re-export everything from the new API structure
export { ApiProvider, useApi, useWorkflowsApi, useExecutionsApi, useAnalyticsApi, useCredentialsApi } from './provider';
export { apiClient, ApiError } from './client';
export type { default as ApiClient } from './client';