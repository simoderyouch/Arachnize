// API configuration
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(public status: number, message: string, public response?: any) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * Centralized API client for FastAPI backend
 */
class ApiClient {
  private baseUrl: string;
  private getToken?: () => Promise<string | null>;

  constructor(baseUrl: string = API_BASE_URL, tokenProvider?: () => Promise<string | null>) {
    this.baseUrl = baseUrl;
    this.getToken = tokenProvider;
  }

  /**
   * Get authentication headers
   */
  private async getAuthHeaders(): Promise<Record<string, string>> {
    if (!this.getToken) {
      // For SSR or when auth is not loaded yet, return empty headers
      // This allows the API client to be created without throwing errors
      return {};
    }
    
    const token = await this.getToken();
    if (!token) {
      // During auth loading or when not authenticated, return empty headers
      return {};
    }

    console.log("API Client - using token:", token);
    
    return {
      "Authorization": `Bearer ${token}`
    };
  }

  /**
   * Make HTTP request with proper error handling
   */
  private async makeRequest<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    
    // Get authentication headers
    const authHeaders = await this.getAuthHeaders();
    
    const response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...authHeaders,
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      let errorMessage = `HTTP ${response.status}`;
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch {
        // If JSON parsing fails, try to get text, but clone the response first
        try {
          const responseClone = response.clone();
          errorMessage = await responseClone.text() || errorMessage;
        } catch {
          // If both fail, use the default error message
          errorMessage = `HTTP ${response.status}: ${response.statusText}`;
        }
      }
      throw new ApiError(response.status, errorMessage, response);
    }

    return response.json();
  }

  // Workflow API methods
  async getWorkflows(): Promise<any> {
    return this.makeRequest(`/api/workflows/`);
  }

  async getWorkflow(workflowId: string): Promise<any> {
    const response = await this.makeRequest(`/api/workflows/${workflowId}`) as any;
    return response.data || response;
  }

  async createWorkflow(workflowData: {
    name: string;
    description?: string;
    definition: string;
  }): Promise<any> {
    const response = await this.makeRequest(`/api/workflows/`, {
      method: "POST",
      body: JSON.stringify(workflowData),
    }) as any;
    return response.data || response;
  }

  async updateWorkflow(
    workflowId: string,
    updateData: {
      name?: string;
      description?: string;
      definition?: string;
      status?: string;
      cron?: string;
      execution_plan?: string;
    }
  ): Promise<any> {
    const response = await this.makeRequest(`/api/workflows/${workflowId}`, {
      method: "PUT",
      body: JSON.stringify(updateData),
    }) as any;
    return response.data || response;
  }

  async deleteWorkflow(workflowId: string): Promise<void> {
    return this.makeRequest(`/api/workflows/${workflowId}`, {
      method: "DELETE",
    });
  }

 

  /**
   * Validate execution plan on frontend before sending to backend
   */
  private validateExecutionPlan(nodes: any[], edges: any[]) {
    try {
      // Import the validation logic dynamically to avoid issues
      const { flowToExecutionPlan } = require('@/lib/workflow/executionPlan');
      return flowToExecutionPlan(nodes, edges);
    } catch (error) {
      console.error("Failed to load validation:", error);
      // If validation fails to load, return success to allow backend to handle
      return { executionPlan: [] };
    }
  }

  async duplicateWorkflow(
    workflowId: string,
    newName: string,
    newDescription?: string
  ): Promise<any> {
    return this.makeRequest(`/api/workflows/${workflowId}/duplicate`, {
      method: "POST",
      body: JSON.stringify({
        name: newName,
        description: newDescription,
      }),
    });
  }

  async publishWorkflow(workflowId: string): Promise<void> {
    return this.makeRequest(`/api/workflows/${workflowId}/publish`, {
      method: "POST",
    });
  }

  async scheduleWorkflow(workflowId: string, cronExpression: string): Promise<void> {
    return this.makeRequest(`/api/workflows/${workflowId}/schedule?cron=${encodeURIComponent(cronExpression)}`, {
      method: "POST",
    });
  }

  // Execution API methods
  async getExecution(executionId: string): Promise<any> {
    return this.makeRequest(`/api/executions/${executionId}`);
  }

  async getWorkflowExecutions(workflowId: string, skip = 0, limit = 10): Promise<any[]> {
    return this.makeRequest(`/api/executions/workflow/${workflowId}?skip=${skip}&limit=${limit}`);
  }

  async getExecutionWithPhases(executionId: string): Promise<any> {
    
    if (!executionId || executionId === 'undefined' || executionId === 'null' || executionId.trim() === '') {
      const error = `Invalid execution ID: ${executionId}`;
      throw new Error(error);
    }
    
    try {
      const result = await this.makeRequest(`/api/executions/${executionId}/phases`);
      return result;
    } catch (error) {
      console.error("API Client - getExecutionWithPhases - failed:", {
        executionId,
        error: error instanceof Error ? error.message : error
      });
      throw error;
    }
  }

  async getExecutionLogs(executionId: string): Promise<any[]> {
    return this.makeRequest(`/api/executions/${executionId}/logs`);
  }

  async getPhaseDetails(phaseId: string): Promise<any> {
    return this.makeRequest(`/api/executions/phases/${phaseId}`);
  }


  async stopExecution(executionId: string): Promise<void> {
    return this.makeRequest(`/api/executions/${executionId}/stop`, {
      method: "POST",
    });
  }

  // Analytics API methods
  async getAnalyticsPeriods(): Promise<any[]> {
    return this.makeRequest(`/api/analytics/periods`);
  }

  async getAnalyticsStats(period = "30d"): Promise<any> {
    return this.makeRequest(`/api/analytics/stats?period=${period}`);
  }

  async getExecutionStats(period = "30d"): Promise<any> {
    return this.makeRequest(`/api/analytics/execution-stats?period=${period}`);
  }

  // Credentials API methods
  async getCredentials(): Promise<any[]> {
    return this.makeRequest(`/api/credentials/`);
  }

  async createCredential(name: string, value: string): Promise<any> {
    return this.makeRequest(`/api/credentials/`, {
      method: "POST",
      body: JSON.stringify({
        name,
        value,
      }),
    });
  }

  async deleteCredential(credentialId: string): Promise<void> {
    return this.makeRequest(`/api/credentials/${credentialId}`, {
      method: "DELETE",
    });
  }

  // Internal API methods (for cron jobs)
  async triggerCronJobs(): Promise<any> {
    return this.makeRequest(`/api/executions/cron`);
  }

  /**
   * Execute workflow asynchronously using Redis job queue
   */
  async executeWorkflowAsync(
    workflowId: string, 
    priority: 'LOW' | 'NORMAL' | 'HIGH' | 'URGENT' = 'NORMAL'
  ): Promise<any> {
    
    try {
      const response = await this.makeRequest(`/api/executions/workflow/${workflowId}/execute-async`, {
        method: 'POST',
        body: JSON.stringify({ priority })
      }) as any;
      
      
      if (!response) {
        throw new Error("No response received from execute-async endpoint");
      }
      
      // Return the full response so we can access both response.data and response.success
      return response;
    } catch (error) {
      console.error("API Client: executeWorkflowAsync failed", {
        workflowId,
        priority,
        error: error instanceof Error ? error.message : error
      });
      throw error;
    }
  }

  /**
   * Get execution status
   */
  async getExecutionStatus(executionId: string): Promise<any> {
    const response = await this.makeRequest(`/api/executions/${executionId}/status`) as any;
    return response.data || response;
  }

  /**
   * Get execution progress
   */
  async getExecutionProgress(executionId: string): Promise<any> {
    const response = await this.makeRequest(`/api/executions/${executionId}/progress`) as any;
    return response.data || response;
  }

  /**
   * Cancel execution
   */
  async cancelExecution(executionId: string): Promise<any> {
    const response = await this.makeRequest(`/api/executions/${executionId}/cancel`, {
      method: 'POST'
    }) as any;
    return response.data || response;
  }

  /**
   * Get queue statistics
   */
  async getQueueStats(): Promise<any> {
    const response = await this.makeRequest('/api/executions/queue/stats') as any;
    return response.data || response;
  }
}

// Export the class and singleton instance
export { ApiClient };
export const apiClient = new ApiClient();
export { ApiError };
export default apiClient;