/**
 * API client for the Multi-Agent AI Research Platform.
 * Communicates with the FastAPI backend.
 */

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
export const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/api/v1';

export interface TaskListItem {
  task_id: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  query_preview: string;
  step_count: number;
  created_at: string;
  completed_at: string | null;
}

export interface AgentRun {
  id: string;
  agent_name: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'SKIPPED';
  duration_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  error: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface TaskStatus {
  task_id: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  step_count: number;
  query_preview: string;
  current_agent: string | null;
  agent_runs: AgentRun[];
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface SubmitTaskPayload {
  query: string;
  options?: Record<string, any>;
}

export interface TaskCreatedResponse {
  task_id: string;
  status: string;
  estimated_duration_seconds: number;
  stream_url: string;
}

export interface Citation {
  url: string;
  title: string;
  retrieved_at: string;
  snippet: string;
  domain: string;
}

export interface Report {
  report_id: string;
  task_id: string;
  content: {
    summary: string;
    sections: Array<{ heading: string; content: string }>;
    document?: string;
    markdown?: string;
    html?: string;
    metadata?: Record<string, any>;
  };
  citations: Citation[];
  quality_score: number;
  generated_at: string;
}

export const apiClient = {
  /**
   * Submit a new research task
   */
  async submitTask(payload: SubmitTaskPayload): Promise<TaskCreatedResponse> {
    const response = await fetch(`${API_BASE_URL}/tasks`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || `Failed to submit task (Status: ${response.status})`);
    }

    return response.json();
  },

  /**
   * List research tasks
   */
  async listTasks(status?: string, limit = 50, offset = 0): Promise<TaskListItem[]> {
    const queryParams = new URLSearchParams();
    if (status) queryParams.append('status', status);
    queryParams.append('limit', limit.toString());
    queryParams.append('offset', offset.toString());

    const response = await fetch(`${API_BASE_URL}/tasks?${queryParams.toString()}`);
    if (!response.ok) {
      throw new Error(`Failed to list tasks: ${response.statusText}`);
    }
    return response.json();
  },

  /**
   * Get task status and run history
   */
  async getTask(taskId: string): Promise<TaskStatus> {
    const response = await fetch(`${API_BASE_URL}/tasks/${taskId}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch task ${taskId}: ${response.statusText}`);
    }
    return response.json();
  },

  /**
   * Get report for a completed task
   */
  async getReport(taskId: string): Promise<Report> {
    const response = await fetch(`${API_BASE_URL}/reports/${taskId}`);
    if (!response.ok) {
      throw new Error(`Failed to fetch report for task ${taskId}: ${response.statusText}`);
    }
    return response.json();
  },

  /**
   * Health check endpoint
   */
  async healthCheck(): Promise<{ status: string }> {
    const response = await fetch(`${API_BASE_URL}/health`);
    if (!response.ok) {
      throw new Error(`Health check failed: ${response.statusText}`);
    }
    return response.json();
  },

  /**
   * Get the WS stream URL for a task
   */
  getStreamUrl(taskId: string): string {
    // Stripping /api/v1 from base if present to match the websocket routing prefix
    const base = WS_BASE_URL.replace(/\/api\/v1$/, '');
    return `${base}/api/v1/ws/tasks/${taskId}/stream`;
  }
};
