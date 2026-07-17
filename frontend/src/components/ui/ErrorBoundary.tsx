import { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { Card } from './Card';
import { Button } from './Button';

interface Props {
  children?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
  }

  private handleReset = () => {
    this.setState({ hasError: false, error: null });
    window.location.reload();
  };

  public render() {
    if (this.state.hasError) {
      return (
        <div className="flex-1 flex items-center justify-center p-6 bg-zinc-950 min-h-[400px]">
          <Card variant="elevated" className="max-w-md w-full p-6 border-rose-900/30 space-y-4">
            <div className="flex items-center gap-3 text-rose-400">
              <AlertTriangle className="w-5 h-5 shrink-0" />
              <h2 className="text-sm font-semibold uppercase tracking-wider font-mono">
                Interface Error
              </h2>
            </div>
            <p className="text-xs text-zinc-400 leading-relaxed font-mono">
              An unexpected rendering crash occurred:
            </p>
            <div className="bg-zinc-950 p-3 rounded-lg border border-rose-950/45 font-mono text-[10px] text-rose-350/90 whitespace-pre-wrap overflow-x-auto max-h-40">
              {this.state.error?.toString()}
            </div>
            <div className="flex justify-end pt-2">
              <Button variant="outline" size="sm" onClick={this.handleReset} className="gap-2">
                <RefreshCw className="w-3 h-3" /> Refresh Application
              </Button>
            </div>
          </Card>
        </div>
      );
    }

    return this.props.children;
  }
}
