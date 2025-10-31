import { flowToExecutionPlan } from "@/lib/workflow/executionPlan";

/**
 * Helper functions for workflow operations that need execution plan validation
 */

export async function validateAndCreateExecutionPlan(flowDefinition: string) {
  const flow = JSON.parse(flowDefinition);
  const result = flowToExecutionPlan(flow.nodes, flow.edges);

  if (result.error) {
    throw new Error("Flow definition not valid");
  }

  if (!result.executionPlan) {
    throw new Error("Something went wrong, No execution plan generated");
  }

  return result.executionPlan;
}