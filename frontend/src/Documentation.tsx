import { lazy, Suspense, useRef, useState } from "react";
import { ArrowUpRight, BookOpen, FileText, FolderOpen, X } from "lucide-react";
import type { Project } from "./types";
import "./documentation.css";

const PdfReader = lazy(() => import("./PdfReader"));

function webLink(path: string) {
  try {
    const url = new URL(path);
    if (
      ["https:", "http:"].includes(url.protocol) &&
      !url.username &&
      !url.password
    )
      return url;
  } catch {
    // Local paths are displayed for reference, never opened by the server.
  }
}

export default function Documentation({
  projects,
  current,
}: {
  projects: Project[];
  current: string;
}) {
  const picker = useRef<HTMLInputElement>(null);
  const [document, setDocument] = useState<{
    name: string;
    source: File | string;
  } | null>(null);
  const references = projects
    .filter((p) => p.docs_path?.trim())
    .sort((a, b) => Number(b.slug === current) - Number(a.slug === current));
  return (
    <section className="docs-page" aria-label="Documentation">
      <header>
        <h1>Documentation</h1>
        <a
          className="button secondary"
          target="_blank"
          rel="noopener noreferrer"
          href="https://github.com/aaronx3011/agents-task-manager/issues/3"
        >
          <BookOpen size={16} /> Setup guide <ArrowUpRight size={14} />
        </a>
        <button
          className="button docs-open"
          onClick={() => picker.current?.click()}
        >
          <FolderOpen size={16} /> Open PDF
        </button>
        <input
          hidden
          ref={picker}
          type="file"
          accept=".pdf,application/pdf"
          aria-label="Choose PDF"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) setDocument({ name: file.name, source: file });
            event.target.value = "";
          }}
        />
      </header>
      {document ? (
        <>
          <div className="docs-title">
            <FileText size={18} />
            <strong title={document.name}>{document.name}</strong>
            {typeof document.source === "string" && (
              <a
                className="button"
                href={document.source}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open original <ArrowUpRight size={14} />
              </a>
            )}
            <button
              className="icon-button"
              aria-label="Close PDF"
              onClick={() => setDocument(null)}
            >
              <X size={18} />
            </button>
          </div>
          <Suspense fallback={<p role="status">Starting PDF viewer…</p>}>
            <PdfReader source={document.source} />
          </Suspense>
        </>
      ) : (
        <div className="docs-library">
          <p>
            Open a PDF from your device to read it here. Local files stay in
            your browser.
          </p>
          <h2>Project references</h2>
          {!references.length && (
            <p>
              No project documentation links yet. Add a documentation reference
              when creating a project.
            </p>
          )}
          {references.map((project) => {
            const url = webLink(project.docs_path);
            return (
              <article key={project.slug}>
                <div>
                  <strong>{project.name}</strong>
                  <small>{url?.hostname || project.docs_path}</small>
                </div>
                {url &&
                  (/\.pdf$/i.test(url.pathname) ? (
                    <button
                      className="button secondary"
                      onClick={() =>
                        setDocument({ name: project.name, source: url.href })
                      }
                    >
                      <FileText size={15} /> View PDF
                    </button>
                  ) : (
                    <a
                      className="button secondary"
                      target="_blank"
                      rel="noopener noreferrer"
                      href={url.href}
                    >
                      Open reference <ArrowUpRight size={14} />
                    </a>
                  ))}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
