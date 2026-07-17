import React, { useState, useEffect } from 'react';
import { BookOpen, FileText, Calendar, Coins, Trash2 } from 'lucide-react';
import { Card } from '../ui/Card';
import { useToast } from '../../context/ToastContext';

interface DocumentMetadata {
  id: string;
  title: string;
  size: string;
  tokens: number;
  uploadedAt: string;
}

interface KnowledgeBaseProps {
  refreshTrigger: number;
}

export const KnowledgeBase: React.FC<KnowledgeBaseProps> = ({ refreshTrigger }) => {
  const { showToast } = useToast();
  const [documents, setDocuments] = useState<DocumentMetadata[]>([]);

  useEffect(() => {
    const saved = localStorage.getItem('kb_documents');
    if (saved) {
      try {
        setDocuments(JSON.parse(saved));
      } catch {
        setDocuments([]);
      }
    } else {
      // Default seed document
      const defaultDocs = [
        {
          id: 'seed-1',
          title: 'DeepMind Research Strategy 2026.pdf',
          size: '4.2 MB',
          tokens: 184500,
          uploadedAt: new Date(Date.now() - 86400000 * 3).toISOString(),
        },
        {
          id: 'seed-2',
          title: 'LangGraph State Checkpoint Schema.md',
          size: '124 KB',
          tokens: 5800,
          uploadedAt: new Date(Date.now() - 86400000).toISOString(),
        }
      ];
      localStorage.setItem('kb_documents', JSON.stringify(defaultDocs));
      setDocuments(defaultDocs);
    }
  }, [refreshTrigger]);

  const handleDelete = (id: string, title: string) => {
    const updated = documents.filter((doc) => doc.id !== id);
    localStorage.setItem('kb_documents', JSON.stringify(updated));
    setDocuments(updated);
    showToast(`Removed "${title}" reference index.`, 'info');
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between border-b border-zinc-900 pb-3">
        <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase flex items-center gap-1.5">
          <BookOpen className="w-3.5 h-3.5 text-zinc-500" /> Reference Index ({documents.length})
        </span>
      </div>

      {documents.length === 0 ? (
        <div className="text-center py-10 rounded-xl border border-dashed border-zinc-900 text-zinc-650 font-mono text-xs">
          No custom reference documents loaded. Ingest files to seed the corpus.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {documents.map((doc) => (
            <Card key={doc.id} variant="default" className="p-4 border-zinc-900/60 flex flex-col justify-between hover:border-zinc-800 transition-colors">
              <div className="space-y-3 min-w-0">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2 min-w-0">
                    <FileText className="w-4 h-4 text-zinc-500 shrink-0" />
                    <span className="text-xs font-semibold text-zinc-350 truncate block" title={doc.title}>
                      {doc.title}
                    </span>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id, doc.title)}
                    className="p-1 rounded hover:bg-zinc-900 text-zinc-650 hover:text-rose-400 transition-all cursor-pointer shrink-0"
                    title="Remove document index"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>

                <div className="flex flex-wrap items-center gap-4 text-[10px] text-zinc-500 font-mono">
                  <span className="flex items-center gap-1">
                    <Coins className="w-3 h-3 text-zinc-600" /> {doc.tokens.toLocaleString()} tokens
                  </span>
                  <span className="flex items-center gap-1">
                    <Calendar className="w-3 h-3 text-zinc-600" />{' '}
                    {new Date(doc.uploadedAt).toLocaleDateString([], {
                      month: 'short',
                      day: 'numeric',
                    })}
                  </span>
                  <span className="text-zinc-600">[{doc.size}]</span>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
