import { lazy, Suspense, useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  CloudOff,
  Download,
  FileText,
  Pencil,
  Search,
  Trash2,
  Upload,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { api, ApiError, unwrap } from "./api-client";
import type { Schemas } from "./api-client";
import { Age, Empty, ErrorState, Loading } from "./ui";
import "./documents.css";

const PdfReader = lazy(() => import("./PdfReader"));

type Navigate = (
  changes: Record<string, string | number | null>,
  push?: boolean,
) => void;
type Version = Schemas["DocumentVersion"];
type Detail = Schemas["DocumentDetail"];

const PAGE = 50;
const ACCEPTED_TEXT = /^(text\/|application\/(json|yaml|toml|xml|sql))/;

function fileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
function author(name: string) {
  return name.replace(/^agent:/, "Agent ") || "Unknown";
}
/** Send a file as multipart; the generated types describe the same fields. */
function multipart(fields: Record<string, string | File>) {
  const form = new FormData();
  Object.entries(fields).forEach(([name, value]) => form.set(name, value));
  return () => form;
}
function useStorage() {
  return useQuery({
    queryKey: ["documents", "storage"],
    queryFn: () => unwrap(api.GET("/api/v1/documents/storage")),
    // Notice by itself when the storage host comes back.
    refetchInterval: 20_000,
  });
}
function Problem({ error }: { error: Error | null }) {
  return error ? (
    <p className="doc-problem" role="alert">
      {error.message}
    </p>
  ) : null;
}
function fileUrl(id: number, version: Version) {
  return `/api/v1/documents/${id}/file?version=${version.number}`;
}
function FileLink({
  id,
  version,
  offline,
  children,
}: {
  id: number;
  version: Version;
  offline: boolean;
  children: ReactNode;
}) {
  if (offline)
    return (
      <button className="button secondary" disabled>
        {children}
      </button>
    );
  return (
    <a className="button secondary" href={fileUrl(id, version)} download>
      {children}
    </a>
  );
}

function Preview({
  document,
  version,
}: {
  document: Detail;
  version: Version;
}) {
  const text = useQuery({
    queryKey: ["documents", document.id, "text", version.number],
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/documents/{id}/text", {
          params: {
            path: { id: document.id },
            query: { version: version.number, limit: 200_000 },
          },
        }),
      ),
    staleTime: Infinity,
    retry: false,
  });
  if (text.isLoading) return <Loading label="Opening document…" />;
  if (text.error instanceof ApiError && text.error.status === 415)
    return (
      <Empty
        title="No preview for this file"
        description="Download it to open it."
      />
    );
  if (text.error)
    return <ErrorState error={text.error} retry={() => void text.refetch()} />;
  const body = text.data?.text || "";
  return (
    <>
      {version.content_type === "text/markdown" ? (
        <div className="markdown doc-text">
          <ReactMarkdown
            skipHtml
            remarkPlugins={[remarkGfm]}
            components={{
              a: ({ href, children }) => (
                <a href={href} target="_blank" rel="noopener noreferrer">
                  {children}
                </a>
              ),
              // Opening a document must not call the servers it mentions.
              img: ({ alt, src }) => (
                <a
                  href={typeof src === "string" ? src : undefined}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {alt || "Image"}
                </a>
              ),
            }}
          >
            {body}
          </ReactMarkdown>
        </div>
      ) : (
        <pre className="doc-text doc-plain">{body}</pre>
      )}
      {!body && <p className="doc-hint">This file is empty.</p>}
      {text.data?.next_offset && (
        <p className="doc-hint">
          Only the beginning is shown. Download the file to read all of it.
        </p>
      )}
    </>
  );
}

function DocumentPage({
  id,
  offline,
  canWrite,
  close,
}: {
  id: number;
  offline: boolean;
  canWrite: boolean;
  close: () => void;
}) {
  const client = useQueryClient();
  const [selected, setSelected] = useState<number | null>(null);
  const [editing, setEditing] = useState(false);
  const [removing, setRemoving] = useState(false);
  const picker = useRef<HTMLInputElement>(null);
  const path = { params: { path: { id } } };
  const query = useQuery({
    queryKey: ["documents", id],
    queryFn: () => unwrap(api.GET("/api/v1/documents/{id}", path)),
  });
  const refresh = () => client.invalidateQueries({ queryKey: ["documents"] });
  const edit = useMutation({
    mutationFn: (body: { title: string; description: string }) =>
      unwrap(api.PATCH("/api/v1/documents/{id}", { ...path, body })),
    onSuccess: () => {
      setEditing(false);
      void refresh();
    },
  });
  const addVersion = useMutation({
    mutationFn: ({ file, base }: { file: File; base: number }) =>
      unwrap(
        api.POST("/api/v1/documents/{id}/versions", {
          ...path,
          body: {},
          bodySerializer: multipart({ file, base_version: String(base) }),
        }),
      ),
    onSuccess: () => {
      setSelected(null);
      void refresh();
    },
  });
  const remove = useMutation({
    mutationFn: async () => {
      const { error, response } = await api.DELETE(
        "/api/v1/documents/{id}",
        path,
      );
      if (!response.ok)
        throw new ApiError(
          response.status,
          (error as { detail?: string } | undefined)?.detail ||
            `Request failed (${response.status})`,
        );
    },
    onSuccess: () => {
      close();
      void refresh();
    },
  });
  const document = query.data;
  if (query.isLoading) return <Loading label="Opening document…" />;
  if (!document)
    return (
      <>
        <button className="doc-back" onClick={close}>
          <ArrowLeft size={15} /> All documents
        </button>
        <ErrorState
          error={query.error || new Error("Document not found")}
          retry={() => void query.refetch()}
        />
      </>
    );
  const version =
    document.versions.find((item) => item.number === selected) ||
    document.current;
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    edit.mutate({
      title: String(form.get("title")),
      description: String(form.get("description")),
    });
  }
  return (
    <article className="doc-detail">
      <button className="doc-back" onClick={close}>
        <ArrowLeft size={15} /> All documents
      </button>
      {editing ? (
        <form className="doc-form" onSubmit={save}>
          <label>
            Title
            <input
              name="title"
              defaultValue={document.title}
              maxLength={200}
              required
              autoFocus
            />
          </label>
          <label>
            Description
            <textarea
              name="description"
              defaultValue={document.description}
              maxLength={1000}
              rows={2}
            />
          </label>
          <Problem error={edit.error} />
          <div className="doc-actions">
            <button className="button" disabled={edit.isPending}>
              Save
            </button>
            <button
              type="button"
              className="button secondary"
              onClick={() => setEditing(false)}
            >
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <header>
          <h2>{document.title}</h2>
          {document.description && <p>{document.description}</p>}
          <p className="doc-hint">
            {document.project_name} · {document.filename} ·{" "}
            {fileSize(version.size)} · version {version.number}, saved{" "}
            <Age value={version.created_at} /> by {author(version.created_by)}
          </p>
        </header>
      )}
      <div className="doc-actions">
        <FileLink id={id} version={version} offline={offline}>
          <Download size={14} /> Download
        </FileLink>
        {canWrite && (
          <>
            <input
              ref={picker}
              type="file"
              hidden
              aria-label="New version file"
              onChange={(event) => {
                const file = event.target.files?.[0];
                event.target.value = "";
                if (file)
                  addVersion.mutate({ file, base: document.current.number });
              }}
            />
            <button
              className="button secondary"
              disabled={offline || addVersion.isPending}
              onClick={() => picker.current?.click()}
            >
              <Upload size={14} />
              {addVersion.isPending ? "Saving…" : "Upload new version"}
            </button>
            {!editing && (
              <button
                className="button secondary"
                onClick={() => setEditing(true)}
              >
                <Pencil size={14} /> Edit details
              </button>
            )}
            {removing ? (
              <span className="doc-confirm">
                Remove this document from the list?
                <button
                  className="button danger"
                  disabled={remove.isPending}
                  onClick={() => remove.mutate()}
                >
                  Remove
                </button>
                <button
                  className="button secondary"
                  onClick={() => setRemoving(false)}
                >
                  Keep
                </button>
              </span>
            ) : (
              <button
                className="button secondary"
                onClick={() => setRemoving(true)}
              >
                <Trash2 size={14} /> Remove
              </button>
            )}
          </>
        )}
        {document.versions.length > 1 && (
          <label className="doc-version">
            Version
            <select
              value={version.number}
              onChange={(event) => setSelected(Number(event.target.value))}
            >
              {document.versions.map((item) => (
                <option key={item.number} value={item.number}>
                  {item.number} · {new Date(item.created_at).toLocaleString()} ·{" "}
                  {author(item.created_by)}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      <Problem error={addVersion.error || remove.error} />
      <section className="doc-preview" aria-label="Preview">
        {offline ? (
          <Empty
            title="This file can’t be opened right now"
            description="It opens again as soon as the document storage is back."
          />
        ) : ACCEPTED_TEXT.test(version.content_type) ? (
          <Preview document={document} version={version} />
        ) : version.content_type === "application/pdf" ? (
          <Suspense fallback={<Loading label="Starting PDF viewer…" />}>
            <PdfReader
              key={version.number}
              source={fileUrl(id, version)}
              unavailable="This PDF can’t be shown here. Download it to open it."
            />
          </Suspense>
        ) : (
          <Empty
            title="No preview for this file"
            description="Download it to open it."
          />
        )}
      </section>
    </article>
  );
}

function UploadForm({
  projects,
  project,
  offline,
  maxBytes,
  done,
}: {
  projects: { slug: string; name: string }[];
  project: string;
  offline: boolean;
  maxBytes: number;
  done: (id: number) => void;
}) {
  const client = useQueryClient();
  const create = useMutation({
    mutationFn: (fields: Record<string, string | File>) =>
      unwrap(
        api.POST("/api/v1/documents", {
          body: { project: String(fields.project) },
          bodySerializer: multipart(fields),
        }),
      ),
    onSuccess: (document) => {
      void client.invalidateQueries({ queryKey: ["documents"] });
      done(document.id);
    },
  });
  const [tooLarge, setTooLarge] = useState(false);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    create.mutate(
      Object.fromEntries(form.entries()) as Record<string, string | File>,
    );
  }
  return (
    <form className="doc-form doc-panel" onSubmit={submit}>
      <h2>Add a document</h2>
      <label>
        File (up to {Math.floor(maxBytes / (1024 * 1024))} MB)
        <input
          type="file"
          name="file"
          required
          onChange={(event) =>
            setTooLarge((event.target.files?.[0]?.size || 0) > maxBytes)
          }
        />
      </label>
      <label>
        Project
        <select name="project" defaultValue={project} required>
          <option value="">Choose a project</option>
          {projects.map((item) => (
            <option key={item.slug} value={item.slug}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Title
        <input
          name="title"
          maxLength={200}
          placeholder="Uses the file name if empty"
        />
      </label>
      <label>
        Description
        <textarea
          name="description"
          maxLength={1000}
          rows={2}
          placeholder="What it covers, so people and agents can find it"
        />
      </label>
      {tooLarge && (
        <p className="doc-problem" role="alert">
          This file is too large.
        </p>
      )}
      <Problem error={create.error} />
      <div className="doc-actions">
        <button
          className="button"
          disabled={offline || tooLarge || create.isPending}
        >
          <Upload size={14} />
          {create.isPending ? "Uploading…" : "Upload"}
        </button>
      </div>
    </form>
  );
}

export default function Documents({
  projects,
  project,
  document,
  canWrite,
  navigate,
}: {
  projects: { slug: string; name: string }[];
  project: string;
  document: string;
  canWrite: boolean;
  navigate: Navigate;
}) {
  const [draft, setDraft] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [adding, setAdding] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(draft.trim());
      setOffset(0);
    }, 250);
    return () => clearTimeout(timer);
  }, [draft]);
  useEffect(() => setOffset(0), [project]);
  const storage = useStorage();
  // Unknown is not offline: only a definite answer disables the file buttons.
  const offline = storage.data?.available === false;
  const list = useQuery({
    queryKey: ["documents", "list", project, search, offset],
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/documents", {
          params: {
            query: {
              limit: PAGE,
              offset,
              ...(project && { project }),
              ...(search && { q: search }),
            },
          },
        }),
      ),
    placeholderData: (previous) => previous,
  });
  const open = (id: number | null) => navigate({ document: id }, true);
  const count = list.data?.count || 0;
  return (
    <section className="doc-workspace" aria-label="Documents">
      <header className="doc-heading">
        <div>
          <div className="eyebrow">PROJECT DOCUMENTATION</div>
          <h1>Documents</h1>
          <p>Specs, guides and files that people and agents share.</p>
        </div>
        {canWrite && !document && (
          <button className="button" onClick={() => setAdding(!adding)}>
            <Upload size={15} /> {adding ? "Close" : "Add document"}
          </button>
        )}
      </header>
      {offline && (
        <div className="doc-offline" role="status">
          <CloudOff size={18} />
          <div>
            <strong>Document storage is offline</strong>
            <p>
              You can see the list, but files can’t be opened or added until it
              is back. Everything else works normally.
            </p>
          </div>
        </div>
      )}
      {document ? (
        <DocumentPage
          key={document}
          id={Number(document) || 0}
          offline={offline}
          canWrite={canWrite}
          close={() => open(null)}
        />
      ) : (
        <>
          {adding && canWrite && (
            <UploadForm
              key={project}
              projects={projects}
              project={project}
              offline={offline}
              maxBytes={storage.data?.max_bytes || 50 * 1024 * 1024}
              done={(id) => {
                setAdding(false);
                open(id);
              }}
            />
          )}
          <div className="doc-filters">
            <label className="doc-search">
              <Search size={15} />
              <input
                aria-label="Search documents"
                placeholder="Search documents…"
                value={draft}
                maxLength={300}
                onChange={(event) => setDraft(event.target.value)}
              />
            </label>
            <select
              aria-label="Project"
              value={project}
              onChange={(event) =>
                navigate({ project: event.target.value || null })
              }
            >
              <option value="">All projects</option>
              {projects.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
          {list.isLoading ? (
            <Loading label="Loading documents…" />
          ) : list.error ? (
            <ErrorState error={list.error} retry={() => void list.refetch()} />
          ) : !count ? (
            <Empty
              title={
                search || project ? "No documents match" : "No documents yet"
              }
              description={
                search || project
                  ? "Try another search or project."
                  : "Add the first one, or let an agent save it for you."
              }
            />
          ) : (
            <ul className="doc-list">
              {list.data?.items.map((item) => (
                <li key={item.id}>
                  <button onClick={() => open(item.id)}>
                    <FileText size={18} />
                    <span className="doc-name">
                      <strong>{item.title}</strong>
                      <small>{item.description || item.filename}</small>
                    </span>
                    <span className="doc-project">{item.project_name}</span>
                    <span className="doc-meta">
                      {fileSize(item.current.size)} · v{item.current.number}
                    </span>
                    <span className="doc-meta">
                      <Age value={item.updated_at} />
                      <small>{author(item.updated_by)}</small>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {count > PAGE && (
            <div className="doc-actions doc-pager">
              <button
                className="button secondary"
                disabled={!offset}
                onClick={() => setOffset(Math.max(0, offset - PAGE))}
              >
                Previous
              </button>
              <span className="doc-hint">
                {offset + 1}–{Math.min(offset + PAGE, count)} of {count}
              </span>
              <button
                className="button secondary"
                disabled={offset + PAGE >= count}
                onClick={() => setOffset(offset + PAGE)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
