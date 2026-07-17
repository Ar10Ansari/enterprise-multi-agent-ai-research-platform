import { forwardRef } from 'react';
import { motion } from 'framer-motion';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ children, variant = 'secondary', size = 'md', isLoading, className = '', ...props }, ref) => {
    const baseStyle =
      'inline-flex items-center justify-center font-medium transition-all rounded-lg cursor-pointer focus:outline-none focus:ring-1 focus:ring-zinc-550 border disabled:opacity-50 disabled:cursor-not-allowed select-none';
    
    const variants = {
      primary: 'bg-zinc-100 hover:bg-zinc-200 text-zinc-950 border-zinc-100 hover:border-zinc-200 active:scale-[0.98]',
      secondary: 'bg-zinc-900 hover:bg-zinc-800 text-zinc-150 border-zinc-800 hover:border-zinc-700 active:scale-[0.98]',
      outline: 'bg-transparent hover:bg-zinc-900/30 text-zinc-300 border-zinc-850 hover:border-zinc-750 active:scale-[0.98]',
      danger: 'bg-rose-950/20 hover:bg-rose-950/40 text-rose-400 border-rose-900/30 hover:border-rose-900/50 active:scale-[0.98]',
      ghost: 'bg-transparent border-transparent hover:bg-zinc-900/40 text-zinc-400 hover:text-zinc-200',
    };

    const sizes = {
      sm: 'px-2.5 py-1 text-xs',
      md: 'px-3.5 py-1.5 text-xs',
      lg: 'px-5 py-2.5 text-sm',
    };

    return (
      <motion.button
        ref={ref as any}
        whileTap={{ scale: 0.98 }}
        className={`${baseStyle} ${variants[variant]} ${sizes[size]} ${className}`}
        {...(props as any)}
      >
        {isLoading ? (
          <div className="flex items-center justify-center gap-1.5">
            <div className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
            <span>Processing...</span>
          </div>
        ) : (
          children
        )}
      </motion.button>
    );
  }
);

Button.displayName = 'Button';
