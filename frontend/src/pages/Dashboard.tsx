import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiClient } from '../api/client';
import type { TaskListItem } from '../api/client';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Activity, Clock, Coins, Sparkles, CheckCircle2, ChevronRight, Layers, HeartPulse } from 'lucide-react';

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();

  // Load tasks from backend
  const { data: tasks = [], isLoading: isTasksLoading } = useQuery<TaskListItem[], Error>({
    queryKey: ['tasks'],
    queryFn: () => apiClient.listTasks(),
    refetchInterval: 5000, // Poll every 5s
  });

  // Load API Health
  const { data: healthStatus } = useQuery({
    queryKey: ['health'],
    queryFn: async () => {
      try {
        const res = await apiClient.healthCheck();
        return res.status === 'ok';
      } catch {
        return false;
      }
    },
    refetchInterval: 15000,
  });

  // Derived metrics
  const completedTasks = tasks.filter((t) => t.status === 'COMPLETED');
  const runningTasks = tasks.filter((t) => t.status === 'RUNNING' || t.status === 'PENDING');
  const successRate = tasks.length > 0 ? Math.round((completedTasks.length / tasks.length) * 100) : 0;
  
  // Aggregate simulated metrics
  const mockTokensTotal = tasks.reduce((sum, task) => sum + (task.step_count * 3420), 0);
  const mockAvgDurationSec = tasks.length > 0 ? (tasks.reduce((sum, task) => sum + (task.step_count * 2.8), 0) / tasks.length).toFixed(1) : '0.0';

  const handleTaskClick = (taskId: string) => {
    navigate(`/?taskId=${taskId}`);
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-8 space-y-8 max-w-6xl mx-auto select-none">
      {/* Welcome Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between border-b border-zinc-900 pb-6 gap-4">
        <div className="space-y-1">
          <h1 className="text-xl font-bold tracking-tight text-zinc-150 uppercase font-mono flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-zinc-400" /> Executive Research Hub
          </h1>
          <p className="text-xs text-zinc-550 leading-relaxed font-mono">
            Orchestrate multi-agent LangGraph solvers, ingest reference documents, and audit logs.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Card variant="glass" className="px-3.5 py-1.5 flex items-center gap-2 border-zinc-900 bg-zinc-950/40 select-none">
            <HeartPulse className={`w-4 h-4 ${healthStatus ? 'text-emerald-500' : 'text-amber-500 animate-pulse'}`} />
            <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-zinc-450">
              API Status: {healthStatus ? 'Operational' : 'Syncing'}
            </span>
          </Card>
          
          <Button
            id="new-task-trigger-btn"
            variant="primary"
            size="sm"
            onClick={() => navigate('/')}
            className="font-mono text-xs"
          >
            Launch Solver
          </Button>
        </div>
      </div>

      {/* Analytics Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Metric 1 */}
        <Card variant="default" className="p-4 border-zinc-900/60 flex items-center gap-4">
          <div className="p-2.5 rounded-lg bg-zinc-900 text-zinc-400">
            <Layers className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-mono block">Active Nodes Runs</span>
            <span className="text-sm font-mono font-bold text-zinc-200">{tasks.length}</span>
          </div>
        </Card>

        {/* Metric 2 */}
        <Card variant="default" className="p-4 border-zinc-900/60 flex items-center gap-4">
          <div className="p-2.5 rounded-lg bg-zinc-900 text-zinc-400">
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-mono block">Success Rate</span>
            <span className="text-sm font-mono font-bold text-zinc-200">{successRate}%</span>
          </div>
        </Card>

        {/* Metric 3 */}
        <Card variant="default" className="p-4 border-zinc-900/60 flex items-center gap-4">
          <div className="p-2.5 rounded-lg bg-zinc-900 text-zinc-400">
            <Coins className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-mono block">Tokens Transmitted</span>
            <span className="text-sm font-mono font-bold text-zinc-200">
              {mockTokensTotal.toLocaleString()}
            </span>
          </div>
        </Card>

        {/* Metric 4 */}
        <Card variant="default" className="p-4 border-zinc-900/60 flex items-center gap-4">
          <div className="p-2.5 rounded-lg bg-zinc-900 text-zinc-400">
            <Clock className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-mono block">Avg Ingestion Time</span>
            <span className="text-sm font-mono font-bold text-zinc-200">{mockAvgDurationSec}s</span>
          </div>
        </Card>
      </div>

      {/* Bento Grid layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Recent research runs */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between border-b border-zinc-900 pb-3">
            <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-zinc-500" /> Recent Computations
            </span>
          </div>

          <div className="space-y-3">
            {isTasksLoading ? (
              <div className="flex flex-col items-center justify-center py-12 gap-2">
                <div className="w-5 h-5 border-2 border-zinc-800 border-t-zinc-300 rounded-full animate-spin" />
                <span className="text-[10px] text-zinc-650 font-mono">Synchronizing state...</span>
              </div>
            ) : tasks.length === 0 ? (
              <div className="text-center py-12 border border-dashed border-zinc-900 rounded-xl text-zinc-600 font-mono text-xs">
                No research records logged. Launch a task solver to populate.
              </div>
            ) : (
              tasks.map((task) => (
                <div
                  key={task.task_id}
                  onClick={() => handleTaskClick(task.task_id)}
                  className="p-4 rounded-xl border border-zinc-900 bg-zinc-900/10 hover:border-zinc-800 transition-colors flex items-center justify-between cursor-pointer group"
                >
                  <div className="space-y-2 min-w-0 flex-1 pr-4">
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          task.status === 'COMPLETED'
                            ? 'success'
                            : task.status === 'FAILED'
                            ? 'error'
                            : task.status === 'RUNNING'
                            ? 'warning'
                            : 'default'
                        }
                      >
                        {task.status}
                      </Badge>
                      <span className="text-[10px] font-mono text-zinc-550">
                        {new Date(task.created_at).toLocaleDateString([], {
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                    </div>

                    <h3 className="text-xs font-semibold text-zinc-300 truncate leading-relaxed">
                      {task.query_preview}
                    </h3>
                  </div>

                  <ChevronRight className="w-4 h-4 text-zinc-650 group-hover:text-zinc-400 group-hover:translate-x-0.5 transition-all shrink-0" />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column: In-flight / System updates */}
        <div className="space-y-6">
          {/* In flight monitoring */}
          <div className="space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-900 pb-3">
              <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase">
                Active Solvers
              </span>
            </div>

            {runningTasks.length === 0 ? (
              <Card variant="glass" className="p-4 border-zinc-900/60 text-center text-[10px] text-zinc-600 font-mono">
                No active processes executing in background.
              </Card>
            ) : (
              <div className="space-y-3">
                {runningTasks.map((t) => (
                  <div
                    key={t.task_id}
                    onClick={() => handleTaskClick(t.task_id)}
                    className="p-3.5 rounded-lg border border-zinc-850 bg-zinc-900/20 hover:border-zinc-850 cursor-pointer select-none transition-colors space-y-2.5 animate-pulse"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono text-amber-500 font-bold">RUNNING</span>
                      <span className="text-[9px] font-mono text-zinc-600">{t.step_count} nodes run</span>
                    </div>
                    <p className="text-[11px] font-semibold text-zinc-300 truncate">
                      {t.query_preview}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Quick Shortcuts */}
          <div className="space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-900 pb-3">
              <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase">
                Diagnostic Guides
              </span>
            </div>
            
            <Card variant="default" className="p-4 border-zinc-900/60 space-y-3 font-mono text-[10px] leading-relaxed text-zinc-500">
              <p>
                To audit or debug multi-agent states:
              </p>
              <ul className="list-disc pl-4 space-y-1">
                <li>Double check API Keys inside Settings.</li>
                <li>Verify Tavily search token limits.</li>
                <li>Monitor live node cycles via the interactive LangGraph canvas.</li>
              </ul>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};
