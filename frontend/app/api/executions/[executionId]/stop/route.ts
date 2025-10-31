import { NextRequest, NextResponse } from "next/server";
import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function POST(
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
    
    // Stop execution
    await apiClient.stopExecution(executionId);

    return NextResponse.json({
      success: true,
      message: "Execution stopped successfully"
    });

  } catch (error: any) {
    console.error("Failed to stop execution:", error);
    return NextResponse.json(
      { 
        error: "Failed to stop execution",
        details: error.message 
      },
      { status: 500 }
    );
  }
}

