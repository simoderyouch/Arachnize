"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function getWorkflow(workflowId: string) {
  try {
    const apiClient = await getAuthenticatedApiClient();
    const workflow = await apiClient.getWorkflow(workflowId);
    
    if (!workflow) {
      return null;
    }
    
    return workflow;
  } catch (error) {
    console.error("Error fetching workflow:", error);
    return null;
  }
}

