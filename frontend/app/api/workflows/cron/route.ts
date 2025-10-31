import { NextRequest } from "next/server";

export async function GET(request: NextRequest) {
  // Redirect to FastAPI backend
  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  
  try {
    const response = await fetch(`${backendUrl}/api/executions/cron`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
      },
    });

    const data = await response.json();
    return Response.json(data, { status: response.status });
  } catch (error) {
    console.error("Error calling FastAPI backend:", error);
    return Response.json(
      { error: "Backend service unavailable" }, 
      { status: 503 }
    );
  }
}
