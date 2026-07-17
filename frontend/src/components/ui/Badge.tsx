import React from 'react';

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info' | 'purple';
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  className = '',
  ...props
}) => {
  const baseStyle =
    'inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-mono font-medium border uppercase tracking-wider select-none';

  const variants = {
    default: 'bg-zinc-800 text-zinc-400 border-zinc-700/60',
    success: 'bg-emerald-950/30 text-emerald-400 border-emerald-900/35',
    warning: 'bg-amber-950/30 text-amber-400 border-amber-900/35',
    error: 'bg-rose-950/30 text-rose-400 border-rose-900/35',
    info: 'bg-blue-950/30 text-blue-400 border-blue-900/35',
    purple: 'bg-purple-950/30 text-purple-400 border-purple-900/35',
  };

  return (
    <span className={`${baseStyle} ${variants[variant]} ${className}`} {...props}>
      {children}
    </span>
  );
};
