"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function getWorkflowExecutionWithPhases(executionId: string) {
  if (!executionId || executionId === 'undefined' || executionId === 'null') {
    throw new Error("Invalid execution ID provided");
  }
  const apiClient = await getAuthenticatedApiClient();
  const result = await apiClient.getExecutionWithPhases(executionId);
  return result;
}

// Removed: job_id-based lookup (IDs unified to execution_id)

export async function getWorkflowPhaseDetails(phaseId: string) {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getPhaseDetails(phaseId);
}

export async function getWorkflowExecutions(workflowId: string , skip : number, limit : number) {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getWorkflowExecutions(workflowId, skip, limit);
}

export async function getExecutionLogs(executionId: string) {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getExecutionLogs(executionId);
}

export async function stopWorkflowExecution(executionId: string) {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.stopExecution(executionId);
}