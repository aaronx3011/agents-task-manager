/// <reference types="vite/client" />
import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Minus, Plus } from "lucide-react";
import { getDocument, GlobalWorkerOptions, TextLayer } from "pdfjs-dist";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import "./pdf-reader.css";

GlobalWorkerOptions.workerSrc = worker;

export default function PdfReader({
  source,
  unavailable = "Preview unavailable. Open the original, or download it and use Open PDF.",
}: {
  source: File | string;
  /** Shown when a linked PDF can't be fetched or read. */
  unavailable?: string;
}) {
  const [pdf, setPdf] = useState<PDFDocumentProxy>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setPdf(undefined);
    setError("");
    const url =
      typeof source === "string" ? source : URL.createObjectURL(source);
    const loading = getDocument({ url });
    loading.promise
      .then((doc) => {
        if (active) setPdf(doc);
      })
      .catch((reason) => {
        if (active)
          setError(
            reason?.name === "PasswordException"
              ? "This PDF is password protected. Open it in your device’s PDF reader."
              : typeof source === "string"
                ? unavailable
                : "Could not read this file. Choose a valid PDF.",
          );
      });
    return () => {
      active = false;
      void loading.destroy();
      if (typeof source !== "string") URL.revokeObjectURL(url);
    };
  }, [source, unavailable]);
  if (error) return <p role="alert">{error}</p>;
  if (!pdf) return <p role="status">Loading PDF…</p>;
  return <Pages pdf={pdf} />;
}

function Pages({ pdf }: { pdf: PDFDocumentProxy }) {
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState(100);
  const [width, setWidth] = useState(0);
  const [error, setError] = useState(false);
  const viewport = useRef<HTMLDivElement>(null);
  const sheet = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.floor(entry.contentRect.width)),
    );
    observer.observe(viewport.current!);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    const container = sheet.current;
    if (!width || !container) return;
    let active = true;
    let render: RenderTask | undefined;
    let text: TextLayer | undefined;
    setError(false);
    container.replaceChildren();
    viewport.current?.scrollTo(0, 0);
    pdf
      .getPage(page)
      .then(async (item) => {
        if (!active) return;
        const base = item.getViewport({ scale: 1 });
        const scale = ((width / base.width) * zoom) / 100;
        const view = item.getViewport({ scale });
        const density = Math.min(
          window.devicePixelRatio,
          2,
          Math.sqrt(12000000 / (view.width * view.height)),
          8192 / Math.max(view.width, view.height),
        );
        const canvas = document.createElement("canvas");
        canvas.width = Math.ceil(view.width * density);
        canvas.height = Math.ceil(view.height * density);
        canvas.style.width = view.width + "px";
        canvas.style.height = view.height + "px";
        canvas.setAttribute("aria-label", "PDF page " + page);
        const layer = document.createElement("div");
        layer.className = "docs-text";
        layer.style.setProperty(
          "--total-scale-factor",
          String(scale * base.userUnit),
        );
        container.append(canvas, layer);
        render = item.render({
          canvas,
          viewport: view,
          transform: [density, 0, 0, density, 0, 0],
        });
        await render.promise;
        if (!active) return;
        text = new TextLayer({
          container: layer,
          viewport: view,
          textContentSource: item.streamTextContent(),
        });
        await text.render().catch(() => layer.remove());
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => {
      active = false;
      render?.cancel();
      text?.cancel();
    };
  }, [pdf, page, width, zoom]);
  return (
    <>
      <div className="docs-tools" role="group" aria-label="PDF controls">
        <button
          className="icon-button"
          aria-label="Previous PDF page"
          disabled={page === 1}
          onClick={() => setPage(page - 1)}
        >
          <ChevronLeft size={18} />
        </button>
        <span aria-live="polite">
          Page {page} of {pdf.numPages}
        </span>
        <button
          className="icon-button"
          aria-label="Next PDF page"
          disabled={page === pdf.numPages}
          onClick={() => setPage(page + 1)}
        >
          <ChevronRight size={18} />
        </button>
        <button
          className="icon-button"
          aria-label="Zoom out"
          disabled={zoom <= 50}
          onClick={() => setZoom(zoom - 25)}
        >
          <Minus size={16} />
        </button>
        <button
          className="button"
          onClick={() => setZoom(100)}
          title="Fit width"
          aria-label="Fit width"
        >
          {zoom === 100 ? "Fit width" : zoom + "%"}
        </button>
        <button
          className="icon-button"
          aria-label="Zoom in"
          disabled={zoom >= 300}
          onClick={() => setZoom(zoom + 25)}
        >
          <Plus size={16} />
        </button>
      </div>
      <div
        className="docs-viewport"
        ref={viewport}
        tabIndex={0}
        role="region"
        aria-label="PDF page"
      >
        {error && <p role="alert">Could not display this page.</p>}
        <div className="docs-sheet" ref={sheet} hidden={error} />
      </div>
    </>
  );
}
