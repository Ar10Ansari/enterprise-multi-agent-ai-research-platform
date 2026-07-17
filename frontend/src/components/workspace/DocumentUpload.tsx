import React, { useState, useRef } from 'react';
import { UploadCloud, CheckCircle2, Loader2 } from 'lucide-react';
import { Button } from '../ui/Button';
import { useToast } from '../../context/ToastContext';

interface DocumentUploadProps {
  onUploadSuccess: () => void;
}

export const DocumentUpload: React.FC<DocumentUploadProps> = ({ onUploadSuccess }) => {
  const { showToast } = useToast();
  const [isDragActive, setIsDragActive] = useState(false);
  const [uploadState, setUploadState] = useState<'idle' | 'uploading' | 'processing' | 'success'>('idle');
  const [fileName, setFileName] = useState('');
  const [fileSize, setFileSize] = useState('');
  const [progress, setProgress] = useState(0);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const simulateIngestion = (name: string, size: number) => {
    setFileName(name);
    setFileSize((size / 1024).toFixed(1) + ' KB');
    setUploadState('uploading');
    setProgress(0);

    // Increment progress
    const interval = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(interval);
          setUploadState('processing');
          
          // Simulate backend embedding vector calculation
          setTimeout(() => {
            setUploadState('success');
            showToast(`Document "${name}" successfully ingested into internal index.`, 'success');
            
            // Add metadata entry to localStorage for KB list
            const savedDocs = localStorage.getItem('kb_documents');
            const docsList = savedDocs ? JSON.parse(savedDocs) : [];
            const newDoc = {
              id: Math.random().toString(36).slice(2, 9),
              title: name,
              size: (size / 1024).toFixed(1) + ' KB',
              tokens: Math.round(size * 0.45),
              uploadedAt: new Date().toISOString(),
            };
            localStorage.setItem('kb_documents', JSON.stringify([newDoc, ...docsList]));
            
            onUploadSuccess();
          }, 1500);

          return 100;
        }
        return prev + 25;
      });
    }, 300);
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setIsDragActive(true);
    } else if (e.type === 'dragleave') {
      setIsDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      simulateIngestion(file.name, file.size);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      simulateIngestion(file.name, file.size);
    }
  };

  return (
    <div className="space-y-4">
      <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase block">
        Document Reference Ingestion
      </span>

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.txt,.md,.docx"
        onChange={handleFileSelect}
        className="hidden"
      />

      <div
        onDragEnter={handleDrag}
        onDragOver={handleDrag}
        onDragLeave={handleDrag}
        onDrop={handleDrop}
        onClick={() => uploadState === 'idle' && fileInputRef.current?.click()}
        className={`border border-dashed rounded-xl p-8 text-center transition-all cursor-pointer ${
          isDragActive
            ? 'border-zinc-350 bg-zinc-900/40'
            : uploadState === 'idle'
            ? 'border-zinc-850 hover:border-zinc-700 bg-zinc-900/10 hover:bg-zinc-900/20'
            : 'border-zinc-850 bg-zinc-900/20 pointer-events-none'
        }`}
      >
        {uploadState === 'idle' && (
          <div className="space-y-3">
            <div className="w-10 h-10 rounded-lg bg-zinc-900/60 border border-zinc-850 flex items-center justify-center mx-auto text-zinc-550 group-hover:text-zinc-300">
              <UploadCloud className="w-5.5 h-5.5" />
            </div>
            <div className="space-y-1">
              <p className="text-xs font-semibold text-zinc-300">
                Drag and drop files to reference
              </p>
              <p className="text-[10.5px] text-zinc-550 font-mono">
                Supports PDF, Markdown, TXT (Max 15MB)
              </p>
            </div>
          </div>
        )}

        {uploadState === 'uploading' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between text-[11px] text-zinc-400 font-mono">
              <span className="truncate max-w-[200px]">{fileName}</span>
              <span>{progress}%</span>
            </div>
            <div className="w-full bg-zinc-950 rounded-full h-1.5 overflow-hidden border border-zinc-900">
              <div
                className="bg-zinc-350 h-1.5 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="text-[10px] text-zinc-550 font-mono">Transferring chunks to storage server...</p>
          </div>
        )}

        {uploadState === 'processing' && (
          <div className="space-y-3 flex flex-col items-center py-2">
            <Loader2 className="w-6 h-6 text-zinc-350 animate-spin" />
            <div className="space-y-0.5">
              <p className="text-xs font-semibold text-zinc-300">Vector Indexing...</p>
              <p className="text-[10px] text-zinc-550 font-mono">
                Extracting embeddings and generating semantic database chunks
              </p>
            </div>
          </div>
        )}

        {uploadState === 'success' && (
          <div className="space-y-4 flex flex-col items-center py-2">
            <CheckCircle2 className="w-7 h-7 text-emerald-500" />
            <div className="space-y-0.5">
              <p className="text-xs font-semibold text-zinc-300">Ingested Successfully</p>
              <p className="text-[10px] text-zinc-550 font-mono">
                {fileName} ({fileSize}) is searchable by retrieval agents
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={(e) => {
                e.stopPropagation();
                setUploadState('idle');
              }}
            >
              Upload Another
            </Button>
          </div>
        )}
      </div>
    </div>
  );
};
