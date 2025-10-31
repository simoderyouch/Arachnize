"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";
import { revalidatePath } from "next/cache";

export async function updateWorkFlow({
  id,
  definition,
}: {
  id: string;
  definition: string;
}) {
  const apiClient = await getAuthenticatedApiClient();
  // Get workflow to check current status
  const workflow = await apiClient.getWorkflow(id);

  if (!workflow) {
    throw new Error("Workflow not found");
  }

  if (workflow.status !== "DRAFT") {
    throw new Error("Workflow is not draft");
  }

  // Update workflow definition
  await apiClient.updateWorkflow(id, {
    definition,
  });

  revalidatePath("/workflows");
}
