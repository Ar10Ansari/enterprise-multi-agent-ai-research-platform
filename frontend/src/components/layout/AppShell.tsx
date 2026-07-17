import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bell, Sun, Moon, Keyboard, Command, Sparkles } from 'lucide-react';
import { Sidebar } from '../Sidebar';
import { CommandPalette } from './CommandPalette';
import { NotificationCenter } from './NotificationCenter';
import { Dialog } from '../ui/Dialog';
import { useTheme } from '../../context/ThemeContext';
import { useNotifications } from '../../context/NotificationContext';
import { apiClient } from '../../api/client';
import type { TaskListItem } from '../../api/client';
import { useQuery } from '@tanstack/react-query';

interface AppShellProps {
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { unreadCount } = useNotifications();

  // Dialog / Panel States
  const [isCommandOpen, setIsCommandOpen] = useState(false);
  const [isNotificationsOpen, setIsNotificationsOpen] = useState(false);
  const [isShortcutsOpen, setIsShortcutsOpen] = useState(false);
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);

  // Fetch task history for Sidebar
  const { data: tasks = [], isLoading: isTasksLoading } = useQuery<TaskListItem[]>({
    queryKey: ['tasks'],
    queryFn: async () => {
      const data = await apiClient.listTasks();
      return data;
    },
    refetchInterval: 5000, // Poll list every 5s
  });

  // Handle active task synchronization
  useEffect(() => {
    // If we have tasks and none is selected, select the first one
    if (tasks.length > 0 && !activeTaskId) {
      setActiveTaskId(tasks[0].task_id);
    }
  }, [tasks, activeTaskId]);

  // Global Keyboard Shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Cmd/Ctrl + K -> Command Palette
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setIsCommandOpen((prev) => !prev);
      }
      // Cmd/Ctrl + Alt + N -> New Task Form
      if ((e.metaKey || e.ctrlKey) && e.altKey && e.key === 'n') {
        e.preventDefault();
        navigate('/');
        // Trigger New Task action
        setTimeout(() => {
          const btn = document.getElementById('new-task-trigger-btn');
          if (btn) btn.click();
        }, 100);
      }
      // Cmd/Ctrl + Alt + S -> Settings
      if ((e.metaKey || e.ctrlKey) && e.altKey && e.key === 's') {
        e.preventDefault();
        navigate('/settings');
      }
      // Shift + ? -> Help modal
      if (e.shiftKey && e.key === '?') {
        // Only if not inside input
        const tag = document.activeElement?.tagName.toLowerCase();
        if (tag !== 'input' && tag !== 'textarea') {
          e.preventDefault();
          setIsShortcutsOpen(true);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [navigate]);

  const handleSelectTask = (taskId: string) => {
    setActiveTaskId(taskId);
    navigate(`/?taskId=${taskId}`);
  };

  const handleNewTask = () => {
    setActiveTaskId(null);
    navigate('/');
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-zinc-950 text-zinc-150">
      {/* 1. Sidebar Nav */}
      <Sidebar
        tasks={tasks}
        activeTaskId={activeTaskId}
        onSelectTask={handleSelectTask}
        onNewTask={handleNewTask}
        isLoading={isTasksLoading}
      />

      {/* 2. Main Container */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        {/* Top Header */}
        <header className="h-12 border-b border-zinc-900 bg-zinc-950/70 backdrop-blur-md px-6 flex items-center justify-between shrink-0 select-none z-10">
          {/* Left branding segment */}
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-xs font-semibold text-zinc-350 tracking-tight font-mono uppercase bg-zinc-900/60 border border-zinc-850 px-2 py-0.5 rounded">
              <Sparkles className="w-3.5 h-3.5 text-zinc-400" /> Platform Console
            </span>
          </div>

          {/* Right quick actions */}
          <div className="flex items-center gap-2.5">
            {/* Search/Command Bar trigger */}
            <button
              onClick={() => setIsCommandOpen(true)}
              className="px-2.5 py-1.5 rounded-lg bg-zinc-900/40 hover:bg-zinc-900 border border-zinc-850 hover:border-zinc-750 transition-all flex items-center gap-2 text-zinc-500 hover:text-zinc-350 cursor-pointer select-none text-[11px] font-mono"
            >
              <Command className="w-3 h-3" />
              <span>Search platform...</span>
              <kbd className="text-[9px] bg-zinc-950 border border-zinc-800 px-1 py-0.5 rounded text-zinc-650 font-sans">
                ⌘K
              </kbd>
            </button>

            {/* Help/Keyboard shortcuts */}
            <button
              id="shortcuts-trigger"
              onClick={() => setIsShortcutsOpen(true)}
              className="p-1.5 rounded-lg hover:bg-zinc-900 text-zinc-500 hover:text-zinc-350 transition-colors cursor-pointer"
              title="Keyboard Shortcuts"
            >
              <Keyboard className="w-4 h-4" />
            </button>

            {/* Notification Center */}
            <div className="relative">
              <button
                onClick={() => setIsNotificationsOpen((prev) => !prev)}
                className="p-1.5 rounded-lg hover:bg-zinc-900 text-zinc-500 hover:text-zinc-350 transition-colors cursor-pointer relative"
                title="System Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 w-2 h-2 bg-emerald-500 rounded-full animate-pulse border border-zinc-950" />
                )}
              </button>
              <NotificationCenter
                isOpen={isNotificationsOpen}
                onClose={() => setIsNotificationsOpen(false)}
              />
            </div>

            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              className="p-1.5 rounded-lg hover:bg-zinc-900 text-zinc-500 hover:text-zinc-350 transition-colors cursor-pointer"
              title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
        </header>

        {/* Workspace Body */}
        <main className="flex-1 min-h-0 overflow-hidden flex flex-col bg-zinc-950 relative">
          {children}
        </main>
      </div>

      {/* Global Command Palette Dialog */}
      <CommandPalette isOpen={isCommandOpen} onClose={() => setIsCommandOpen(false)} />

      {/* Global Shortcuts Help Dialog */}
      <Dialog isOpen={isShortcutsOpen} onClose={() => setIsShortcutsOpen(false)} title="Platform Keyboard Shortcuts">
        <div className="space-y-4 font-mono text-xs">
          <p className="text-zinc-500 leading-relaxed text-[11px]">
            Execute system-wide commands instantly with custom keyboard triggers:
          </p>
          <div className="space-y-2.5 divide-y divide-zinc-900">
            <div className="flex items-center justify-between py-1.5">
              <span className="text-zinc-400">Open Command Palette</span>
              <kbd className="px-2 py-0.5 bg-zinc-900 border border-zinc-800 rounded text-zinc-300">
                Cmd/Ctrl + K
              </kbd>
            </div>
            <div className="flex items-center justify-between py-1.5">
              <span className="text-zinc-400">Compose New Research</span>
              <kbd className="px-2 py-0.5 bg-zinc-900 border border-zinc-800 rounded text-zinc-300">
                Cmd/Ctrl + Alt + N
              </kbd>
            </div>
            <div className="flex items-center justify-between py-1.5">
              <span className="text-zinc-400">Open Settings Router</span>
              <kbd className="px-2 py-0.5 bg-zinc-900 border border-zinc-800 rounded text-zinc-300">
                Cmd/Ctrl + Alt + S
              </kbd>
            </div>
            <div className="flex items-center justify-between py-1.5">
              <span className="text-zinc-400">Toggle Shortcuts Menu</span>
              <kbd className="px-2 py-0.5 bg-zinc-900 border border-zinc-800 rounded text-zinc-300">
                Shift + ?
              </kbd>
            </div>
            <div className="flex items-center justify-between py-1.5">
              <span className="text-zinc-400">Submit Form / Command</span>
              <kbd className="px-2 py-0.5 bg-zinc-900 border border-zinc-800 rounded text-zinc-300">
                Cmd/Ctrl + Enter
              </kbd>
            </div>
          </div>
        </div>
      </Dialog>
    </div>
  );
};
