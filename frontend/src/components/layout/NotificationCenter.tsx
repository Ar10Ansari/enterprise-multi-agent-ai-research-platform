import React from 'react';
import { Bell, Check, Trash2, AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import { useNotifications } from '../../context/NotificationContext';
import { motion, AnimatePresence } from 'framer-motion';

interface NotificationCenterProps {
  isOpen: boolean;
  onClose: () => void;
}

export const NotificationCenter: React.FC<NotificationCenterProps> = ({ isOpen, onClose }) => {
  const { notifications, markAsRead, markAllAsRead, clearAll } = useNotifications();

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <div className="fixed inset-0 z-45 bg-transparent" onClick={onClose} />
          
          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 10, scale: 0.98 }}
            transition={{ type: 'spring', stiffness: 400, damping: 28 }}
            className="absolute right-4 top-14 w-80 max-h-[420px] bg-zinc-950/95 border border-zinc-850 rounded-xl shadow-2xl z-50 flex flex-col font-mono text-xs overflow-hidden backdrop-blur-md"
          >
            {/* Header */}
            <div className="px-4 py-3 bg-zinc-900/60 border-b border-zinc-900 flex items-center justify-between">
              <span className="text-[10px] font-bold text-zinc-400 tracking-wider uppercase flex items-center gap-1.5">
                <Bell className="w-3.5 h-3.5 text-zinc-550" /> System Events
              </span>
              <div className="flex items-center gap-2">
                {notifications.some((n) => !n.read) && (
                  <button
                    onClick={markAllAsRead}
                    className="p-1 rounded text-zinc-500 hover:text-zinc-300 hover:bg-zinc-850/50 transition-colors cursor-pointer"
                    title="Mark all read"
                  >
                    <Check className="w-3.5 h-3.5" />
                  </button>
                )}
                <button
                  onClick={clearAll}
                  className="p-1 rounded text-zinc-550 hover:text-rose-400 hover:bg-zinc-850/50 transition-colors cursor-pointer"
                  title="Clear all"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* List */}
            <div className="flex-1 overflow-y-auto p-2 space-y-1.5 max-h-[300px]">
              {notifications.length === 0 ? (
                <div className="text-center py-10 text-zinc-600 text-xs font-mono font-medium">
                  No notifications recorded
                </div>
              ) : (
                notifications.map((notif) => (
                  <div
                    key={notif.id}
                    onClick={() => markAsRead(notif.id)}
                    className={`p-3 rounded-lg border transition-all cursor-pointer relative ${
                      notif.read
                        ? 'bg-zinc-950/40 border-zinc-900/40 text-zinc-550'
                        : 'bg-zinc-900/50 border-zinc-850 text-zinc-200'
                    }`}
                  >
                    <div className="flex items-start gap-2.5">
                      <span className="shrink-0 mt-0.5">
                        {notif.type === 'success' ? (
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                        ) : notif.type === 'error' ? (
                          <AlertTriangle className="w-3.5 h-3.5 text-rose-500" />
                        ) : (
                          <Info className="w-3.5 h-3.5 text-zinc-450" />
                        )}
                      </span>
                      <div className="space-y-1 min-w-0 flex-1">
                        <div className="flex items-center justify-between">
                          <span className={`text-[11px] font-semibold truncate ${notif.read ? 'text-zinc-500' : 'text-zinc-300'}`}>
                            {notif.title}
                          </span>
                          <span className="text-[8px] text-zinc-650 shrink-0">
                            {new Date(notif.timestamp).toLocaleTimeString([], {
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </span>
                        </div>
                        <p className="text-[10px] text-zinc-500 leading-normal line-clamp-2">
                          {notif.body}
                        </p>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Footer */}
            <div className="p-2 border-t border-zinc-900 bg-zinc-900/30 text-center">
              <button
                onClick={onClose}
                className="text-[9px] font-bold text-zinc-600 hover:text-zinc-400 transition-colors uppercase tracking-wider cursor-pointer"
              >
                Close Panel
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};
