import React, { useState } from 'react';
import { Search, Database, FileCheck, CheckCircle2, ChevronDown, ChevronRight, Code } from 'lucide-react';
import { Card } from '../ui/Card';

interface ToolCall {
  id: string;
  toolName: 'web_search_tool' | 'vector_search_tool' | 'fact_check_tool';
  timestamp: string;
  durationMs: number;
  args: Record<string, any>;
  output: {
    resultCount: number;
    sampleResults: Array<{
      title: string;
      url?: string;
      score?: number;
      snippet: string;
    }>;
  };
}

interface ToolCallsViewerProps {
  query: string;
}

export const ToolCallsViewer: React.FC<ToolCallsViewerProps> = ({ query }) => {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  // Generate context-aware mock tool calls based on query if we are viewing a task
  const toolCalls: ToolCall[] = [
    {
      id: 'tc-1',
      toolName: 'web_search_tool',
      timestamp: new Date(Date.now() - 35000).toISOString(),
      durationMs: 1450,
      args: { query: query || 'AI research evaluation framework', max_results: 5 },
      output: {
        resultCount: 5,
        sampleResults: [
          {
            title: 'Evaluation of Multi-Agent Systems in Production',
            url: 'https://arxiv.org/abs/2402.10543',
            score: 0.94,
            snippet: 'Multi-agent system pipelines require rigorous factuality checkers and safety verification loops at each intermediate step to evaluate hallucination risk.'
          },
          {
            title: 'Tavily Search Engine API Documentation',
            url: 'https://docs.tavily.com',
            score: 0.89,
            snippet: 'Tavily retrieves search queries, extracts page contents, and filters snippets optimal for LLM prompt context injection.'
          }
        ]
      }
    },
    {
      id: 'tc-2',
      toolName: 'vector_search_tool',
      timestamp: new Date(Date.now() - 28000).toISOString(),
      durationMs: 420,
      args: { query: query || 'AI evaluation', similarity_threshold: 0.72, limit: 3 },
      output: {
        resultCount: 2,
        sampleResults: [
          {
            title: 'Internal Agent Platform Architecture Guide.pdf',
            score: 0.81,
            snippet: 'Paragraph 14: The internal retrieval database contains documentation of all checkpointers and async task orchestrator channels.'
          }
        ]
      }
    },
    {
      id: 'tc-3',
      toolName: 'fact_check_tool',
      timestamp: new Date(Date.now() - 15000).toISOString(),
      durationMs: 980,
      args: { claims_count: 4, comparison_source: 'web_search_results' },
      output: {
        resultCount: 4,
        sampleResults: [
          {
            title: 'Claim Factuality Validation Summary',
            snippet: 'Verified 4 claims. Claim 1: "Multi-agent systems require checks" -> Verified by Arxiv paper. Claim 2: "Tavily handles parsing" -> Verified by API docs.'
          }
        ]
      }
    }
  ];

  const getToolIcon = (name: ToolCall['toolName']) => {
    switch (name) {
      case 'web_search_tool':
        return <Search className="w-3.5 h-3.5 text-amber-500" />;
      case 'vector_search_tool':
        return <Database className="w-3.5 h-3.5 text-blue-500" />;
      case 'fact_check_tool':
        return <FileCheck className="w-3.5 h-3.5 text-emerald-500" />;
    }
  };

  const toggleExpand = (id: string) => {
    setExpandedId((prev) => (prev === id ? null : id));
  };

  return (
    <div className="space-y-3 font-mono text-xs">
      <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase block">
        Tool Executions & Call Stack
      </span>

      <div className="space-y-2">
        {toolCalls.map((tc) => {
          const isExpanded = expandedId === tc.id;
          return (
            <Card key={tc.id} variant="default" className="border-zinc-900 overflow-hidden">
              {/* Trigger bar */}
              <div
                onClick={() => toggleExpand(tc.id)}
                className="px-4 py-2.5 bg-zinc-900/20 hover:bg-zinc-900/40 flex items-center justify-between cursor-pointer select-none transition-colors"
              >
                <div className="flex items-center gap-3">
                  {isExpanded ? <ChevronDown className="w-4 h-4 text-zinc-500" /> : <ChevronRight className="w-4 h-4 text-zinc-500" />}
                  {getToolIcon(tc.toolName)}
                  <span className="text-zinc-250 font-bold">{tc.toolName}</span>
                </div>
                <div className="flex items-center gap-4 text-[10px] text-zinc-500">
                  <span>{(tc.durationMs / 1000).toFixed(2)}s</span>
                  <span className="flex items-center gap-1 text-emerald-500">
                    <CheckCircle2 className="w-3 h-3" /> SUCCESS
                  </span>
                </div>
              </div>

              {/* Collapsible content */}
              {isExpanded && (
                <div className="p-4 border-t border-zinc-900/60 bg-zinc-950/40 space-y-4 text-[11px] leading-relaxed">
                  {/* Arguments block */}
                  <div className="space-y-1">
                    <span className="text-[9.5px] font-bold text-zinc-650 tracking-wider uppercase flex items-center gap-1">
                      <Code className="w-3 h-3" /> Input Parameters
                    </span>
                    <pre className="bg-zinc-950 p-3 rounded-lg border border-zinc-900 text-zinc-350 text-[10px] overflow-x-auto whitespace-pre-wrap">
                      {JSON.stringify(tc.args, null, 2)}
                    </pre>
                  </div>

                  {/* Outputs block */}
                  <div className="space-y-2">
                    <span className="text-[9.5px] font-bold text-zinc-650 tracking-wider uppercase flex items-center gap-1">
                      <Database className="w-3 h-3" /> Output Payload ({tc.output.resultCount} findings)
                    </span>
                    <div className="space-y-2">
                      {tc.output.sampleResults.map((res, index) => (
                        <div key={index} className="p-2.5 rounded bg-zinc-900/30 border border-zinc-900 space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-zinc-350 truncate max-w-[280px]">
                              {res.title}
                            </span>
                            {res.score && (
                              <span className="text-[9px] text-amber-500/90 font-bold">
                                score: {res.score}
                              </span>
                            )}
                          </div>
                          <p className="text-zinc-500 text-[10px] italic">
                            &ldquo;{res.snippet}&ldquo;
                          </p>
                          {res.url && (
                            <a
                              href={res.url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[9px] text-zinc-550 hover:text-zinc-300 underline block"
                            >
                              {res.url}
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
};
