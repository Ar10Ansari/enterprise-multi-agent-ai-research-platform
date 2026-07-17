import React, { useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { useToast } from '../context/ToastContext';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Key, Shield, Sliders, Palette, RefreshCw } from 'lucide-react';

export const Settings: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const { showToast } = useToast();

  const [geminiKey, setGeminiKey] = useState(() => localStorage.getItem('GEMINI_API_KEY') || '');
  const [tavilyKey, setTavilyKey] = useState(() => localStorage.getItem('TAVILY_API_KEY') || '');
  const [defaultModel, setDefaultModel] = useState(() => localStorage.getItem('DEFAULT_MODEL') || 'gemini-2.5-flash');
  const [maxLoops, setMaxLoops] = useState(() => localStorage.getItem('MAX_LOOPS') || '15');

  const handleSaveKeys = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem('GEMINI_API_KEY', geminiKey);
    localStorage.setItem('TAVILY_API_KEY', tavilyKey);
    showToast('API credentials saved securely in client storage.', 'success');
  };

  const handleSaveParameters = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem('DEFAULT_MODEL', defaultModel);
    localStorage.setItem('MAX_LOOPS', maxLoops);
    showToast('Platform parameters updated successfully.', 'success');
  };

  const handleResetCache = () => {
    localStorage.removeItem('notifications');
    localStorage.removeItem('kb_documents');
    showToast('Cleared client logs and custom reference indexes.', 'info');
    setTimeout(() => window.location.reload(), 1000);
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 md:p-8 space-y-8 max-w-4xl mx-auto select-none">
      {/* Page Title */}
      <div className="space-y-1">
        <h1 className="text-xl font-bold tracking-tight text-zinc-150 uppercase font-mono">
          System Preferences
        </h1>
        <p className="text-xs text-zinc-550 leading-relaxed font-mono">
          Configure external models, credentials, and console interface settings.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* 1. API Keys configuration */}
        <Card variant="glass" className="p-5 flex flex-col justify-between">
          <form onSubmit={handleSaveKeys} className="space-y-4">
            <div className="flex items-center gap-2 text-zinc-350 border-b border-zinc-900 pb-3">
              <Key className="w-4 h-4 text-zinc-500" />
              <span className="text-xs font-semibold uppercase tracking-wider font-mono">
                API Credentials
              </span>
            </div>
            
            <div className="space-y-3">
              <Input
                label="Gemini API Key"
                type="password"
                placeholder="Enter Gemini API Key..."
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
                helperText="Stored locally in your browser sandbox."
              />
              <Input
                label="Tavily API Key"
                type="password"
                placeholder="Enter Tavily Search Key..."
                value={tavilyKey}
                onChange={(e) => setTavilyKey(e.target.value)}
                helperText="Required for real-time web search agent routing."
              />
            </div>

            <div className="pt-2 flex justify-end">
              <Button type="submit" variant="primary" size="sm">
                Save Credentials
              </Button>
            </div>
          </form>
        </Card>

        {/* 2. Run Parameters configuration */}
        <Card variant="glass" className="p-5 flex flex-col justify-between">
          <form onSubmit={handleSaveParameters} className="space-y-4">
            <div className="flex items-center gap-2 text-zinc-350 border-b border-zinc-900 pb-3">
              <Sliders className="w-4 h-4 text-zinc-500" />
              <span className="text-xs font-semibold uppercase tracking-wider font-mono">
                Operator Settings
              </span>
            </div>

            <div className="space-y-3">
              <div className="flex flex-col gap-1.5">
                <label className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">
                  Default LLM Model
                </label>
                <select
                  value={defaultModel}
                  onChange={(e) => setDefaultModel(e.target.value)}
                  className="bg-zinc-950/65 text-zinc-150 text-xs px-3.5 py-2 rounded-lg border border-zinc-850 focus:border-zinc-700 focus:outline-none font-mono cursor-pointer"
                >
                  <option value="gemini-2.5-flash">Gemini 2.5 Flash (Default)</option>
                  <option value="gemini-2.5-pro">Gemini 2.5 Pro (Analytical)</option>
                  <option value="mock-llm">Mock LLM Provider (Offline)</option>
                </select>
              </div>

              <Input
                label="Max Steps Limit"
                type="number"
                min="5"
                max="50"
                value={maxLoops}
                onChange={(e) => setMaxLoops(e.target.value)}
                helperText="Graph loop breaker step count safeguards."
              />
            </div>

            <div className="pt-2 flex justify-end">
              <Button type="submit" variant="primary" size="sm">
                Apply Parameters
              </Button>
            </div>
          </form>
        </Card>

        {/* 3. Theme & UI configuration */}
        <Card variant="glass" className="p-5 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-zinc-350 border-b border-zinc-900 pb-3">
              <Palette className="w-4 h-4 text-zinc-500" />
              <span className="text-xs font-semibold uppercase tracking-wider font-mono">
                Aesthetics
              </span>
            </div>

            <div className="flex items-center justify-between text-xs text-zinc-400 font-mono py-2">
              <span>Active color palette</span>
              <button
                onClick={toggleTheme}
                className="px-3.5 py-1.5 rounded-lg bg-zinc-900 border border-zinc-800 text-zinc-250 font-bold hover:bg-zinc-800 hover:text-zinc-150 cursor-pointer transition-all select-none"
              >
                {theme === 'dark' ? 'Dark theme (Sleek Zinc)' : 'Light theme (Clean Slate)'}
              </button>
            </div>
          </div>
        </Card>

        {/* 4. Security & Reset Cache */}
        <Card variant="glass" className="p-5 flex flex-col justify-between border-rose-950/20">
          <div className="space-y-4">
            <div className="flex items-center gap-2 text-rose-400 border-b border-zinc-900 pb-3">
              <Shield className="w-4 h-4 text-rose-500" />
              <span className="text-xs font-semibold uppercase tracking-wider font-mono">
                System Diagnostics
              </span>
            </div>

            <p className="text-[11px] text-zinc-500 font-mono leading-relaxed">
              Flush locally cached logs, document indices, and configurations.
            </p>

            <div className="pt-2 flex justify-end">
              <Button onClick={handleResetCache} variant="danger" size="sm" className="gap-2">
                <RefreshCw className="w-3.5 h-3.5" /> Purge Client Cache
              </Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
