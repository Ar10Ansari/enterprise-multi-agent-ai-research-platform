import React, { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Settings, Plus, BookOpen, Keyboard, Moon, Sun } from 'lucide-react';
import { Dialog } from '../ui/Dialog';
import { useTheme } from '../../context/ThemeContext';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
}

interface CommandItem {
  id: string;
  name: string;
  category: string;
  icon: React.ReactNode;
  action: () => void;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({ isOpen, onClose }) => {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const commands: CommandItem[] = [
    {
      id: 'new-task',
      name: 'Start New Research Task',
      category: 'Research',
      icon: <Plus className="w-4 h-4 text-zinc-400" />,
      action: () => {
        navigate('/');
        onClose();
      },
    },
    {
      id: 'knowledge-base',
      name: 'Browse Knowledge Base Documents',
      category: 'Research',
      icon: <BookOpen className="w-4 h-4 text-zinc-400" />,
      action: () => {
        navigate('/');
        // Trigger hash / state toggle to KB browser
        setTimeout(() => {
          const btn = document.getElementById('kb-browser-tab-trigger');
          if (btn) btn.click();
        }, 100);
        onClose();
      },
    },
    {
      id: 'settings',
      name: 'Open Platform Settings',
      category: 'Preferences',
      icon: <Settings className="w-4 h-4 text-zinc-400" />,
      action: () => {
        navigate('/settings');
        onClose();
      },
    },
    {
      id: 'theme',
      name: `Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`,
      category: 'Preferences',
      icon: theme === 'dark' ? <Sun className="w-4 h-4 text-zinc-400" /> : <Moon className="w-4 h-4 text-zinc-400" />,
      action: () => {
        toggleTheme();
        onClose();
      },
    },
    {
      id: 'shortcuts',
      name: 'Show Keyboard Shortcuts Help',
      category: 'Help',
      icon: <Keyboard className="w-4 h-4 text-zinc-400" />,
      action: () => {
        const btn = document.getElementById('shortcuts-trigger');
        if (btn) btn.click();
        onClose();
      },
    },
  ];

  const filteredCommands = commands.filter((c) =>
    c.name.toLowerCase().includes(query.toLowerCase())
  );

  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setSelectedIndex(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [isOpen]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!isOpen) return;

      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setSelectedIndex((prev) => (prev + 1) % Math.max(1, filteredCommands.length));
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setSelectedIndex((prev) => (prev - 1 + filteredCommands.length) % Math.max(1, filteredCommands.length));
      } else if (e.key === 'Enter') {
        e.preventDefault();
        if (filteredCommands[selectedIndex]) {
          filteredCommands[selectedIndex].action();
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, selectedIndex, filteredCommands]);

  return (
    <Dialog isOpen={isOpen} onClose={onClose} maxWidth="md">
      <div className="space-y-4">
        <div className="relative flex items-center border-b border-zinc-900 pb-3">
          <Search className="absolute left-3 w-4 h-4 text-zinc-550 pointer-events-none" />
          <input
            ref={inputRef}
            type="text"
            placeholder="Type a command or search platform..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
            className="w-full bg-transparent text-zinc-150 pl-10 pr-4 py-1 text-xs focus:outline-none placeholder-zinc-600 font-mono"
          />
        </div>

        <div className="max-h-60 overflow-y-auto space-y-1.5 pr-1">
          {filteredCommands.length === 0 ? (
            <div className="text-center py-6 text-xs text-zinc-500 font-mono">
              No matching commands found.
            </div>
          ) : (
            filteredCommands.map((cmd, idx) => {
              const isSelected = idx === selectedIndex;
              return (
                <div
                  key={cmd.id}
                  onClick={cmd.action}
                  className={`flex items-center justify-between p-2.5 rounded-lg border transition-all cursor-pointer select-none ${
                    isSelected
                      ? 'bg-zinc-900 border-zinc-800 text-zinc-150'
                      : 'bg-transparent border-transparent text-zinc-500 hover:text-zinc-350'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    {cmd.icon}
                    <span className="text-xs font-mono font-medium leading-none">{cmd.name}</span>
                  </div>
                  <span className="text-[9px] font-mono font-bold text-zinc-600 uppercase">
                    {cmd.category}
                  </span>
                </div>
              );
            })
          )}
        </div>

        <div className="border-t border-zinc-900 pt-3 flex items-center justify-between text-[9px] text-zinc-550 font-mono">
          <div className="flex items-center gap-3">
            <span>↑↓ to navigate</span>
            <span>↵ to select</span>
          </div>
          <span>esc to close</span>
        </div>
      </div>
    </Dialog>
  );
};
