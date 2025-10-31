"use client";

import React, { createContext, useContext, ReactNode, useMemo, memo } from 'react';
import { useAuth } from "@clerk/nextjs";
import { apiClient, ApiClient } from './client';

interface ApiContextType {
  workflows: {
    getAll: () => Promise<any[]>;
    getById: (id: string) => Promise<any>;
    create: (data: { name: string; description?: string; definition: string }) => Promise<any>;
    update: (id: string, data: any) => Promise<any>;
    delete: (id: string) => Promise<void>;
    execute: (id: string) => Promise<any>;
    duplicate: (id: string, name: string, description?: string) => Promise<any>;
    publish: (id: string) => Promise<void>;
    schedule: (id: string, cron: string) => Promise<void>;
  };
  executions: {
    getById: (id: string) => Promise<any>;
    getByWorkflow: (workflowId: string, skip?: number, limit?: number) => Promise<any[]>;
    getWithPhases: (id: string) => Promise<any>;
    getLogs: (id: string) => Promise<any[]>;
    getPhaseDetails: (phaseId: string) => Promise<any>;
    stop: (id: string) => Promise<void>;
  };
  analytics: {
    getPeriods: () => Promise<any[]>;
    getStats: (period?: string) => Promise<any>;
    getExecutionStats: (period?: string) => Promise<any>;
  };
  credentials: {
    getAll: () => Promise<any[]>;
    create: (name: string, value: string) => Promise<any>;
    delete: (id: string) => Promise<void>;
  };
  internal: {
    triggerCron: () => Promise<any>;
  };
}

const ApiContext = createContext<ApiContextType | null>(null);

interface ApiProviderProps {
  children: ReactNode;
}

export const ApiProvider = memo(function ApiProvider({ children }: ApiProviderProps) {
  const { getToken, isLoaded } = useAuth();
  
  // Create authenticated API client with stable memoization
  const authenticatedApiClient = useMemo(() => {
    return new ApiClient(
      process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
      // Only pass getToken if auth is loaded, otherwise pass undefined
      isLoaded ? getToken : undefined
    );
  }, [getToken, isLoaded]);

  // Memoize the entire API object to prevent recreation
  const api: ApiContextType = useMemo(() => ({
    workflows: {
      getAll: () => authenticatedApiClient.getWorkflows(),
      getById: (id: string) => authenticatedApiClient.getWorkflow(id),
      create: (data) => authenticatedApiClient.createWorkflow(data),
      update: (id: string, data: any) => authenticatedApiClient.updateWorkflow(id, data),
      delete: (id: string) => authenticatedApiClient.deleteWorkflow(id),
      execute: (id: string) => authenticatedApiClient.executeWorkflowAsync(id, 'NORMAL'),
      duplicate: (id: string, name: string, description?: string) => 
        authenticatedApiClient.duplicateWorkflow(id, name, description),
      publish: (id: string) => authenticatedApiClient.publishWorkflow(id),
      schedule: (id: string, cron: string) => authenticatedApiClient.scheduleWorkflow(id, cron),
    },
    executions: {
      getById: (id: string) => authenticatedApiClient.getExecution(id),
      getByWorkflow: (workflowId: string, skip = 0, limit = 50) => 
        authenticatedApiClient.getWorkflowExecutions(workflowId, skip, limit),
      getWithPhases: (id: string) => authenticatedApiClient.getExecutionWithPhases(id),
      getLogs: (id: string) => authenticatedApiClient.getExecutionLogs(id),
      getPhaseDetails: (phaseId: string) => authenticatedApiClient.getPhaseDetails(phaseId),
      stop: (id: string) => authenticatedApiClient.stopExecution(id),
    },
    analytics: {
      getPeriods: () => authenticatedApiClient.getAnalyticsPeriods(),
      getStats: (period = "30d") => authenticatedApiClient.getAnalyticsStats(period),
      getExecutionStats: (period = "30d") => authenticatedApiClient.getExecutionStats(period),
    },
    credentials: {
      getAll: () => authenticatedApiClient.getCredentials(),
      create: (name: string, value: string) => authenticatedApiClient.createCredential(name, value),
      delete: (id: string) => authenticatedApiClient.deleteCredential(id),
    },
    internal: {
      triggerCron: () => authenticatedApiClient.triggerCronJobs(),
    },
  }), [authenticatedApiClient]);

  return (
    <ApiContext.Provider value={api}>
      {children}
    </ApiContext.Provider>
  );
});

export function useApi(): ApiContextType {
  const context = useContext(ApiContext);
  if (!context) {
    throw new Error('useApi must be used within an ApiProvider');
  }
  return context;
}

// Convenience hooks for specific domains
export function useWorkflowsApi() {
  return useApi().workflows;
}

export function useExecutionsApi() {
  return useApi().executions;
}

export function useAnalyticsApi() {
  return useApi().analytics;
}

export function useCredentialsApi() {
  return useApi().credentials;
}