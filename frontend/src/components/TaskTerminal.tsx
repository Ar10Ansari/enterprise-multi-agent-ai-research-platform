import { useEffect, useRef, Fragment } from 'react';
import { Terminal, Activity, Coins, Clock, ChevronRight } from 'lucide-react';

export interface TerminalLog {
  id: string;
  timestamp: string;
  type: 'info' | 'success' | 'warning' | 'error' | 'system';
  message: string;
}

interface TaskTerminalProps {
  query: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  currentAgent: string | null;
  agentRuns: Array<{
    agent_name: string;
    status: string;
    duration_ms: number;
    prompt_tokens: number;
    completion_tokens: number;
  }>;
  logs: TerminalLog[];
  onCancel?: () => void;
}

export const TaskTerminal = ({
  query,
  status,
  currentAgent,
  agentRuns,
  logs,
  onCancel,
}: TaskTerminalProps) => {
  const terminalEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  // Aggregate metrics
  const totalDurationMs = agentRuns.reduce((sum, run) => sum + run.duration_ms, 0);
  const totalTokens = agentRuns.reduce((sum, run) => sum + run.prompt_tokens + run.completion_tokens, 0);

  // List of standard agents in execution sequence
  const pipelineAgents = [
    'planner',
    'researcher',
    'retriever',
    'web_searcher',
    'verifier',
    'critic',
    'writer',
    'citation_manager',
  ];

  const getAgentStatus = (agentName: string) => {
    // If the backend current agent matches, it is running
    if (currentAgent?.toLowerCase() === agentName.toLowerCase() && status === 'RUNNING') {
      return 'RUNNING';
    }

    const run = agentRuns.find(
      (r) => r.agent_name.toLowerCase().replace('_', '') === agentName.toLowerCase().replace('_', '')
    );
    if (run) {
      return run.status;
    }
    return 'PENDING';
  };

  const getAgentStatusStyles = (agentStatus: string) => {
    switch (agentStatus) {
      case 'COMPLETED':
      case 'SUCCESS':
        return 'border-emerald-500 bg-emerald-500/10 text-emerald-400';
      case 'FAILED':
        return 'border-rose-500 bg-rose-500/10 text-rose-400';
      case 'RUNNING':
        return 'border-amber-500 bg-amber-500/10 text-amber-400 animate-pulse shadow-[0_0_8px_rgba(245,158,11,0.2)]';
      default:
        return 'border-zinc-800 bg-zinc-900/50 text-zinc-500';
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-zinc-950 p-6 overflow-hidden space-y-4">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-zinc-850 pb-4 gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold px-2 py-0.5 rounded-full uppercase bg-zinc-900 border border-zinc-800 text-zinc-350 tracking-wider">
              {status}
            </span>
            <span className="text-zinc-500 text-xs font-medium">Task Monitoring</span>
          </div>
          <h2 className="text-sm font-medium text-zinc-200 truncate max-w-lg">
            Query: &ldquo;{query}&rdquo;
          </h2>
        </div>

        {status === 'RUNNING' && onCancel && (
          <button
            onClick={onCancel}
            className="px-3 py-1.5 text-xs font-medium bg-rose-550/10 hover:bg-rose-550/20 text-rose-400 rounded-lg border border-rose-500/20 hover:border-rose-500/35 transition-colors cursor-pointer"
          >
            Cancel Execution
          </button>
        )}
      </div>

      {/* Stats Board */}
      <div className="grid grid-cols-3 gap-4">
        <div className="p-3 rounded-lg border border-zinc-900 bg-zinc-900/20 flex items-center gap-3">
          <div className="p-2 rounded bg-zinc-900 text-zinc-400">
            <Clock className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-medium block">Total Elapsed Time</span>
            <span className="text-xs font-mono font-semibold text-zinc-200">
              {(totalDurationMs / 1000).toFixed(2)}s
            </span>
          </div>
        </div>

        <div className="p-3 rounded-lg border border-zinc-900 bg-zinc-900/20 flex items-center gap-3">
          <div className="p-2 rounded bg-zinc-900 text-zinc-400">
            <Coins className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-medium block">Token Consumption</span>
            <span className="text-xs font-mono font-semibold text-zinc-200">
              {totalTokens.toLocaleString()}
            </span>
          </div>
        </div>

        <div className="p-3 rounded-lg border border-zinc-900 bg-zinc-900/20 flex items-center gap-3">
          <div className="p-2 rounded bg-zinc-900 text-zinc-400">
            <Activity className="w-4 h-4" />
          </div>
          <div className="space-y-0.5">
            <span className="text-[10px] text-zinc-500 font-medium block">Active Operator</span>
            <span className="text-xs font-mono font-semibold text-zinc-200 truncate max-w-[120px]">
              {currentAgent || (status === 'COMPLETED' ? 'Finalized' : 'Idle')}
            </span>
          </div>
        </div>
      </div>

      {/* Visual Pipeline Graph */}
      <div className="p-4 rounded-lg border border-zinc-900 bg-zinc-900/10 space-y-3">
        <span className="text-[10px] font-bold text-zinc-500 tracking-wider uppercase block">
          Agent Execution Pipeline
        </span>
        <div className="flex flex-wrap items-center gap-2">
          {pipelineAgents.map((agentName, idx) => {
            const agentStatus = getAgentStatus(agentName);
            const isLast = idx === pipelineAgents.length - 1;
            return (
              <Fragment key={agentName}>
                <div
                  className={`px-2.5 py-1 text-[11px] font-mono font-medium rounded-md border transition-all ${getAgentStatusStyles(
                    agentStatus
                  )}`}
                >
                  {agentName}
                </div>
                {!isLast && <ChevronRight className="w-3.5 h-3.5 text-zinc-750" />}
              </Fragment>
            );
          })}
        </div>
      </div>

      {/* Monospace Output Terminal */}
      <div className="flex-1 flex flex-col rounded-xl border border-zinc-900 bg-zinc-950 font-mono text-xs overflow-hidden shadow-2xl">
        {/* Terminal Header */}
        <div className="bg-zinc-900/80 px-4 py-2 border-b border-zinc-950 flex items-center justify-between">
          <div className="flex items-center gap-2 text-zinc-400">
            <Terminal className="w-4 h-4 text-zinc-500" />
            <span className="text-[10px] font-semibold tracking-wide uppercase">Consoles / Engine Output</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-zinc-800"></span>
            <span className="w-2.5 h-2.5 rounded-full bg-zinc-800"></span>
            <span className="w-2.5 h-2.5 rounded-full bg-zinc-800"></span>
          </div>
        </div>

        {/* Terminal Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-2 select-text selection:bg-zinc-800 selection:text-white">
          {logs.map((log) => {
            const timeStr = new Date(log.timestamp).toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            });

            let color = 'text-zinc-400';
            if (log.type === 'success') color = 'text-emerald-400';
            if (log.type === 'warning') color = 'text-amber-400';
            if (log.type === 'error') color = 'text-rose-400';
            if (log.type === 'system') color = 'text-zinc-500 font-bold';

            return (
              <div key={log.id} className="flex items-start gap-3 hover:bg-zinc-900/30 py-0.5 rounded px-1 transition-colors">
                <span className="text-zinc-650 shrink-0 select-none">[{timeStr}]</span>
                <span className={`${color} leading-relaxed break-all`}>{log.message}</span>
              </div>
            );
          })}
          <div ref={terminalEndRef} />
        </div>
      </div>
    </div>
  );
};
