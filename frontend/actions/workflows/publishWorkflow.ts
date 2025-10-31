"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";
import { validateAndCreateExecutionPlan } from "@/lib/workflow-helpers";
import { revalidatePath } from "next/cache";

export async function publishWorkflow({
  id,
  flowDefinition,
}: {
  id: string;
  flowDefinition: string;
}) {
  // Validate and create execution plan
  const executionPlan = await validateAndCreateExecutionPlan(flowDefinition);

  const apiClient = await getAuthenticatedApiClient();
  // Update workflow with definition, execution plan, and published status
  await apiClient.updateWorkflow(id, {
    definition: flowDefinition,
    execution_plan: JSON.stringify(executionPlan),
    status: "PUBLISHED",
  });

  revalidatePath(`/workflow/editor/${id}`);
}

export async function unPublishWorkflow(id: string) {
  const apiClient = await getAuthenticatedApiClient();
  // Get workflow to check current status
  const workflow = await apiClient.getWorkflow(id);
  
  if (!workflow) {
    throw new Error("Workflow not found");
  }

  if (workflow.status !== "PUBLISHED") {
    throw new Error("Workflow is not published");
  }

  // Update workflow to draft status
  await apiClient.updateWorkflow(id, {
    status: "DRAFT",
  });

  revalidatePath(`/workflow/editor/${id}`);
}