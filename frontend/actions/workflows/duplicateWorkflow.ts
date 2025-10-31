"use server";

import {
  createWorkflowShema,
  duplicateWorkflowSchemaType,
} from "@/schema/workflows";
import { getAuthenticatedApiClient } from "@/lib/api/server";
import { redirect } from "next/navigation";

export async function duplicateWorkflow(form: duplicateWorkflowSchemaType) {
  const { success, data } = createWorkflowShema.safeParse(form);
  if (!success) {
    throw new Error("Invalid form data");
  }

  const apiClient = await getAuthenticatedApiClient();
  const result = await apiClient.duplicateWorkflow(
    form.workflowId,
    data.name,
    data.description
  );

  if (!result) {
    throw new Error("Failed to duplicate workflow");
  }

  redirect("/workflows");
}
