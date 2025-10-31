"use server";

import { redirect } from "next/navigation";
import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function createWorkflow(data: { name: string; description?: string }) {
  const apiClient = await getAuthenticatedApiClient();
  const workflow = await apiClient.createWorkflow({
    name: data.name,
    description: data.description,
    definition: JSON.stringify({
      nodes: [],
      edges: [],
      viewport: { x: 0, y: 0, zoom: 1 }
    }),
  });

  redirect(`/workflow/editor/${workflow.id}`);
}
