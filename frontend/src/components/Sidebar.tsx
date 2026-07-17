import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import type { TaskListItem } from '../api/client';
import { Search, Compass, Plus, CircleDot, CheckCircle2, AlertCircle, Play, History, Settings, LayoutDashboard } from 'lucide-react';

interface SidebarProps {
  tasks: TaskListItem[];
  activeTaskId: string | null;
  onSelectTask: (taskId: string) => void;
  onNewTask: () => void;
  isLoading: boolean;
}

export const Sidebar = ({
  tasks,
  activeTaskId,
  onSelectTask,
  onNewTask,
  isLoading,
}: SidebarProps) => {
  const [search, setSearch] = useState('');
  const navigate = useNavigate();
  const location = useLocation();

  const filteredTasks = tasks.filter((task) =>
    task.query_preview.toLowerCase().includes(search.toLowerCase())
  );

  const getStatusIcon = (status: TaskListItem['status']) => {
    switch (status) {
      case 'COMPLETED':
        return <CheckCircle2 className="w-4 h-4 text-emerald-500" />;
      case 'FAILED':
        return <AlertCircle className="w-4 h-4 text-rose-500" />;
      case 'RUNNING':
        return <CircleDot className="w-4 h-4 text-amber-500 animate-pulse" />;
      case 'PENDING':
        return <Play className="w-4 h-4 text-zinc-400 animate-pulse" />;
      case 'CANCELLED':
        return <AlertCircle className="w-4 h-4 text-zinc-500" />;
    }
  };

  return (
    <aside className="w-80 h-screen bg-zinc-900 border-r border-zinc-800 flex flex-col select-none">
      {/* Sidebar Header */}
      <div className="p-4 border-b border-zinc-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Compass className="w-6 h-6 text-zinc-200" />
          <span className="font-semibold text-zinc-200 tracking-tight text-sm">DeepMind Research</span>
        </div>
        <button
          onClick={onNewTask}
          className="p-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700 hover:border-zinc-600 transition-all cursor-pointer flex items-center justify-center"
          title="New Research Task"
        >
          <Plus className="w-4 h-4" />
        </button>
      </div>

      {/* Search Input */}
      <div className="p-3 border-b border-zinc-800">
        <div className="relative flex items-center">
          <Search className="absolute left-3 w-4 h-4 text-zinc-500 pointer-events-none" />
          <input
            type="text"
            placeholder="Search query..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-zinc-950/50 text-zinc-200 pl-9 pr-3 py-1.5 text-xs rounded-lg border border-zinc-850 focus:border-zinc-705 focus:outline-none placeholder-zinc-650 transition-colors"
          />
        </div>
      </div>

      {/* Navigation Links */}
      <div className="p-2 border-b border-zinc-800 space-y-1">
        <button
          onClick={() => {
            navigate('/dashboard');
          }}
          className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg border text-xs font-mono font-medium transition-all cursor-pointer ${
            location.pathname === '/dashboard'
              ? 'bg-zinc-800/80 border-zinc-700 text-zinc-100'
              : 'bg-transparent border-transparent hover:bg-zinc-800/40 text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <LayoutDashboard className="w-4 h-4 text-zinc-550" />
          <span>Dashboard</span>
        </button>
      </div>

      {/* Task List */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        <div className="px-2 py-1.5 text-[10px] font-bold text-zinc-500 tracking-wider uppercase flex items-center gap-1">
          <History className="w-3 h-3" />
          <span>Research History</span>
        </div>

        {isLoading ? (
          <div className="flex flex-col items-center justify-center py-8 space-y-2">
            <div className="w-4 h-4 border-2 border-zinc-700 border-t-zinc-200 rounded-full animate-spin"></div>
            <span className="text-[10px] text-zinc-500 font-medium">Loading history...</span>
          </div>
        ) : filteredTasks.length === 0 ? (
          <div className="text-center py-8 text-xs text-zinc-500 font-medium px-4">
            No research tasks found
          </div>
        ) : (
          filteredTasks.map((task) => (
            <div
              key={task.task_id}
              onClick={() => onSelectTask(task.task_id)}
              className={`group flex flex-col p-2.5 rounded-lg border transition-all cursor-pointer ${
                activeTaskId === task.task_id
                  ? 'bg-zinc-800/80 border-zinc-700 text-zinc-100'
                  : 'bg-transparent border-transparent hover:bg-zinc-800/40 text-zinc-400 hover:text-zinc-200'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <span className="text-xs font-medium leading-relaxed truncate flex-1">
                  {task.query_preview}
                </span>
                <span className="shrink-0 mt-0.5">{getStatusIcon(task.status)}</span>
              </div>
              <div className="flex items-center justify-between mt-2 text-[10px] text-zinc-500">
                <span>{task.step_count} step{task.step_count !== 1 ? 's' : ''}</span>
                <span>
                  {new Date(task.created_at).toLocaleDateString([], {
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </span>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Footer */}
      <div className="p-3 border-t border-zinc-850 bg-zinc-900/50 flex items-center justify-between text-[11px] text-zinc-500">
        <span className="font-mono">v1.0.0-beta</span>
        <div className="flex items-center gap-1">
          <Settings className="w-3.5 h-3.5 hover:text-zinc-300 transition-colors cursor-pointer" />
        </div>
      </div>
    </aside>
  );
};
