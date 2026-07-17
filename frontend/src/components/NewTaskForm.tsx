import { useState, useRef, useEffect } from 'react';
import { Sparkles, Send, Sliders, ChevronDown, Check } from 'lucide-react';

interface NewTaskFormProps {
  onSubmit: (query: string, options: Record<string, any>) => void;
  isSubmitting: boolean;
}

export const NewTaskForm = ({ onSubmit, isSubmitting }: NewTaskFormProps) => {
  const [query, setQuery] = useState('');
  const [showOptions, setShowOptions] = useState(false);
  const [maxSteps, setMaxSteps] = useState(15);
  const [parallelNodes, setParallelNodes] = useState(true);
  const [humanApproval, setHumanApproval] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 240)}px`;
    }
  }, [query]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (query.trim().length < 10 || isSubmitting) return;

    onSubmit(query.trim(), {
      max_steps: maxSteps,
      parallel_enabled: parallelNodes,
      human_approval_enabled: humanApproval,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const isValid = query.trim().length >= 10;

  return (
    <div className="max-w-2xl w-full mx-auto px-4 py-16 flex flex-col justify-center h-full min-h-[80vh]">
      {/* Title / Logo Hero */}
      <div className="text-center mb-10 space-y-3">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-zinc-900 border border-zinc-800 text-zinc-300 mb-2">
          <Sparkles className="w-6 h-6 text-zinc-400" />
        </div>
        <h1 className="text-3xl font-semibold tracking-tight text-zinc-100 font-sans">
          Deep Research Agent
        </h1>
        <p className="text-sm text-zinc-400 max-w-md mx-auto">
          State-of-the-art multi-agent research workflow. Formulate queries, verify claims, criticize output, and build complete structured papers.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Large Command Input */}
        <div className="relative rounded-xl border border-zinc-800 bg-zinc-900 focus-within:border-zinc-700 focus-within:ring-1 focus-within:ring-zinc-700/30 overflow-hidden shadow-2xl transition-all">
          <textarea
            ref={textareaRef}
            rows={4}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a research query... (min 10 characters)"
            className="w-full bg-transparent text-zinc-100 placeholder-zinc-500 text-sm p-4 pr-16 focus:outline-none resize-none min-h-[90px]"
            disabled={isSubmitting}
          />

          <div className="absolute right-4 bottom-4 flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowOptions(!showOptions)}
              className={`p-1.5 rounded-lg border transition-colors flex items-center justify-center cursor-pointer ${
                showOptions
                  ? 'bg-zinc-800 text-zinc-200 border-zinc-700'
                  : 'bg-transparent text-zinc-500 border-transparent hover:text-zinc-300'
              }`}
              title="Advanced Parameters"
            >
              <Sliders className="w-4 h-4" />
            </button>
            <button
              type="submit"
              disabled={!isValid || isSubmitting}
              className={`p-2 rounded-lg transition-all flex items-center justify-center cursor-pointer ${
                isValid && !isSubmitting
                  ? 'bg-zinc-100 hover:bg-white text-zinc-955 shadow-md shadow-zinc-900/10'
                  : 'bg-zinc-800 text-zinc-600 border border-zinc-850 cursor-not-allowed'
              }`}
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Keyboard shortcut hint */}
        <div className="flex justify-between items-center px-1 text-[11px] text-zinc-500">
          <span>Formulate detailed, specific prompts for best results.</span>
          <span className="font-mono hidden sm:inline">Press ⌘+Enter to submit</span>
        </div>

        {/* Expandable Options Drawer */}
        {showOptions && (
          <div className="p-4 rounded-xl border border-zinc-850 bg-zinc-900/50 space-y-4 animate-in fade-in slide-in-from-top-2 duration-200">
            <h3 className="text-xs font-semibold text-zinc-400 tracking-wider uppercase mb-1">
              Advanced Workflow Settings
            </h3>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* Option 1: Max Steps */}
              <div className="space-y-1.5">
                <label className="text-[11px] font-medium text-zinc-400 block">
                  Max Steps limit
                </label>
                <div className="relative">
                  <select
                    value={maxSteps}
                    onChange={(e) => setMaxSteps(Number(e.target.value))}
                    className="w-full bg-zinc-950/80 text-zinc-350 text-xs rounded-lg border border-zinc-800 p-2 appearance-none focus:outline-none focus:border-zinc-700 transition-colors cursor-pointer"
                  >
                    <option value={10}>10 Steps (Fast)</option>
                    <option value={15}>15 Steps (Standard)</option>
                    <option value={25}>25 Steps (Maximum)</option>
                  </select>
                  <ChevronDown className="w-3.5 h-3.5 text-zinc-550 absolute right-2.5 top-2.5 pointer-events-none" />
                </div>
              </div>

              {/* Option 2: Concurrency mode */}
              <div className="space-y-1.5">
                <label className="text-[11px] font-medium text-zinc-400 block">
                  Parallel Nodes Execution
                </label>
                <button
                  type="button"
                  onClick={() => setParallelNodes(!parallelNodes)}
                  className="w-full bg-zinc-950/80 hover:bg-zinc-950 text-zinc-350 text-xs rounded-lg border border-zinc-850 p-2 flex items-center justify-between transition-all cursor-pointer"
                >
                  <span>Concurrent Retrieval & Search</span>
                  <div className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${
                    parallelNodes ? 'bg-zinc-100 border-zinc-100 text-zinc-955' : 'border-zinc-700 bg-transparent'
                  }`}>
                    {parallelNodes && <Check className="w-3 h-3 stroke-[3]" />}
                  </div>
                </button>
              </div>

              {/* Option 3: Human-in-the-loop approval */}
              <div className="space-y-1.5 sm:col-span-2">
                <button
                  type="button"
                  onClick={() => setHumanApproval(!humanApproval)}
                  className="w-full bg-zinc-950/80 hover:bg-zinc-950 text-zinc-350 text-xs rounded-lg border border-zinc-850 p-2.5 flex items-center justify-between transition-all cursor-pointer"
                >
                  <div className="text-left">
                    <span className="font-medium block mb-0.5">Require Human Approval</span>
                    <span className="text-[10px] text-zinc-500">
                      Pause and prompt before writing final report to review agent findings.
                    </span>
                  </div>
                  <div className={`w-4 h-4 rounded border flex items-center justify-center transition-colors shrink-0 ${
                    humanApproval ? 'bg-zinc-100 border-zinc-100 text-zinc-955' : 'border-zinc-700 bg-transparent'
                  }`}>
                    {humanApproval && <Check className="w-3 h-3 stroke-[3]" />}
                  </div>
                </button>
              </div>
            </div>
          </div>
        )}
      </form>
    </div>
  );
};
