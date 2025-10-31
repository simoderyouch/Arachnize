"use server";

import { symmetricEncrypt } from "@/lib/credential";
import {
  createCredentialSchema,
  createCredentialSchemaType,
} from "@/schema/credential";
import { getAuthenticatedApiClient } from "@/lib/api/server";
import { revalidatePath } from "next/cache";

export async function getUserCredentials() {
  const apiClient = await getAuthenticatedApiClient();
  return apiClient.getCredentials();
}

export async function createCredential(form: createCredentialSchemaType) {
  const { success, data } = createCredentialSchema.safeParse(form);

  if (!success) {
    throw new Error("Invalid form data");
  }

  // For now, keep encryption in frontend until backend implements it
  const encryptedValue = symmetricEncrypt(data.value);

  const apiClient = await getAuthenticatedApiClient();
  const result = await apiClient.createCredential(data.name, encryptedValue);

  if (!result) {
    throw new Error("Failed to create credential");
  }
  
  revalidatePath("/credentials");
}

export async function deleteCredential(id: string) {
  const apiClient = await getAuthenticatedApiClient();
  await apiClient.deleteCredential(id);
  revalidatePath("/credentials");
}
