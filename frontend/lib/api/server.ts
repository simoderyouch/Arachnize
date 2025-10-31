"use server";

import { auth } from "@clerk/nextjs/server";
import { ApiClient } from "./client";

/**
 * Get authenticated API client for server actions
 * This ensures all server actions use the same authentication method
 */
export async function getAuthenticatedApiClient() {
  const { getToken } = await auth();
  return new ApiClient(
    process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
    getToken
  );
}