"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import NextTopLoader from "nextjs-toploader";
import React, { useMemo, memo } from "react";
import { ApiProvider } from "@/lib/api";

// Create QueryClient with optimized settings
const createQueryClient = () => new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      gcTime: 10 * 60 * 1000, // 10 minutes (formerly cacheTime)
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export const AppProviders = memo(function AppProviders({ children }: { children: React.ReactNode }) {
  // Use useMemo to prevent QueryClient recreation on re-renders
  const queryClient = useMemo(() => createQueryClient(), []);

  return (
    <QueryClientProvider client={queryClient}>
      <NextTopLoader 
        color="#10b981" 
        showSpinner={false}
        height={3}
        easing="ease"
        speed={200}
        shadow="0 0 10px #10b981,0 0 5px #10b981"
      />
      <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
        <ApiProvider>
          {children}
        </ApiProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
});