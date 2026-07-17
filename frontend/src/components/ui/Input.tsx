import { forwardRef } from 'react';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, helperText, className = '', type = 'text', ...props }, ref) => {
    return (
      <div className="flex flex-col gap-1.5 w-full">
        {label && (
          <label className="text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">
            {label}
          </label>
        )}
        <input
          ref={ref}
          type={type}
          className={`w-full bg-zinc-950/65 text-zinc-150 text-xs px-3.5 py-2 rounded-lg border border-zinc-850 focus:border-zinc-700 focus:outline-none placeholder-zinc-600 transition-all font-mono ${
            error ? 'border-rose-900/60 focus:border-rose-700' : ''
          } ${className}`}
          {...props}
        />
        {error && (
          <span className="text-[10px] text-rose-500 font-medium font-mono">{error}</span>
        )}
        {!error && helperText && (
          <span className="text-[10px] text-zinc-500 font-medium font-mono">{helperText}</span>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';
