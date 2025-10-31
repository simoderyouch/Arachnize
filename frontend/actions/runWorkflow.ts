"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";
import { revalidatePath } from "next/cache";

export async function runWorkflow(form: {
  workflowId: string;
  flowDefinition?: string;
  priority?: 'LOW' | 'NORMAL' | 'HIGH' | 'URGENT';
}) {
  const { workflowId, flowDefinition, priority = 'NORMAL' } = form;
  
  if (!workflowId) {
    throw new Error("workflowId is required");
  }

  try {
    const apiClient = await getAuthenticatedApiClient();
    
    if (flowDefinition) {
      try {
        // Parse and validate the flow definition
        const flow = JSON.parse(flowDefinition);
        
        await apiClient.updateWorkflow(workflowId, {
          definition: flowDefinition,
        });
      } catch (error) {
        console.error("Flow definition validation error:", error);
        throw new Error("Invalid workflow definition");
      }
    }

    // Execute the workflow using Redis background jobs
    console.log("Executing workflow:", { workflowId, priority });
    const execution = await apiClient.executeWorkflowAsync(workflowId, priority);
    
    console.log("Execution response:", execution);

    if (!execution) {
      console.error("No execution response received");
      throw new Error("Failed to queue execution - no response from server");
    }

    // Validate execution response structure
    if (!execution.data) {
      console.error("Invalid execution response structure:", execution);
      throw new Error("Invalid execution response - missing data field");
    }

    // Get execution_id from the response
    const executionId = execution.data.execution_id;
    const jobId = execution.data.job_id;
    
    console.log("Extracted IDs:", { executionId, jobId });

    if (!executionId || executionId === 'undefined' || executionId === 'null') {
      console.error("Invalid execution ID:", { executionId, fullResponse: execution });
      throw new Error(`Invalid execution ID received: ${executionId}`);
    }

    // Revalidate relevant paths (non-blocking for caller)
    revalidatePath("/workflows");
    revalidatePath(`/workflow/runs/${workflowId}`);

    // Return identifiers so the client can navigate immediately
    return { executionId, workflowId };
  } catch (error: any) {
    
    console.error("Workflow execution failed:", {
      error: error.message,
      stack: error.stack,
      workflowId,
      priority
    });
    throw new Error(error.message || "Something went wrong during workflow execution");
  }
}
