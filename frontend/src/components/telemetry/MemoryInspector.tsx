import React, { useState } from 'react';
import { ShieldCheck, Database, FileText, Cpu } from 'lucide-react';
import { Card } from '../ui/Card';

interface MemoryInspectorProps {
  query: string;
  status: string;
  agentRuns: any[];
}

export const MemoryInspector: React.FC<MemoryInspectorProps> = ({ query, status, agentRuns }) => {
  const [activeKey, setActiveKey] = useState<string>('all');

  const mockGraphState = {
    task: {
      query: query || 'Analyze competitive AI platforms',
      status: status,
      total_runs: agentRuns.length,
      current_step: agentRuns.length + 1,
    },
    planner: {
      subtasks_count: 5,
      revision_triggered: agentRuns.length > 6,
      focus_domains: ['arxiv.org', 'docs.anthropic.com', 'developer.nvidia.com'],
    },
    collected_corpus: {
      web_links: agentRuns.length > 3 ? 12 : 0,
      internal_chunks: agentRuns.length > 2 ? 8 : 0,
      tokens_processed: agentRuns.length * 4800,
    },
    verification_metrics: {
      facts_claims: ['Multi-agent pipelines require critic review', 'Tavily extracts content safely'],
      consistency_ratio: 0.98,
      hallucinations_flagged: 0,
    },
    critic_notes: {
      critique_loops: agentRuns.length > 6 ? 1 : 0,
      approved: status === 'COMPLETED',
      rejection_reason: null,
    }
  };

  const keys = [
    { id: 'all', label: 'Complete State', icon: <Cpu className="w-3.5 h-3.5" /> },
    { id: 'task', label: 'Task Config', icon: <FileText className="w-3.5 h-3.5" /> },
    { id: 'planner', label: 'Planner Context', icon: <Database className="w-3.5 h-3.5" /> },
    { id: 'verification', label: 'Verifier Facts', icon: <ShieldCheck className="w-3.5 h-3.5" /> },
  ];

  const getFilteredState = () => {
    switch (activeKey) {
      case 'task':
        return mockGraphState.task;
      case 'planner':
        return mockGraphState.planner;
      case 'verification':
        return mockGraphState.verification_metrics;
      default:
        return mockGraphState;
    }
  };

  return (
    <div className="flex flex-col md:flex-row gap-4 font-mono text-xs">
      {/* Selector side */}
      <div className="w-full md:w-56 space-y-1.5 shrink-0">
        <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase block mb-3">
          Memory Registers
        </span>
        {keys.map((k) => (
          <button
            key={k.id}
            onClick={() => setActiveKey(k.id)}
            className={`w-full text-left px-3 py-2 rounded-lg border transition-all cursor-pointer flex items-center gap-2 select-none ${
              activeKey === k.id
                ? 'bg-zinc-900 border-zinc-800 text-zinc-150 pl-4'
                : 'bg-transparent border-transparent text-zinc-500 hover:text-zinc-350'
            }`}
          >
            {k.icon}
            <span>{k.label}</span>
          </button>
        ))}
      </div>

      {/* Code viewer side */}
      <div className="flex-1 flex flex-col min-w-0">
        <Card variant="glass" className="flex-1 p-4 bg-zinc-950/80 border-zinc-900 overflow-hidden flex flex-col">
          <span className="text-[10px] font-bold text-zinc-500 tracking-wider uppercase block pb-3 border-b border-zinc-900/60 mb-3">
            Register: {activeKey.toUpperCase()}
          </span>
          <pre className="flex-1 bg-zinc-950 p-4 rounded-lg border border-zinc-900 text-zinc-350 text-[10.5px] overflow-auto max-h-[340px] whitespace-pre-wrap">
            {JSON.stringify(getFilteredState(), null, 2)}
          </pre>
        </Card>
      </div>
    </div>
  );
};
