"use server";

import { getAuthenticatedApiClient } from "@/lib/api/server";

export async function getPeriods() {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getAnalyticsPeriods();
}

export async function getStatsCardsValue(period: string = "30d") {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getAnalyticsStats(period);
}

export async function getWorkflowExecutionsStats(period: string = "30d") {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getExecutionStats(period);
}
