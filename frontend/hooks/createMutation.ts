import { useMutation, UseMutationOptions, UseMutationResult } from '@tanstack/react-query';

/**
 * Factory function to create mutation hooks with consistent patterns
 * This approach allows you to define mutations once and reuse them
 */
export function createMutation<TData = unknown, TError = Error, TVariables = void, TContext = unknown>(
  mutationFn: (variables: TVariables) => Promise<TData>,
  defaultOptions?: Omit<UseMutationOptions<TData, TError, TVariables, TContext>, 'mutationFn'>
) {
  return function useMutationHook(
    options?: Omit<UseMutationOptions<TData, TError, TVariables, TContext>, 'mutationFn'>
  ): UseMutationResult<TData, TError, TVariables, TContext> {
    return useMutation({
      mutationFn: async (variables: TVariables) => {
        return await mutationFn(variables);
      },
      ...defaultOptions,
      ...options,
    });
  };
}

// Example usage:
// export const useRunWorkflow = createMutation(runWorkflow, {
//   onSuccess: () => toast.success("Execution Started"),
//   onError: () => toast.error("Something went wrong"),
// });