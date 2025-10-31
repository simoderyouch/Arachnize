import { NextRequest, NextResponse } from "next/server";
import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function GET(
  request: NextRequest,
  { params }: { params: { executionId: string } }
) {
  try {
    const { executionId } = params;

    if (!executionId) {
      return NextResponse.json(
        { error: "executionId is required" },
        { status: 400 }
      );
    }

    const apiClient = await getAuthenticatedApiClient();
    
    // Get execution status
    const status = await apiClient.getExecutionStatus(executionId);

    if (!status) {
      return NextResponse.json(
        { error: "Execution not found" },
        { status: 404 }
      );
    }

    return NextResponse.json(status);

  } catch (error: any) {
    console.error("Failed to get execution status:", error);
    return NextResponse.json(
      { 
        error: "Failed to get execution status",
        details: error.message 
      },
      { status: 500 }
    );
  }
}

