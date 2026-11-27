import { useState } from 'react';
import { Check, Copy, Download, FileText } from 'lucide-react';
import { PROJECT_FILES, type ProjectFileEntry } from './data/projectFiles';

export default function App() {
  const [selectedId, setSelectedId] = useState<string>(PROJECT_FILES[0].id);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const activeFile = PROJECT_FILES.find((f) => f.id === selectedId) ?? PROJECT_FILES[0];

  const handleCopy = async (file: ProjectFileEntry) => {
    try {
      await navigator.clipboard.writeText(file.content);
      setCopiedId(file.id);
      setTimeout(() => setCopiedId((prev) => (prev === file.id ? null : prev)), 1800);
    } catch {
      // Clipboard unavailable
    }
  };

  const handleDownload = (file: ProjectFileEntry) => {
    const blob = new Blob([file.content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = file.filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-8">
          <h1 className="font-display text-base font-bold text-slate-900 whitespace-nowrap">
            Personal Expense Tracker and Budget Dashboard
          </h1>
          <span className="text-xs text-slate-500 whitespace-nowrap">
            Project Deliverable Files
          </span>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-6 py-8 lg:grid-cols-[300px_1fr] items-start">
        <aside className="rounded-lg border border-slate-200 bg-white divide-y divide-slate-100">
          {PROJECT_FILES.map((file) => {
            const isSelected = file.id === activeFile.id;
            return (
              <button
                key={file.id}
                type="button"
                onClick={() => setSelectedId(file.id)}
                className={`flex w-full items-center gap-2.5 px-4 py-2.5 text-left text-xs transition-colors ${
                  isSelected ? 'bg-slate-900 text-white font-medium' : 'text-slate-700 hover:bg-slate-50'
                }`}
              >
                <FileText className="h-3.5 w-3.5 shrink-0" />
                <span className="font-mono truncate">{file.path}</span>
              </button>
            );
          })}
        </aside>

        <section className="rounded-lg border border-slate-200 bg-white overflow-hidden">
          <div className="flex items-center justify-between gap-4 border-b border-slate-200 px-5 py-3.5">
            <span className="font-mono text-sm font-semibold text-slate-900 truncate">
              {activeFile.path}
            </span>
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => handleCopy(activeFile)}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 whitespace-nowrap"
              >
                {copiedId === activeFile.id ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-emerald-600" />
                    <span>Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5 text-slate-500" />
                    <span>Copy</span>
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={() => handleDownload(activeFile)}
                className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 whitespace-nowrap"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Download</span>
              </button>
            </div>
          </div>

          <div className="max-h-[680px] overflow-auto bg-slate-950 p-5">
            <pre className="font-mono text-xs leading-6 text-slate-100 whitespace-pre-wrap break-words">
              {activeFile.content}
            </pre>
          </div>
        </section>
      </main>
    </div>
  );
}
