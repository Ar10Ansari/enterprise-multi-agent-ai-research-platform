import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { useNotifications } from '../context/NotificationContext';
import { NewTaskForm } from '../components/NewTaskForm';
import { TaskTerminal } from '../components/TaskTerminal';
import type { TerminalLog } from '../components/TaskTerminal';
import { ReportViewer } from '../components/ReportViewer';
import { LangGraphVisualizer } from '../components/telemetry/LangGraphVisualizer';
import { ToolCallsViewer } from '../components/telemetry/ToolCallsViewer';
import { MemoryInspector } from '../components/telemetry/MemoryInspector';
import { DocumentUpload } from '../components/workspace/DocumentUpload';
import { KnowledgeBase } from '../components/workspace/KnowledgeBase';
import { Button } from '../components/ui/Button';
import { Tabs } from '../components/ui/Tabs';
import { exportReportToPdf } from '../components/report/PdfExportHelper';
import { apiClient } from '../api/client';
import type { TaskStatus, Report } from '../api/client';
import { Play, BookOpen, Terminal, Network, Cpu, Download } from 'lucide-react';

export const Workspace: React.FC = () => {
  const { showToast } = useToast();
  const { addNotification } = useNotifications();
  const [searchParams, setSearchParams] = useSearchParams();
  const urlTaskId = searchParams.get('taskId');

  // Tabs states
  const [activeTab, setActiveTab] = useState<string>('solver'); // 'solver' | 'kb'
  const [activeTelemetryTab, setActiveTelemetryTab] = useState<string>('terminal'); // 'terminal' | 'graph' | 'tools' | 'memory'
  
  // Custom document list refresh
  const [kbRefreshCount, setKbRefreshCount] = useState(0);

  // Core task states
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [terminalLogs, setTerminalLogs] = useState<TerminalLog[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // WebSocket ref
  const wsRef = useRef<WebSocket | null>(null);

  const handleNewTaskView = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setActiveTaskId(null);
    setTaskStatus(null);
    setReport(null);
    setTerminalLogs([]);
  }, []);

  const handleSelectTask = useCallback(async (taskId: string) => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setActiveTaskId(taskId);
    setReport(null);
    setTerminalLogs([]);

    try {
      const statusData = await apiClient.getTask(taskId);
      setTaskStatus(statusData);

      if (statusData.status === 'COMPLETED') {
        const reportData = await apiClient.getReport(taskId);
        setReport(reportData);
      } else {
        // Build static log feed based on past runs
        const staticLogs: TerminalLog[] = [
          {
            id: 'init',
            timestamp: statusData.created_at,
            type: 'system',
            message: 'WORKFLOW ENGINE INITIALIZED',
          },
        ];

        statusData.agent_runs.forEach((run) => {
          staticLogs.push({
            id: `start-${run.id}`,
            timestamp: run.started_at,
            type: 'info',
            message: `[Agent Started] Node execution for agent: ${run.agent_name}`,
          });

          if (run.status === 'COMPLETED') {
            staticLogs.push({
              id: `end-${run.id}`,
              timestamp: run.completed_at || run.started_at,
              type: 'success',
              message: `[Agent Completed] Node ${run.agent_name} succeeded in ${run.duration_ms}ms`,
            });
          } else if (run.status === 'FAILED') {
            staticLogs.push({
              id: `end-${run.id}`,
              timestamp: run.completed_at || run.started_at,
              type: 'error',
              message: `[Error] Node ${run.agent_name} failed: ${run.error || 'Unknown error'}`,
            });
          }
        });

        if (statusData.status === 'FAILED') {
          staticLogs.push({
            id: 'fail',
            timestamp: statusData.completed_at || statusData.created_at,
            type: 'error',
            message: `[Engine Failure] ${statusData.error_message || 'Workflow run terminated.'}`,
          });
        }

        setTerminalLogs(staticLogs);
      }
    } catch (err) {
      console.error(err);
      showToast('Failed to fetch details for research task.', 'error');
    }
  }, [showToast]);

  // Sync state with URL task ID
  useEffect(() => {
    if (urlTaskId) {
      handleSelectTask(urlTaskId);
    } else {
      handleNewTaskView();
    }
  }, [urlTaskId, handleSelectTask, handleNewTaskView]);

  // Connect WebSocket to stream events
  useEffect(() => {
    if (!activeTaskId || report) return;

    // Stream only if task is running
    if (taskStatus && taskStatus.status !== 'RUNNING' && taskStatus.status !== 'PENDING') {
      return;
    }

    const connectWS = () => {
      const streamUrl = apiClient.getStreamUrl(activeTaskId);
      const ws = new WebSocket(streamUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setTerminalLogs((prev) => [
          ...prev,
          {
            id: Math.random().toString(),
            timestamp: new Date().toISOString(),
            type: 'system',
            message: 'WS CONNECTION ESTABLISHED. STREAMING INTERMEDIATE EVENT NODES...',
          },
        ]);
      };

      ws.onmessage = async (event) => {
        try {
          const data = JSON.parse(event.data);
          const timestamp = data.timestamp || new Date().toISOString();

          if (data.event === 'agent_started') {
            setTerminalLogs((prev) => [
              ...prev,
              {
                id: Math.random().toString(),
                timestamp,
                type: 'info',
                message: `[Agent Started] Node execution for agent: ${data.agent}`,
              },
            ]);
            apiClient.getTask(activeTaskId).then(setTaskStatus).catch(console.error);
          } else if (data.event === 'agent_completed') {
            setTerminalLogs((prev) => [
              ...prev,
              {
                id: Math.random().toString(),
                timestamp,
                type: 'success',
                message: `[Agent Completed] Node ${data.agent} completed in ${data.duration_ms}ms`,
              },
            ]);
            apiClient.getTask(activeTaskId).then(setTaskStatus).catch(console.error);
          } else if (data.event === 'progress') {
            setTerminalLogs((prev) => [
              ...prev,
              {
                id: Math.random().toString(),
                timestamp,
                type: 'info',
                message: `[Progress] ${data.message}`,
              },
            ]);
          } else if (data.event === 'report_ready') {
            setTerminalLogs((prev) => [
              ...prev,
              {
                id: Math.random().toString(),
                timestamp,
                type: 'success',
                message: '[Success] Final synthesis compiled successfully.',
              },
            ]);
            
            showToast('Research task solver completed. Paper compiled.', 'success');
            addNotification('Research Task Completed', `Report compiled for: "${taskStatus?.query_preview}"`, 'success');
            
            setTimeout(async () => {
              try {
                const rData = await apiClient.getReport(activeTaskId);
                const sData = await apiClient.getTask(activeTaskId);
                setReport(rData);
                setTaskStatus(sData);
              } catch (e) {
                console.error(e);
              }
            }, 1000);
          } else if (data.event === 'error') {
            setTerminalLogs((prev) => [
              ...prev,
              {
                id: Math.random().toString(),
                timestamp,
                type: 'error',
                message: `[Runtime Error] ${data.message}`,
              },
            ]);
            showToast('Agent workflow error occurred.', 'error');
            addNotification('Research Task Failed', `Workflow failed: ${data.message}`, 'error');
            apiClient.getTask(activeTaskId).then(setTaskStatus).catch(console.error);
          }
        } catch (err) {
          console.error(err);
        }
      };

      ws.onclose = () => {
        setTerminalLogs((prev) => [
          ...prev,
          {
            id: Math.random().toString(),
            timestamp: new Date().toISOString(),
            type: 'system',
            message: 'WS STREAM CHANNEL TERMINATED.',
          },
        ]);
      };
    };

    connectWS();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [activeTaskId, taskStatus, report, showToast, addNotification]);

  const handleTaskSubmit = async (query: string, options: Record<string, any>) => {
    setIsSubmitting(true);
    try {
      const response = await apiClient.submitTask({ query, options });
      setSearchParams({ taskId: response.task_id });
      showToast('Research task successfully submitted to container.', 'info');
      addNotification('Solver Run Initiated', `Target: "${query.slice(0, 45)}..."`, 'info');
    } catch (err: any) {
      console.error(err);
      showToast(err.message || 'Submission failed.', 'error');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCancelTask = () => {
    showToast('Sent abort signal to container.', 'warning');
  };

  const handlePdfPrint = () => {
    if (report && taskStatus) {
      exportReportToPdf(taskStatus.query_preview);
    }
  };

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Header tab controller */}
      <div className="px-6 py-2 border-b border-zinc-900 bg-zinc-950 shrink-0 flex items-center justify-between no-print">
        <Tabs
          tabs={[
            { id: 'solver', label: 'Research Solver', icon: <Play className="w-3.5 h-3.5" /> },
            { id: 'kb', label: 'Reference Corpus', icon: <BookOpen className="w-3.5 h-3.5" /> },
          ]}
          activeTab={activeTab}
          onChange={setActiveTab}
        />

        {report && activeTab === 'solver' && (
          <Button variant="outline" size="sm" onClick={handlePdfPrint} className="gap-2">
            <Download className="w-3.5 h-3.5" /> Export PDF
          </Button>
        )}
      </div>

      {/* Main Workspace Frame */}
      <div className="flex-1 min-h-0 overflow-y-auto">
        {activeTab === 'solver' ? (
          <div className="h-full flex flex-col">
            {!activeTaskId ? (
              <div className="max-w-3xl w-full mx-auto p-6 md:p-8">
                <NewTaskForm onSubmit={handleTaskSubmit} isSubmitting={isSubmitting} />
              </div>
            ) : report ? (
              // Structured Report View
              <ReportViewer report={report} query={taskStatus?.query_preview || ''} />
            ) : (
              // Live Telemetry View
              <div className="flex-1 flex flex-col lg:flex-row h-full overflow-hidden select-none">
                {/* Visual Pipeline & Sub-Inspectors */}
                <div className="flex-1 flex flex-col p-6 overflow-y-auto space-y-6">
                  {taskStatus && (
                    <LangGraphVisualizer
                      currentAgent={taskStatus.current_agent}
                      agentRuns={taskStatus.agent_runs}
                      status={taskStatus.status}
                    />
                  )}

                  {/* Sub Telemetry switcher */}
                  <div className="space-y-4">
                    <div className="flex border-b border-zinc-900 p-0.5 rounded-lg w-fit">
                      <button
                        onClick={() => setActiveTelemetryTab('terminal')}
                        className={`px-3 py-1.5 text-xs font-mono font-medium rounded-md transition-colors cursor-pointer ${
                          activeTelemetryTab === 'terminal' ? 'bg-zinc-900 text-zinc-150' : 'text-zinc-550 hover:text-zinc-350'
                        }`}
                      >
                        <span className="flex items-center gap-1.5">
                          <Terminal className="w-3.5 h-3.5" /> CLI Terminal
                        </span>
                      </button>
                      <button
                        onClick={() => setActiveTelemetryTab('tools')}
                        className={`px-3 py-1.5 text-xs font-mono font-medium rounded-md transition-colors cursor-pointer ${
                          activeTelemetryTab === 'tools' ? 'bg-zinc-900 text-zinc-150' : 'text-zinc-550 hover:text-zinc-350'
                        }`}
                      >
                        <span className="flex items-center gap-1.5">
                          <Network className="w-3.5 h-3.5" /> Tool Stack
                        </span>
                      </button>
                      <button
                        onClick={() => setActiveTelemetryTab('memory')}
                        className={`px-3 py-1.5 text-xs font-mono font-medium rounded-md transition-colors cursor-pointer ${
                          activeTelemetryTab === 'memory' ? 'bg-zinc-900 text-zinc-150' : 'text-zinc-550 hover:text-zinc-350'
                        }`}
                      >
                        <span className="flex items-center gap-1.5">
                          <Cpu className="w-3.5 h-3.5" /> Graph Memory
                        </span>
                      </button>
                    </div>

                    <div className="min-h-[300px]">
                      {activeTelemetryTab === 'terminal' && taskStatus && (
                        <TaskTerminal
                          query={taskStatus.query_preview}
                          status={taskStatus.status}
                          currentAgent={taskStatus.current_agent}
                          agentRuns={taskStatus.agent_runs}
                          logs={terminalLogs}
                          onCancel={handleCancelTask}
                        />
                      )}

                      {activeTelemetryTab === 'tools' && taskStatus && (
                        <ToolCallsViewer
                          query={taskStatus.query_preview}
                        />
                      )}

                      {activeTelemetryTab === 'memory' && taskStatus && (
                        <MemoryInspector
                          query={taskStatus.query_preview}
                          status={taskStatus.status}
                          agentRuns={taskStatus.agent_runs}
                        />
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        ) : (
          // Ingest Reference Corpus
          <div className="max-w-4xl w-full mx-auto p-6 md:p-8 space-y-8 select-none">
            <DocumentUpload onUploadSuccess={() => setKbRefreshCount((c) => c + 1)} />
            <KnowledgeBase refreshTrigger={kbRefreshCount} />
          </div>
        )}
      </div>
    </div>
  );
};
