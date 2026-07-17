import { useState } from 'react';
import type { Report } from '../api/client';
import { FileText, Compass, ExternalLink, Award, BookOpen, Calendar } from 'lucide-react';

interface ReportViewerProps {
  report: Report;
  query: string;
}

export const ReportViewer = ({ report, query }: ReportViewerProps) => {
  const [activeSection, setActiveSection] = useState<string>('summary');
  const [selectedCitationUrl, setSelectedCitationUrl] = useState<string | null>(null);

  const { content, citations, quality_score, generated_at } = report;
  const sections = content.sections || [];

  // Helper to scroll to target section ID
  const scrollTo = (id: string) => {
    setActiveSection(id);
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handleCitationClick = (url: string) => {
    setSelectedCitationUrl(url);
    const element = document.getElementById(`citation-${btoa(url).slice(0, 10)}`);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  };

  // Basic parser to render citation brackets [1], [2] as interactive links
  const renderContentWithCitations = (text: string) => {
    if (!text) return null;

    // Pattern to look for citation markers like [1], [http://...] or similar
    const citationRegex = /\[(\d+)\]/g;
    const parts = [];
    let lastIndex = 0;
    let match;

    while ((match = citationRegex.exec(text)) !== null) {
      const matchIndex = match.index;
      // Add text before the match
      if (matchIndex > lastIndex) {
        parts.push(text.substring(lastIndex, matchIndex));
      }

      const num = parseInt(match[1], 10);
      const citation = citations[num - 1];

      if (citation) {
        parts.push(
          <button
            key={`${matchIndex}-${num}`}
            onClick={() => handleCitationClick(citation.url)}
            className="px-1 text-[10px] font-mono font-bold text-amber-500 hover:text-amber-400 bg-amber-550/10 hover:bg-amber-550/20 border border-amber-500/20 rounded mx-0.5 cursor-pointer align-super"
            title={citation.title}
          >
            {num}
          </button>
        );
      } else {
        parts.push(match[0]);
      }

      lastIndex = citationRegex.lastIndex;
    }

    if (lastIndex < text.length) {
      parts.push(text.substring(lastIndex));
    }

    return <p className="leading-relaxed text-zinc-350 text-sm whitespace-pre-line">{parts.length > 0 ? parts : text}</p>;
  };

  return (
    <div className="flex-1 flex h-full bg-zinc-950 overflow-hidden text-zinc-200">
      {/* 1. Left Navigation Pane (Table of Contents & Quality Metrics) */}
      <nav className="w-64 border-r border-zinc-900 bg-zinc-950 p-4 space-y-6 shrink-0 hidden md:block overflow-y-auto">
        <div className="space-y-1">
          <span className="text-[10px] font-bold text-zinc-550 tracking-wider uppercase block">
            Table of Contents
          </span>
          <div className="space-y-1">
            <button
              onClick={() => scrollTo('summary')}
              className={`w-full text-left px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                activeSection === 'summary'
                  ? 'bg-zinc-900 text-zinc-150 border-l-2 border-zinc-500 pl-2'
                  : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Executive Summary
            </button>
            {sections.map((sec, idx) => {
              const secId = `section-${idx}`;
              return (
                <button
                  key={secId}
                  onClick={() => scrollTo(secId)}
                  className={`w-full text-left px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all cursor-pointer truncate ${
                    activeSection === secId
                      ? 'bg-zinc-900 text-zinc-150 border-l-2 border-zinc-500 pl-2'
                      : 'text-zinc-500 hover:text-zinc-300'
                  }`}
                >
                  {sec.heading}
                </button>
              );
            })}
          </div>
        </div>

        {/* Quality Score Board */}
        <div className="p-4 rounded-xl border border-zinc-900 bg-zinc-900/10 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-bold text-zinc-500 tracking-wider uppercase">
              Critic Review
            </span>
            <Award className="w-4 h-4 text-amber-500" />
          </div>

          <div className="text-center py-2 space-y-1">
            <span className="text-3xl font-mono font-bold text-zinc-200">
              {Math.round(quality_score * 100)}
            </span>
            <span className="text-[10px] text-zinc-500 font-medium block">Quality Index</span>
          </div>

          <div className="border-t border-zinc-900 pt-3 flex items-center justify-between text-[10px] text-zinc-500 font-mono">
            <span>Verified Sources</span>
            <span className="text-zinc-400 font-semibold">{citations.length}</span>
          </div>
        </div>
      </nav>

      {/* 2. Central Scrollable Document Viewer */}
      <main className="flex-1 overflow-y-auto px-8 py-8 space-y-8 select-text">
        {/* Document Header */}
        <div className="space-y-4 border-b border-zinc-900 pb-6">
          <div className="flex flex-wrap items-center gap-4 text-[10.5px] text-zinc-550 font-medium font-mono uppercase">
            <span className="flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5" /> Paper id: {report.report_id.slice(0, 8)}
            </span>
            <span className="flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5" />{' '}
              {new Date(generated_at).toLocaleDateString([], {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
              })}
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-zinc-100 font-sans leading-tight">
            {query}
          </h1>
        </div>

        {/* Executive Summary */}
        <section id="summary" className="space-y-3 pt-4">
          <h2 className="text-base font-semibold text-zinc-200 tracking-tight flex items-center gap-2">
            <Compass className="w-4.5 h-4.5 text-zinc-450" /> Executive Summary
          </h2>
          <div className="bg-zinc-900/35 border border-zinc-900/50 p-4 rounded-xl leading-relaxed text-zinc-350 text-sm italic">
            {content.summary}
          </div>
        </section>

        {/* Paper Sections */}
        {sections.map((sec, idx) => {
          const secId = `section-${idx}`;
          return (
            <section key={secId} id={secId} className="space-y-3 pt-6 border-t border-zinc-900/60">
              <h2 className="text-base font-semibold text-zinc-200 tracking-tight">
                {sec.heading}
              </h2>
              {renderContentWithCitations(sec.content)}
            </section>
          );
        })}
      </main>

      {/* 3. Right Citations Panel */}
      <aside className="w-80 border-l border-zinc-900 bg-zinc-950 p-4 hidden lg:block overflow-y-auto space-y-4 shrink-0">
        <div className="flex items-center gap-1.5 text-[10px] font-bold text-zinc-550 tracking-wider uppercase border-b border-zinc-900 pb-3">
          <BookOpen className="w-3.5 h-3.5" />
          <span>Bibliography ({citations.length})</span>
        </div>

        <div className="space-y-3">
          {citations.map((cit, idx) => {
            const index = idx + 1;
            const cardId = `citation-${btoa(cit.url).slice(0, 10)}`;
            const isSelected = selectedCitationUrl === cit.url;

            return (
              <div
                key={cit.url}
                id={cardId}
                className={`p-3 rounded-xl border transition-all space-y-2 ${
                  isSelected
                    ? 'border-amber-500/50 bg-amber-550/5 shadow-[0_0_12px_rgba(245,158,11,0.05)]'
                    : 'border-zinc-900 bg-zinc-900/10 hover:border-zinc-800'
                }`}
              >
                <div className="flex items-start gap-2.5">
                  <span className="w-5 h-5 rounded bg-zinc-900 border border-zinc-800 flex items-center justify-center font-mono text-[10px] font-bold text-zinc-400 shrink-0">
                    {index}
                  </span>
                  <div className="space-y-0.5 min-w-0">
                    <h4 className="text-[11px] font-medium text-zinc-350 leading-relaxed truncate" title={cit.title}>
                      {cit.title}
                    </h4>
                    <span className="text-[9px] font-mono text-zinc-500 block truncate">
                      {cit.domain}
                    </span>
                  </div>
                </div>

                {cit.snippet && (
                  <p className="text-[10px] text-zinc-500 leading-normal italic pl-7 border-l border-zinc-850">
                    &ldquo;{cit.snippet}&rdquo;
                  </p>
                )}

                <div className="pl-7 pt-1">
                  <a
                    href={cit.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-[9px] font-mono font-medium text-zinc-450 hover:text-zinc-200 transition-colors"
                  >
                    Source Link <ExternalLink className="w-2.5 h-2.5" />
                  </a>
                </div>
              </div>
            );
          })}
        </div>
      </aside>
    </div>
  );
};
