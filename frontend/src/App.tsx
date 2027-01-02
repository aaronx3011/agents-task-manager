import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  keepPreviousData,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  Activity,
  ArrowDownWideNarrow,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  FileText,
  Command,
  Layers3,
  LayoutGrid,
  LogOut,
  UserCog,
  List,
  Moon,
  PanelRightClose,
  PanelRightOpen,
  Plus,
  Radio,
  Search,
  Settings,
  Monitor,
  MessageSquare,
  MessagesSquare,
  Mic,
  SlidersHorizontal,
  Sun,
  Users,
  X,
} from "lucide-react";
import { ApiError } from "./api";
import { ApprovalNotifications } from "./ApprovalNotifications";
import { ReportTask } from "./ReportTask";
import { api, unwrap } from "./api-client";
import { workspaceQuery } from "./workspace-query";
import { ROLE_LABELS, useAccess, useSignOut } from "./auth";
import { Board } from "./Board";
import { useLiveUpdates } from "./live";
import { useLocationState } from "./location";
import { useSessionLibrary } from "./session-library";
import { TaskList } from "./TaskList";
import { ModalBoundary } from "./ModalBoundary";
import { AGENT_AWAY_MS, isListOnly, LABELS, STATUSES } from "./types";
import type { Agent } from "./types";
import {
  Age,
  Avatar,
  ClockProvider,
  Empty,
  ErrorState,
  Loading,
  tone,
  useNow,
} from "./ui";

const TaskModal = lazy(() =>
  import("./TaskModal").then((module) => ({ default: module.TaskModal })),
);
const OpenCodes = lazy(() => import("./OpenCodes"));
const VoiceAgent = lazy(() => import("./VoiceAgent"));
const Documentation = lazy(() => import("./Documentation"));
const Configuration = lazy(() => import("./Configuration"));
const ActivityPage = lazy(() => import("./ActivityPage"));
const Planning = lazy(() => import("./Planning"));
const ChatRooms = lazy(() => import("./ChatRooms"));
const Documents = lazy(() => import("./Documents"));
const UsersPage = lazy(() =>
  import("./Users").then((module) => ({ default: module.UsersPage })),
);
const AccountPage = lazy(() =>
  import("./Users").then((module) => ({ default: module.AccountPage })),
);

function preference(key: string, fallback: string) {
  try {
    return localStorage.getItem(key) || fallback;
  } catch {
    return fallback;
  }
}
function savePreference(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* A private browser may disable storage. */
  }
}
function SearchBox({
  value,
  change,
}: {
  value: string;
  change: (q: string) => void;
}) {
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);
  useEffect(() => {
    if (draft === value) return;
    const timer = setTimeout(() => change(draft), 300);
    return () => clearTimeout(timer);
  }, [draft, value, change]);
  return (
    <label className="search-box">
      <Search size={16} />
      <input
        id="task-search"
        aria-label="Search tasks"
        placeholder="Title, description or #ID"
        value={draft}
        maxLength={300}
        onChange={(event) => setDraft(event.target.value)}
      />
      {draft ? (
        <button
          className="icon-button"
          aria-label="Clear search"
          onClick={() => {
            setDraft("");
            change("");
          }}
        >
          <X size={13} />
        </button>
      ) : (
        <kbd>/</kbd>
      )}
    </label>
  );
}
function AgentChip({
  agent,
  filter,
  open,
}: {
  agent: Agent;
  filter: () => void;
  open: (id: number) => void;
}) {
  const first = agent.assignments[0];
  const now = useNow();
  const unseen = agent.last_seen ? now - Date.parse(agent.last_seen) : Infinity;
  const overdue =
    first?.status === "in_progress" &&
    (unseen > 900000 ||
      (first.heartbeat_at && now - Date.parse(first.heartbeat_at) > 900000));
  let label = unseen > AGENT_AWAY_MS ? "Away" : "Idle";
  if (first)
    label =
      first.status === "blocked"
        ? "Blocked"
        : first.status === "review"
          ? "In review"
          : overdue
            ? "Overdue"
            : unseen > AGENT_AWAY_MS
              ? "Quiet"
              : "Working";
  if (!agent.last_seen) label = first ? "Awaiting agent" : "Not seen";
  if (!agent.is_active) label = "Inactive";
  const attention = ["Blocked", "Overdue", "Quiet", "Awaiting agent"].includes(
    label,
  );
  return (
    <div
      className={`agent-chip ${attention ? "attention" : first ? "working" : ""}`}
    >
      <button
        className="agent-filter"
        onClick={filter}
        aria-label={`Filter by ${agent.name}`}
      >
        <Avatar name={agent.name} small />
        <strong>{agent.name}</strong>
        <span
          className={`presence-dot ${!agent.is_active ? "inactive" : attention ? "blocked" : first ? "working" : "idle"}`}
        />
      </button>
      {first ? (
        <button
          className="agent-assignment"
          title={first.title}
          onClick={() => open(first.id)}
        >
          {label}
          <span>#{first.id}</span>
          <span className="agent-seen">
            · <Age value={agent.last_seen} />
          </span>
        </button>
      ) : (
        <span className="agent-assignment">
          {label} · <Age value={agent.last_seen} />
        </span>
      )}
    </div>
  );
}
export default function App() {
  const { me, canWrite, canManage } = useAccess();
  const sessionLibrary = useSessionLibrary(me.username);
  const { location, navigate } = useLocationState();
  const { connection, highlighted } = useLiveUpdates();
  const [theme, setTheme] = useState(() =>
    preference("agent-ops-theme", "dark") === "light" ? "light" : "dark",
  );
  const [density, setDensity] = useState(() =>
    preference("agent-ops-density", "comfortable") === "compact"
      ? "compact"
      : "comfortable",
  );
  const [activityOpen, setActivityOpen] = useState(false);
  const [agentsOpen, setAgentsOpen] = useState(true);
  const [trail, setTrail] = useState<string[]>([]);
  const trigger = useRef<HTMLElement | null>(null);
  const meta = useQuery({
    queryKey: ["meta"],
    queryFn: () => unwrap(api.GET("/api/v1/meta")),
    staleTime: Infinity,
  });
  const signOut = useSignOut();
  const queryClient = useQueryClient();
  const { filters } = location;
  const workspace = useQuery({
    queryKey: ["workspace", filters],
    placeholderData: keepPreviousData,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/dashboard/workspace", {
          params: { query: workspaceQuery(filters) },
        }),
      ),
  });
  // Keep the directory available while fetching, but never show stale task matches.
  const directory = workspace.data;
  const data = workspace.isPlaceholderData ? undefined : workspace.data;
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    savePreference("agent-ops-theme", theme);
  }, [theme]);
  useEffect(() => {
    savePreference("agent-ops-density", density);
  }, [density]);
  useEffect(() => {
    const shortcut = (event: KeyboardEvent) => {
      if (
        event.key === "/" &&
        !location.task &&
        !(
          event.target instanceof HTMLElement &&
          event.target.closest("input, textarea, select, [contenteditable]")
        )
      ) {
        event.preventDefault();
        document.getElementById("task-search")?.focus();
      }
    };
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, [location.task]);
  const change = useCallback(
    (changes: Record<string, string | number | null>) => navigate(changes),
    [navigate],
  );
  const filter = useCallback(
    (changes: Record<string, string | number | null>) =>
      navigate({ section: null, ...changes, page: null }),
    [navigate],
  );
  const search = useCallback((q: string) => filter({ q }), [filter]);
  function openTask(id: number, element?: HTMLElement) {
    if (location.task) {
      setTrail((previous) => [...previous, location.task]);
      navigate({ task: id });
    } else {
      trigger.current = element || (document.activeElement as HTMLElement);
      setTrail([]);
      navigate({ task: id }, true, true);
    }
  }
  // Focus restoration lives in the modal's own close callback; this only clears
  // navigation state once the dialog has finished closing.
  function closeTask() {
    setTrail([]);
    if (window.history.state?.taskModalEntry) window.history.back();
    else navigate({ task: null });
  }
  function previousTask() {
    const previous = trail.at(-1);
    if (previous) {
      navigate({ task: previous });
      setTrail((value) => value.slice(0, -1));
    }
  }
  const project = directory?.projects.find(
    (item) => item.slug === filters.project,
  );
  const status = STATUSES.find((value) => value === filters.status);
  const filterLabels = {
    project: project?.name || filters.project,
    claimed_by:
      filters.claimed_by === "__unclaimed__"
        ? "Unassigned"
        : filters.claimed_by,
    status: status ? LABELS[status] : filters.status,
    ready:
      filters.ready === "false"
        ? "Not ready"
        : filters.ready === "true"
          ? "Ready only"
          : filters.ready,
    q: filters.q && `“${filters.q}”`,
  };
  const applied = Object.entries(filterLabels).filter(([, label]) => label);
  const activeFilters = applied.length;
  const reset = () =>
    filter({
      project: null,
      q: null,
      claimed_by: null,
      status: null,
      ready: null,
      ordering: "priority",
    });
  const expired =
    connection === "expired" ||
    (workspace.error instanceof ApiError && workspace.error.status === 401);
  useEffect(() => {
    // A 401 means the session ended: re-check it so the gate shows sign-in.
    if (expired) void queryClient.invalidateQueries({ queryKey: ["me"] });
  }, [expired, queryClient]);
  const connectionLabel = expired
    ? "Session expired"
    : workspace.isError
      ? "Sync interrupted"
      : connection === "live"
        ? "Live · WebSocket"
        : connection === "connecting"
          ? "Connecting"
          : "Reconnecting";
  return (
    <ClockProvider serverTime={data?.server_time}>
      <div className={`app-shell density-${density}`}>
        <aside className="sidebar">
          <a className="brand" href="/" aria-label="Agent Ops workspace">
            <span className="brand-mark">
              <Command size={20} />
            </span>
            <span>
              agent<span className="brand-light">ops</span>
              <span className="brand-period">.</span>
            </span>
          </a>
          <div className="workspace-label">
            <span className="workspace-emblem">A</span>
            <div>
              <strong>Your workspace</strong>
              <span>Agent Task Coordinator</span>
            </div>
            <ChevronDown size={13} />
          </div>
          <div className="nav-caption">WORKSPACE</div>
          <button
            className={`nav-link ${location.section === "tasks" ? "active" : ""}`}
            onClick={reset}
          >
            <LayoutGrid size={17} />
            All tasks
            {!activeFilters && (
              <span className="nav-count">{data?.total ?? "—"}</span>
            )}
          </button>
          <button
            className={`nav-link ${location.section === "planning" ? "active" : ""}`}
            onClick={() => navigate({ section: "planning", task: null }, true)}
          >
            <LayoutGrid size={17} /> Planning
          </button>
          <button
            className={`nav-link ${location.section === "opencodes" ? "active" : ""}`}
            onClick={() => navigate({ section: "opencodes", task: null }, true)}
          >
            <Monitor size={17} />
            OpenCodes
          </button>
          <button
            className={`nav-link ${location.section === "sessions" ? "active" : ""}`}
            onClick={() => navigate({ section: "sessions", task: null }, true)}
          >
            <MessageSquare size={17} /> Sessions
          </button>
          {canManage && (
            <button
              className={`nav-link ${location.section === "voice" ? "active" : ""}`}
              onClick={() => navigate({ section: "voice", task: null }, true)}
            >
              <Mic size={17} /> Voice agent
            </button>
          )}
          <button
            className={`nav-link ${location.section === "chatrooms" ? "active" : ""}`}
            onClick={() => navigate({ section: "chatrooms", task: null }, true)}
          >
            <MessagesSquare size={17} /> Chat rooms
          </button>
          <button
            className={`nav-link ${location.section === "documents" ? "active" : ""}`}
            onClick={() =>
              navigate(
                { section: "documents", document: null, task: null },
                true,
              )
            }
          >
            <FileText size={17} /> Documents
          </button>
          <button
            className={`nav-link ${agentsOpen ? "subtle-active" : ""}`}
            onClick={() => {
              if (location.section !== "tasks") {
                navigate({ section: null });
                setAgentsOpen(true);
              } else setAgentsOpen(!agentsOpen);
            }}
          >
            <Users size={17} />
            Agents
            <span className="nav-count">{directory?.agents.length ?? "—"}</span>
          </button>
          <button
            className={`nav-link ${location.section === "activity" ? "active" : ""}`}
            onClick={() => navigate({ section: "activity", task: null }, true)}
          >
            <Activity size={17} />
            Activity{connection === "live" && <span className="tiny-dot" />}
          </button>
          <div className="nav-caption project-caption">
            PROJECTS<span>{directory?.projects.length || 0}</span>
            {canWrite && (
              <button
                className="icon-button"
                aria-label="Create project"
                onClick={() =>
                  navigate(
                    { section: "planning", new_project: "true", task: null },
                    true,
                  )
                }
              >
                <Plus size={14} />
              </button>
            )}
          </div>
          <div className="project-navigation">
            {directory?.projects.map((item) => (
              <button
                key={item.slug}
                className={`project-nav ${location.section === "planning" && filters.project === item.slug ? "selected" : ""}`}
                onClick={() =>
                  navigate(
                    {
                      section: "planning",
                      project: item.slug,
                      planning_tab: null,
                      new_project: null,
                      task: null,
                      q: null,
                      claimed_by: null,
                      status: null,
                      ready: null,
                      page: null,
                    },
                    true,
                  )
                }
              >
                <span className={`project-square ${tone(item.slug)}`} />
                {item.name}
                <span>{item.active_count}</span>
              </button>
            ))}
          </div>
          <div className="sidebar-bottom">
            {canManage && (
              <>
                <button
                  className={`nav-link ${location.section === "users" ? "active" : ""}`}
                  onClick={() =>
                    navigate({ section: "users", task: null }, true)
                  }
                >
                  <UserCog size={16} />
                  Users &amp; invites
                </button>
                <button
                  className={`nav-link ${location.section === "configuration" ? "active" : ""}`}
                  onClick={() =>
                    navigate({ section: "configuration", task: null }, true)
                  }
                >
                  <Settings size={16} />
                  Configuration
                </button>
              </>
            )}
            <button
              className={`nav-link ${location.section === "documentation" ? "active" : ""}`}
              onClick={() =>
                navigate({ section: "documentation", task: null }, true)
              }
            >
              <BookOpen size={16} /> Documentation
            </button>
            <div className="user-bar">
              <button
                className="user-bar-identity"
                aria-label="Account settings"
                onClick={() =>
                  navigate({ section: "account", task: null }, true)
                }
              >
                <Avatar name={me.username} />
                <div>
                  <strong>{me.username}</strong>
                  <span>{ROLE_LABELS[me.role]}</span>
                </div>
              </button>
              <div className="user-menu-actions">
                {me.is_superuser && meta.data?.admin_url && (
                  <a
                    className="icon-button"
                    href={meta.data.admin_url}
                    aria-label="Open Django admin"
                  >
                    <ArrowUpRight size={15} />
                  </a>
                )}
                <button
                  className="icon-button"
                  aria-label="Sign out"
                  onClick={() => void signOut()}
                >
                  <LogOut size={15} />
                </button>
              </div>
            </div>
          </div>
        </aside>
        <main className="main-workspace">
          <header className="topbar">
            <div className="breadcrumbs">
              <Layers3 size={15} />
              <span>Workspace</span>
              <ChevronRight size={13} />
              <strong>
                {location.section === "documentation"
                  ? "Documentation"
                  : location.section === "voice"
                    ? "Voice agent"
                    : location.section === "chatrooms"
                      ? "Chat rooms"
                      : location.section === "documents"
                        ? "Documents"
                        : location.section === "planning"
                          ? project?.name || "Project planning"
                          : location.section === "opencodes"
                            ? "Connected OpenCodes"
                            : location.section === "sessions"
                              ? "Sessions"
                              : location.section === "activity"
                                ? "Activity"
                                : location.section === "configuration"
                                  ? "Configuration"
                                  : location.section === "users"
                                    ? "Users & invites"
                                    : location.section === "account"
                                      ? "Account"
                                      : project?.name || "All projects"}
              </strong>
            </div>
            <div className="topbar-actions">
              <span
                className={`connection-badge ${connection === "live" && !workspace.isError ? "connected" : ""}`}
                role="status"
              >
                <span className="live-dot" />
                {connectionLabel}
              </span>
              <ApprovalNotifications navigate={navigate} />
              <button
                className="icon-button theme-toggle"
                onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
                aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              >
                {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
              </button>
            </div>
          </header>
          <div
            className="mobile-workspace-nav view-tabs"
            role="group"
            aria-label="Workspace section"
          >
            <button
              aria-label="All tasks"
              aria-pressed={location.section === "tasks"}
              onClick={reset}
            >
              Tasks
            </button>
            <button
              aria-pressed={location.section === "planning"}
              onClick={() =>
                navigate({ section: "planning", task: null }, true)
              }
            >
              Planning
            </button>
            <button
              aria-pressed={location.section === "opencodes"}
              onClick={() =>
                navigate({ section: "opencodes", task: null }, true)
              }
            >
              OpenCodes
            </button>
            <button
              aria-pressed={location.section === "sessions"}
              onClick={() =>
                navigate({ section: "sessions", task: null }, true)
              }
            >
              Sessions
            </button>
            <button
              aria-pressed={location.section === "chatrooms"}
              onClick={() =>
                navigate({ section: "chatrooms", task: null }, true)
              }
            >
              Chat rooms
            </button>
            <button
              aria-pressed={location.section === "documents"}
              onClick={() =>
                navigate(
                  { section: "documents", document: null, task: null },
                  true,
                )
              }
            >
              Documents
            </button>
            <button
              aria-pressed={location.section === "activity"}
              onClick={() =>
                navigate({ section: "activity", task: null }, true)
              }
            >
              Activity
            </button>
            {canManage && (
              <>
                <button
                  aria-pressed={location.section === "voice"}
                  onClick={() =>
                    navigate({ section: "voice", task: null }, true)
                  }
                >
                  Voice agent
                </button>
                <button
                  aria-pressed={location.section === "users"}
                  onClick={() =>
                    navigate({ section: "users", task: null }, true)
                  }
                >
                  Users
                </button>
                <button
                  aria-pressed={location.section === "configuration"}
                  onClick={() =>
                    navigate({ section: "configuration", task: null }, true)
                  }
                >
                  Configuration
                </button>
              </>
            )}
            <button
              aria-pressed={location.section === "documentation"}
              onClick={() =>
                navigate({ section: "documentation", task: null }, true)
              }
            >
              Documentation
            </button>
            <button
              aria-pressed={location.section === "account"}
              onClick={() => navigate({ section: "account", task: null }, true)}
            >
              Account
            </button>
          </div>
          {location.section === "voice" ? (
            canManage ? (
              <Suspense
                key="voice"
                fallback={<Loading label="Opening voice agent…" />}
              >
                <VoiceAgent />
              </Suspense>
            ) : (
              <Empty
                title="Owner access required"
                description="The PM agent can create and update tasks with owner authority."
              />
            )
          ) : location.section === "chatrooms" ? (
            <Suspense
              key="chatrooms"
              fallback={<Loading label="Opening chat rooms…" />}
            >
              <ChatRooms
                project={filters.project}
                projects={directory?.projects || []}
                canManage={canManage}
                navigate={navigate}
              />
            </Suspense>
          ) : location.section === "documentation" ? (
            <Suspense
              key="documentation"
              fallback={<Loading label="Opening documentation…" />}
            >
              <Documentation
                projects={directory?.projects || []}
                current={filters.project}
              />
            </Suspense>
          ) : location.section === "documents" ? (
            <Suspense
              key="documents"
              fallback={<Loading label="Opening documents…" />}
            >
              <Documents
                projects={directory?.projects || []}
                project={filters.project}
                document={location.document}
                canWrite={canWrite}
                navigate={navigate}
              />
            </Suspense>
          ) : location.section === "planning" ? (
            <Suspense
              key="planning"
              fallback={<Loading label="Opening planning…" />}
            >
              <Planning
                projects={directory?.projects || []}
                project={filters.project}
                navigate={navigate}
                openTask={openTask}
                newProject={location.newProject}
                tab={location.planningTab}
              />
            </Suspense>
          ) : location.section === "opencodes" ||
            location.section === "sessions" ? (
            <Suspense
              key={location.section}
              fallback={<Loading label="Opening OpenCodes…" />}
            >
              <OpenCodes
                worker={location.worker}
                session={location.session}
                navigate={navigate}
                openTask={openTask}
                mode={location.section === "sessions" ? "sessions" : "workers"}
                library={sessionLibrary}
              />
            </Suspense>
          ) : location.section === "activity" ? (
            <Suspense
              key="activity"
              fallback={<Loading label="Opening activity…" />}
            >
              <ActivityPage
                events={data?.events || []}
                openTask={openTask}
                openSession={(worker, session) =>
                  navigate(
                    { section: "sessions", worker, session, task: null },
                    true,
                  )
                }
              />
            </Suspense>
          ) : location.section === "configuration" && canManage ? (
            <Suspense
              key="configuration"
              fallback={<Loading label="Opening configuration…" />}
            >
              <Configuration />
            </Suspense>
          ) : location.section === "users" && canManage ? (
            <Suspense key="users" fallback={<Loading label="Opening users…" />}>
              <UsersPage />
            </Suspense>
          ) : location.section === "account" ? (
            <Suspense
              key="account"
              fallback={<Loading label="Opening account…" />}
            >
              <AccountPage />
            </Suspense>
          ) : (
            <>
              <section className="workspace-heading">
                <div>
                  <div className="eyebrow">YOUR AGENTS, IN SYNC</div>
                  <h1 id="workspace-title" tabIndex={-1}>
                    {project?.name || "Workspace overview"}
                    <span className="heading-dot">.</span>
                  </h1>
                  <p>A clear picture of the work. As it happens.</p>
                </div>
                <div className="heading-right">
                  {meta.data?.demo && (
                    <span className="demo-label">
                      <Radio size={13} />
                      LIVE MCP DEMO
                    </span>
                  )}
                  <span className="read-only">
                    <LockIcon />
                    Observation mode
                  </span>
                </div>
              </section>
              <div className="workspace-toolbar">
                <div className="view-tabs" role="group" aria-label="Task view">
                  <button
                    aria-pressed={location.view === "kanban"}
                    disabled={isListOnly(filters.status)}
                    onClick={() => change({ view: "kanban" })}
                  >
                    <LayoutGrid size={15} />
                    Kanban
                  </button>
                  <button
                    aria-pressed={location.view === "list"}
                    onClick={() => change({ view: "list" })}
                  >
                    <List size={16} />
                    List
                  </button>
                </div>
                <div className="toolbar-spacer" />
                <SearchBox value={filters.q} change={search} />
                <button
                  className={`icon-button density-button ${density === "compact" ? "selected" : ""}`}
                  aria-label={`Use ${density === "compact" ? "comfortable" : "compact"} density`}
                  onClick={() =>
                    setDensity(
                      density === "compact" ? "comfortable" : "compact",
                    )
                  }
                >
                  <ArrowDownWideNarrow size={17} />
                </button>
                <button
                  className={`icon-button activity-toggle ${activityOpen ? "selected" : ""}`}
                  aria-label={
                    activityOpen ? "Hide activity panel" : "Show activity panel"
                  }
                  onClick={() => setActivityOpen(!activityOpen)}
                >
                  {activityOpen ? (
                    <PanelRightClose size={17} />
                  ) : (
                    <PanelRightOpen size={17} />
                  )}
                </button>
              </div>
              <div className="filters-bar">
                <span className="filter-label">
                  <SlidersHorizontal size={13} />
                  Filters
                </span>
                <select
                  aria-label="Project filter"
                  value={filters.project}
                  onChange={(event) => filter({ project: event.target.value })}
                >
                  <option value="">All projects</option>
                  {directory?.projects.map((item) => (
                    <option key={item.slug} value={item.slug}>
                      {item.name}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Agent filter"
                  value={filters.claimed_by}
                  onChange={(event) =>
                    filter({ claimed_by: event.target.value })
                  }
                >
                  <option value="">All agents</option>
                  <option value="__unclaimed__">Unassigned</option>
                  {directory?.agents.map((agent) => (
                    <option key={agent.name} value={agent.name}>
                      {agent.name}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Status filter"
                  value={filters.status}
                  onChange={(event) =>
                    filter({
                      status: event.target.value,
                      ...(isListOnly(event.target.value)
                        ? { view: "list" }
                        : {}),
                    })
                  }
                >
                  <option value="">All statuses</option>
                  {STATUSES.map((status) => (
                    <option key={status} value={status}>
                      {LABELS[status]}
                    </option>
                  ))}
                </select>
                <button
                  className={`filter-chip ${filters.ready === "true" ? "enabled" : ""}`}
                  aria-pressed={filters.ready === "true"}
                  onClick={() =>
                    filter({ ready: filters.ready === "true" ? null : "true" })
                  }
                >
                  <Check size={12} />
                  Ready only
                </button>
                <span className="result-count" role="status">
                  {workspace.isPlaceholderData
                    ? "Updating…"
                    : `${data?.total ?? "—"} matching ${data?.total === 1 ? "task" : "tasks"}`}
                </span>
              </div>
              {activeFilters > 0 && (
                <div
                  className="applied-filters"
                  role="group"
                  aria-label="Active filters"
                >
                  {applied.map(([key, label]) => (
                    <button
                      key={key}
                      className="filter-chip enabled"
                      title={label}
                      aria-label={`Remove ${label}`}
                      onClick={() => filter({ [key]: null })}
                    >
                      <span>{label}</span>
                      <X size={13} />
                    </button>
                  ))}
                  <button className="clear-filters" onClick={reset}>
                    Clear all
                  </button>
                </div>
              )}
              {agentsOpen && (
                <div className="team-strip">
                  <span className="team-label">
                    <Users size={13} />
                    The team
                  </span>
                  <div className="team-agents">
                    {directory?.agents.map((agent) => (
                      <AgentChip
                        key={agent.name}
                        agent={agent}
                        filter={() =>
                          filter({
                            claimed_by:
                              filters.claimed_by === agent.name
                                ? null
                                : agent.name,
                          })
                        }
                        open={openTask}
                      />
                    ))}
                  </div>
                  <button
                    className="icon-button"
                    aria-label="Hide agent strip"
                    onClick={() => setAgentsOpen(false)}
                  >
                    <X size={14} />
                  </button>
                </div>
              )}
              <div className="content-summary">
                <span>
                  {activeFilters
                    ? "Matching tasks"
                    : location.view === "kanban"
                      ? "Task board"
                      : "All tasks"}
                  <span className="count-bubble">{data?.total ?? "—"}</span>
                </span>
                <div>
                  <span className="summary-ready">
                    <span className="tiny-dot" />
                    {data?.ready_count ?? "—"} ready
                  </span>
                  <span className="summary-note">
                    {location.view === "kanban"
                      ? "Sorted by priority"
                      : "Live task list"}
                  </span>
                  {location.view === "kanban" &&
                    Boolean(data?.counts.cancelled) && (
                      <button
                        className="summary-note"
                        onClick={() =>
                          filter({ view: "list", status: "cancelled" })
                        }
                      >
                        {data?.counts.cancelled} cancelled · view list
                      </button>
                    )}
                  {location.view === "kanban" &&
                    Boolean(data?.counts.removed) && (
                      <button
                        className="summary-note"
                        onClick={() =>
                          filter({ view: "list", status: "removed" })
                        }
                      >
                        {data?.counts.removed} removed · view list
                      </button>
                    )}
                </div>
              </div>
              {expired && (
                <div className="session-notice">
                  Your session has ended.{" "}
                  <button
                    className="link-button"
                    onClick={() => window.location.reload()}
                  >
                    Sign in again
                  </button>
                </div>
              )}
              <div className="workspace-content">
                <div className="primary-content">
                  {workspace.isLoading || workspace.isPlaceholderData ? (
                    <Loading />
                  ) : workspace.error ? (
                    <ErrorState
                      error={workspace.error}
                      retry={() => void workspace.refetch()}
                    />
                  ) : data?.total === 0 ? (
                    <Empty
                      title={
                        activeFilters
                          ? "No tasks match your filters"
                          : "Your workspace is ready"
                      }
                      description={
                        activeFilters
                          ? "Try a different search or clear your filters."
                          : "Tasks will appear here when your agents create work."
                      }
                    >
                      {activeFilters > 0 && (
                        <button className="button secondary" onClick={reset}>
                          Clear filters
                        </button>
                      )}
                    </Empty>
                  ) : location.view === "kanban" ? (
                    <Board
                      filters={filters}
                      open={openTask}
                      highlighted={highlighted}
                    />
                  ) : (
                    <TaskList
                      filters={filters}
                      ordering={location.ordering}
                      page={location.page}
                      change={change}
                      open={openTask}
                    />
                  )}
                </div>
                {activityOpen && (
                  <aside className="activity-panel" aria-label="Live activity">
                    <header>
                      <Activity size={15} />
                      <h2>Activity</h2>
                      <span className="live-dot" />
                    </header>
                    <p className="panel-description">
                      The latest updates from your agents.
                    </p>
                    <div className="activity-events">
                      {data?.events.map((event) => (
                        <button
                          className="activity-item"
                          key={event.id}
                          onClick={() => openTask(event.task_id)}
                        >
                          <span
                            className={`activity-symbol event-${event.event_type}`}
                          >
                            <Activity size={13} />
                          </span>
                          <div>
                            <strong>
                              {event.agent || "System / human"}
                              <span>
                                {event.event_type.replaceAll("_", " ")}
                              </span>
                            </strong>
                            <p>{event.title}</p>
                            {event.message && <small>{event.message}</small>}
                            <Age value={event.created_at} />
                          </div>
                        </button>
                      ))}
                      {data && !data.events.length && (
                        <Empty title="No activity in this view" />
                      )}
                    </div>
                  </aside>
                )}
              </div>
              <footer className="workspace-footer">
                <span>
                  <span className="tiny-dot" />
                  {workspace.isFetching
                    ? "Syncing committed state…"
                    : "All changes synced"}
                </span>
                <span>
                  <CircleHelp size={12} />
                  Click a task to explore its details
                </span>
              </footer>
            </>
          )}
        </main>
        {canWrite && (
          <ReportTask
            projects={directory?.projects || []}
            project={filters.project}
            pmAvailable={canManage}
          />
        )}
        {location.task && (
          <ModalBoundary close={closeTask}>
            <Suspense
              fallback={
                <div className="modal-overlay">
                  <Loading label="Opening task…" />
                </div>
              }
            >
              <TaskModal
                rawId={location.task}
                close={closeTask}
                open={openTask}
                back={previousTask}
                hasBack={trail.length > 0}
                trigger={trigger}
              />
            </Suspense>
          </ModalBoundary>
        )}
      </div>
    </ClockProvider>
  );
}
function LockIcon() {
  return (
    <span className="observation-icon" aria-hidden="true">
      ◉
    </span>
  );
}
