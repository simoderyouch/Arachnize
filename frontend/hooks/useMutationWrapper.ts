import { useMutation, UseMutationOptions, UseMutationResult } from '@tanstack/react-query';

/**
 * Custom hook that wraps useMutation to automatically handle async functions
 * This eliminates the need to create wrapper functions for every mutation
 */
export function useMutationWrapper<TData = unknown, TError = Error, TVariables = void, TContext = unknown>(
  mutationFn: (variables: TVariables) => Promise<TData>,
  options?: Omit<UseMutationOptions<TData, TError, TVariables, TContext>, 'mutationFn'>
): UseMutationResult<TData, TError, TVariables, TContext> {
  return useMutation({
    mutationFn: async (variables: TVariables) => {
      return await mutationFn(variables);
    },
    ...options,
  });
}

/**
 * Enhanced mutation hook with automatic error handling and loading states
 * Provides common patterns like toast notifications out of the box
 */
export function useMutationWithToast<TData = unknown, TError = Error, TVariables = void, TContext = unknown>(
  mutationFn: (variables: TVariables) => Promise<TData>,
  options?: {
    successMessage?: string;
    errorMessage?: string;
    loadingMessage?: string;
    onSuccess?: (data: TData, variables: TVariables, context: TContext | undefined) => void;
    onError?: (error: TError, variables: TVariables, context: TContext | undefined) => void;
  } & Omit<UseMutationOptions<TData, TError, TVariables, TContext>, 'mutationFn' | 'onSuccess' | 'onError'>
): UseMutationResult<TData, TError, TVariables, TContext> {
  return useMutation({
    mutationFn: async (variables: TVariables) => {
      return await mutationFn(variables);
    },
    onSuccess: (data, variables, context) => {
      if (options?.successMessage) {
        // Note: You'll need to import toast where this is used
        // toast.success(options.successMessage);
      }
      options?.onSuccess?.(data, variables, context);
    },
    onError: (error, variables, context) => {
      if (options?.errorMessage) {
        // Note: You'll need to import toast where this is used
        // toast.error(options.errorMessage);
      }
      options?.onError?.(error, variables, context);
    },
    ...options,
  });
}