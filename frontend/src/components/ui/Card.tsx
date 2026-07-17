import React from 'react';

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'elevated' | 'glass' | 'dashed';
}

export const Card = React.forwardRef<HTMLDivElement, CardProps>(
  ({ children, variant = 'default', className = '', ...props }, ref) => {
    const baseStyle = 'rounded-xl transition-all border';
    
    const variants = {
      default: 'bg-zinc-900/30 border-zinc-900/80 text-zinc-200',
      elevated: 'bg-zinc-900/90 border-zinc-800 text-zinc-100 shadow-xl shadow-black/40',
      glass: 'backdrop-blur-md bg-zinc-950/40 border-zinc-850/50 shadow-[inset_0_1px_0_rgba(255,255,255,0.03)] text-zinc-200',
      dashed: 'bg-transparent border-dashed border-zinc-800 hover:border-zinc-700 text-zinc-400',
    };

    return (
      <div
        ref={ref}
        className={`${baseStyle} ${variants[variant]} ${className}`}
        {...props}
      >
        {children}
      </div>
    );
  }
);

Card.displayName = 'Card';
