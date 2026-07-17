import React from 'react';
import { Check, Loader2 } from 'lucide-react';

interface VisualNode {
  id: string;
  label: string;
  x: number;
  y: number;
}

interface LangGraphVisualizerProps {
  currentAgent: string | null;
  agentRuns: Array<{
    agent_name: string;
    status: string;
  }>;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
}

export const LangGraphVisualizer: React.FC<LangGraphVisualizerProps> = ({
  currentAgent,
  agentRuns,
  status,
}) => {
  const nodes: VisualNode[] = [
    { id: 'planner', label: 'Planner', x: 80, y: 120 },
    { id: 'researcher', label: 'Researcher', x: 220, y: 60 },
    { id: 'retriever', label: 'Retriever', x: 220, y: 180 },
    { id: 'web_searcher', label: 'Web Searcher', x: 380, y: 60 },
    { id: 'verifier', label: 'Verifier', x: 380, y: 180 },
    { id: 'critic', label: 'Critic Evaluation', x: 540, y: 120 },
    { id: 'writer', label: 'Report Writer', x: 700, y: 120 },
    { id: 'citation_manager', label: 'Citation Manager', x: 860, y: 120 },
  ];

  const connections = [
    { from: 'planner', to: 'researcher' },
    { from: 'planner', to: 'retriever' },
    { from: 'researcher', to: 'web_searcher' },
    { from: 'retriever', to: 'verifier' },
    { from: 'web_searcher', to: 'verifier' },
    { from: 'verifier', to: 'critic' },
    { from: 'critic', to: 'writer' },
    { from: 'writer', to: 'citation_manager' },
    // Route back from critic to planner/researcher in case of revisions
    { from: 'critic', to: 'planner', curved: true },
  ];

  const getNodeState = (nodeId: string) => {
    // If workflow completed
    if (status === 'COMPLETED') return 'COMPLETED';
    
    const isCurrent = currentAgent?.toLowerCase().replace('_', '') === nodeId.toLowerCase().replace('_', '');
    if (isCurrent && status === 'RUNNING') return 'RUNNING';

    const run = agentRuns.find(
      (r) => r.agent_name.toLowerCase().replace('_', '') === nodeId.toLowerCase().replace('_', '')
    );
    if (run) {
      return run.status === 'COMPLETED' || run.status === 'SUCCESS' ? 'COMPLETED' : 'FAILED';
    }
    return 'PENDING';
  };

  return (
    <div className="w-full bg-zinc-950/60 border border-zinc-900 rounded-xl p-4 flex flex-col font-mono text-xs select-none">
      <div className="flex items-center justify-between pb-3 border-b border-zinc-900/70 mb-4">
        <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase">
          LangGraph Agent Topology & Live Telemetry
        </span>
        <div className="flex items-center gap-3 text-[9px] text-zinc-550">
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-zinc-800" /> Pending
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" /> Active
          </span>
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-emerald-500" /> Completed
          </span>
        </div>
      </div>

      {/* SVG Canvas Container */}
      <div className="w-full overflow-x-auto">
        <svg viewBox="0 0 940 240" className="w-full min-w-[700px] h-auto max-h-[220px]">
          <defs>
            <marker
              id="arrow"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 2 L 8 5 L 0 8 z" fill="#27272a" />
            </marker>
            <marker
              id="arrow-active"
              viewBox="0 0 10 10"
              refX="6"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 2 L 8 5 L 0 8 z" fill="#f59e0b" />
            </marker>
          </defs>

          {/* SVG Connection Paths */}
          {connections.map((conn, idx) => {
            const fromNode = nodes.find((n) => n.id === conn.from)!;
            const toNode = nodes.find((n) => n.id === conn.to)!;
            const fromState = getNodeState(conn.from);
            const toState = getNodeState(conn.to);
            
            const isActive = fromState === 'RUNNING' || (fromState === 'COMPLETED' && toState === 'RUNNING');

            // Draw curved Revision route
            if (conn.curved) {
              const cx = (fromNode.x + toNode.x) / 2;
              const cy = fromNode.y + 70; // arch downwards
              return (
                <path
                  key={`rev-${idx}`}
                  d={`M ${fromNode.x} ${fromNode.y + 20} Q ${cx} ${cy} ${toNode.x} ${toNode.y + 20}`}
                  fill="none"
                  stroke={isActive ? '#f59e0b' : '#18181b'}
                  strokeWidth="1.5"
                  strokeDasharray={isActive ? '4,4' : 'none'}
                  className={isActive ? 'animate-[dash_10s_linear_infinite]' : ''}
                  markerEnd={isActive ? 'url(#arrow-active)' : 'url(#arrow)'}
                />
              );
            }

            return (
              <line
                key={`line-${idx}`}
                x1={fromNode.x + 25}
                y1={fromNode.y}
                x2={toNode.x - 25}
                y2={toNode.y}
                stroke={isActive ? '#f59e0b' : '#18181b'}
                strokeWidth={isActive ? '1.5' : '1'}
                strokeDasharray={isActive ? '3,3' : 'none'}
                markerEnd={isActive ? 'url(#arrow-active)' : 'url(#arrow)'}
              />
            );
          })}

          {/* SVG Node Circles */}
          {nodes.map((node) => {
            const state = getNodeState(node.id);
            
            return (
              <g key={node.id} transform={`translate(${node.x},${node.y})`}>
                {/* pulsing outer glow */}
                {state === 'RUNNING' && (
                  <circle
                    r="24"
                    fill="none"
                    stroke="#f59e0b"
                    strokeWidth="1.5"
                    className="animate-ping opacity-25"
                  />
                )}
                
                {/* background circle */}
                <circle
                  r="18"
                  className={`transition-all duration-300 ${
                    state === 'COMPLETED'
                      ? 'fill-emerald-950/40 stroke-emerald-500/80'
                      : state === 'RUNNING'
                      ? 'fill-amber-950/20 stroke-amber-500/90'
                      : state === 'FAILED'
                      ? 'fill-rose-950/30 stroke-rose-500/80'
                      : 'fill-zinc-900/60 stroke-zinc-800'
                  }`}
                  strokeWidth="1.5"
                />

                {/* status icon inner */}
                {state === 'COMPLETED' ? (
                  <Check className="w-3.5 h-3.5 text-emerald-400 -translate-x-[7px] -translate-y-[7px]" />
                ) : state === 'RUNNING' ? (
                  <Loader2 className="w-3.5 h-3.5 text-amber-500 -translate-x-[7px] -translate-y-[7px] animate-spin" />
                ) : (
                  <circle r="3" fill="#3f3f46" className="-translate-x-0 -translate-y-0" />
                )}

                {/* text label */}
                <text
                  y="32"
                  textAnchor="middle"
                  className={`text-[9.5px] font-semibold tracking-wide ${
                    state === 'RUNNING'
                      ? 'fill-amber-400 font-bold'
                      : state === 'COMPLETED'
                      ? 'fill-zinc-300'
                      : 'fill-zinc-550'
                  }`}
                >
                  {node.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
};
