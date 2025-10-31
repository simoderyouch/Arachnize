import { NextRequest, NextResponse } from "next/server";
import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { workflowId, priority = 'NORMAL' } = body;

    if (!workflowId) {
      return NextResponse.json(
        { error: "workflowId is required" },
        { status: 400 }
      );
    }

    const apiClient = await getAuthenticatedApiClient();
    
    // Execute the workflow using Redis background jobs
    const execution = await apiClient.executeWorkflowAsync(workflowId, priority);

    if (!execution) {
      return NextResponse.json(
        { error: "Failed to queue execution" },
        { status: 500 }
      );
    }

    return NextResponse.json({
      success: true,
      executionId: execution.execution_id,
      status: execution.status,
      message: "Workflow execution queued successfully"
    });

  } catch (error: any) {
    console.error("Workflow execution failed:", error);
    return NextResponse.json(
      { 
        error: "Failed to start workflow execution",
        details: error.message 
      },
      { status: 500 }
    );
  }
}