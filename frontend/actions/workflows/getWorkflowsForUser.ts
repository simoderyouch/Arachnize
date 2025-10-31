"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function getWorkflowsForUser() {
  try {
    const apiClient = await getAuthenticatedApiClient();
    const response = await apiClient.getWorkflows();
    

    console.log("✅ Fetched workflows:", response);
    return response;
  } catch (error) {
    console.error("Error fetching workflows:", error);
    return null;
  }
}
