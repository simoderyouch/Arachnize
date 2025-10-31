import { auth } from "@clerk/nextjs/server";
import React from "react";
import Editor from "../../_components/Editor";
import { getAuthenticatedApiClient } from "@/lib/api/server";

async function WorkflowEditorPage({
  params,
}: {
  params: Promise<{ workflowId: string }>;
}) {
  const { workflowId } = await params;

  const { userId } = await auth();

  if (!userId) {
    return <div>Unauthenticated</div>;
  }

  try {
    const apiClient = await getAuthenticatedApiClient();
    const workflow = await apiClient.getWorkflow(workflowId);
    
    if (!workflow) {
      return <div>Workflow not found</div>;
    }

    return <Editor workflow={workflow} />;
  } catch (error) {
    console.error("Error fetching workflow:", error);
    return <div>Error loading workflow</div>;
  }
}

export default WorkflowEditorPage;
