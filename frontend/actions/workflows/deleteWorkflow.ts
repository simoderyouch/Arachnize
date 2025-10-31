"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";
import { revalidatePath } from "next/cache";

export async function deleteWorkflow(workflowId: string) {
  const apiClient = await getAuthenticatedApiClient();
  await apiClient.deleteWorkflow(workflowId);
  revalidatePath("/workflows");
}