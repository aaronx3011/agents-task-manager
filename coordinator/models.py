import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone


class Project(models.Model):
    class Kind(models.TextChoices):
        CODE = "code", "Code"
        DESIGN = "design", "Design"
        CONTENT = "content", "Content"
        OTHER = "other", "Other"

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.CODE)
    repo_url = models.URLField(blank=True)
    docs_path = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class VoiceConversation(models.Model):
    """Short-lived backend PM conversation; no provider key or audio is stored."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # The credential that issued the conversation: a browser session or a
    # mobile device token. Ending either one ends the conversation.
    auth_session = models.ForeignKey(
        "sessions.Session", on_delete=models.CASCADE, null=True, blank=True
    )
    auth_token = models.ForeignKey(
        "accounts.UserToken", on_delete=models.CASCADE, null=True, blank=True
    )
    auth_hash = models.CharField(max_length=128, editable=False)
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    provider_conversation = models.CharField(max_length=128, blank=True)
    messages = models.JSONField(default=list)
    busy_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(auth_session__isnull=False, auth_token__isnull=True)
                | models.Q(auth_session__isnull=True, auth_token__isnull=False),
                name="voice_conversation_one_credential",
            )
        ]


class VoiceToolResult(models.Model):
    conversation = models.ForeignKey(
        VoiceConversation, on_delete=models.CASCADE, related_name="tool_results"
    )
    fingerprint = models.CharField(max_length=64)
    tool = models.CharField(max_length=40)
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "fingerprint"], name="voice_tool_result_once"
            )
        ]


class Agent(models.Model):
    name = models.CharField(max_length=100, unique=True)
    api_key_hash = models.CharField(max_length=256, editable=False)
    key_prefix = models.CharField(max_length=8, db_index=True, editable=False)
    is_active = models.BooleanField(default=True)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def set_new_api_key(self):
        raw = secrets.token_urlsafe(32)
        self.key_prefix = raw[:8]
        self.api_key_hash = make_password(raw)
        return raw

    @classmethod
    def authenticate(cls, raw_key):
        if not 32 <= len(raw_key) <= 128:
            return None
        for agent in cls.objects.filter(key_prefix=raw_key[:8], is_active=True):
            if check_password(raw_key, agent.api_key_hash):
                agent.last_seen = timezone.now()
                cls.objects.filter(pk=agent.pk).update(last_seen=agent.last_seen)
                return agent
        return None


class TaskQuerySet(models.QuerySet):
    def ready(self):
        unfinished = Task.objects.filter(dependents__pk=OuterRef("pk")).exclude(
            status=Task.Status.DONE
        )
        # Automatic claiming only picks pending work. A removed task is claimable
        # explicitly (claim_task, a re-queued card) but never auto-picked (#queue-control).
        return self.filter(~Exists(unfinished), status=Task.Status.PENDING, claimed_by__isnull=True)

    def stale(self, minutes=15):
        return self.filter(
            status=Task.Status.IN_PROGRESS,
            heartbeat_at__lt=timezone.now() - timedelta(minutes=minutes),
        )


class Task(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        BLOCKED = "blocked", "Blocked"
        REVIEW = "review", "Review"
        DONE = "done", "Done"
        CANCELLED = "cancelled", "Cancelled"
        # Taken out of the queue by an operator. Behaves like pending (unclaimed,
        # not finished, claimable explicitly, re-queueable) but is kept separate so
        # it can be filtered and is never picked by claim_next_task.
        REMOVED = "removed", "Removed"

    class HandoffMode(models.TextChoices):
        OFF = "off", "Off"
        SEMI_AUTO = "semi_auto", "Semi-automatic"

    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="tasks")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    priority = models.IntegerField(default=100)
    claimed_by = models.ForeignKey(
        Agent, null=True, blank=True, on_delete=models.PROTECT, related_name="tasks"
    )
    # Only an automatic timeout grants the running job a chance to recover.
    expired_job = models.ForeignKey(
        "PlanningJob",
        null=True,
        blank=True,
        editable=False,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    claimed_at = models.DateTimeField(null=True, blank=True)
    heartbeat_at = models.DateTimeField(null=True, blank=True)
    depends_on = models.ManyToManyField(
        "self", symmetrical=False, blank=True, related_name="dependents"
    )
    blocked_reason = models.TextField(blank=True)
    result_summary = models.TextField(blank=True)
    # Hand-off (#431): semi_auto auto-approves binary permission prompts for this
    # task's sessions unless a deny rule matches; everything else waits for a human.
    handoff_mode = models.CharField(
        max_length=16, choices=HandoffMode.choices, default=HandoffMode.OFF
    )
    created_by = models.ForeignKey(
        Agent, null=True, blank=True, on_delete=models.PROTECT, related_name="created_tasks"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    objects = TaskQuerySet.as_manager()

    class Meta:
        ordering = ["priority", "created_at", "pk"]
        indexes = [
            models.Index(fields=["project", "status"]),
            models.Index(fields=["status", "heartbeat_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(status="pending") | Q(claimed_by__isnull=True),
                name="pending_tasks_unclaimed",
            ),
            models.CheckConstraint(
                condition=~Q(status="removed") | Q(claimed_by__isnull=True),
                name="removed_tasks_unclaimed",
            ),
            models.CheckConstraint(
                condition=~Q(status="in_progress") | Q(claimed_by__isnull=False),
                name="in_progress_tasks_claimed",
            ),
            models.CheckConstraint(
                condition=(
                    Q(claimed_by__isnull=True, claimed_at__isnull=True, heartbeat_at__isnull=True)
                    | Q(
                        claimed_by__isnull=False,
                        claimed_at__isnull=False,
                        heartbeat_at__isnull=False,
                    )
                ),
                name="claim_metadata_consistent",
            ),
        ]

    def __str__(self):
        return f"[{self.project.slug}] {self.title}"

    @property
    def is_ready(self):
        return (
            self.status in CLAIMABLE_STATUSES
            and self.claimed_by_id is None
            and not self.depends_on.exclude(status=self.Status.DONE).exists()
        )

    def log(self, event_type, agent=None, message="", actor_user=None):
        return TaskEvent.objects.create(
            task=self, agent=agent, event_type=event_type, message=message, actor_user=actor_user
        )


CLAIMABLE_STATUSES = frozenset({Task.Status.PENDING, Task.Status.REMOVED})


class TaskEvent(models.Model):
    class Type(models.TextChoices):
        CREATED = "created", "Created"
        CLAIMED = "claimed", "Claimed"
        HEARTBEAT = "heartbeat", "Heartbeat"
        STATUS_CHANGED = "status_changed", "Status changed"
        RELEASED = "released", "Released"
        NOTE = "note", "Note"
        EXECUTION_LAUNCHED = "execution.launched", "Execution launched"
        EXECUTION_LINKED = "execution.linked", "Execution session linked"
        EXECUTION_DONE = "execution.done", "Execution outcome"
        HANDOFF_AUTO_ANSWER = "handoff.auto_answer", "Hand-off auto-answer"

    task = models.ForeignKey(Task, on_delete=models.PROTECT, related_name="events")
    agent = models.ForeignKey(Agent, null=True, blank=True, on_delete=models.PROTECT)
    event_type = models.CharField(max_length=20, choices=Type.choices)
    message = models.TextField(blank=True)
    # Human who caused this (#44); the message keeps the historical text label.
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class Worker(models.Model):
    """Persistent OpenCode worker bridge identity (contract #1/#8).

    The Worker row is provisioned explicitly and bound to exactly one Agent whose
    Bearer key authorizes its writes. Observed fields (sync health, endpoint and
    model metadata) are updated only by authenticated worker syncs and never carry
    OpenCode or provider credentials.
    """

    name = models.CharField(max_length=100, unique=True)
    agent = models.OneToOneField(Agent, null=True, on_delete=models.PROTECT, related_name="worker")
    is_enabled = models.BooleanField(default=True)
    hostname = models.CharField(max_length=255, blank=True)
    # Credential-free declared endpoint; userinfo is stripped on ingest.
    opencode_url = models.URLField(max_length=500, blank=True)
    protocol_version = models.PositiveIntegerField(null=True, blank=True)
    opencode_version = models.CharField(max_length=64, blank=True)
    # Observed directory scope and creation default from the bridge.
    directory = models.CharField(max_length=500, blank=True)
    create_directory = models.CharField(max_length=500, blank=True)
    # Local OpenCode reachability, SSE stream state and last bridge-side error.
    connected = models.BooleanField(default=False)
    stream_connected = models.BooleanField(default=False)
    last_error = models.TextField(blank=True)
    last_error_at = models.DateTimeField(null=True, blank=True)
    # Connected model/agent catalog observed from the local OpenCode endpoint.
    default_model = models.JSONField(null=True, blank=True)
    model_catalog = models.JSONField(default=list, blank=True)
    agent_catalog = models.JSONField(default=list, blank=True)
    codex_usage = models.JSONField(null=True, blank=True)
    # Inventory window limits and discarded-event counters reported by the bridge.
    session_limit = models.PositiveIntegerField(default=50)
    message_limit = models.PositiveIntegerField(default=30)
    dropped_events = models.PositiveIntegerField(default=0)
    # Last envelope's unacknowledged event count; older bridges do not report it.
    buffered_events = models.PositiveIntegerField(null=True, blank=True)
    # Worker heartbeat: freshness of the last authenticated, acknowledged sync.
    last_sync_at = models.DateTimeField(null=True, blank=True, db_index=True)
    # Acknowledged event batch for idempotent sync retries (#11).
    last_batch_id = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def is_online(self, now=None):
        if self.last_sync_at is None:
            return False
        threshold = timedelta(seconds=settings.WORKER_OFFLINE_SECONDS)
        now = now or timezone.now()
        return now - self.last_sync_at <= threshold


class ServerState(models.Model):
    """Durable server state; the sync epoch decides bridge snapshot republishing.

    Unlike the POC's per-process in-memory epoch, the epoch is a durable database
    row so different ASGI processes return the same value and planned resyncs are
    explicit (services.regenerate_sync_epoch). A restored/empty database yields a
    fresh epoch, which bridges treat as republish-snapshots.
    """

    sync_epoch = models.UUIDField(default=uuid.uuid4, editable=False)
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["id"], name="server_state_singleton")]

    def __str__(self):
        return f"epoch={self.sync_epoch}"


class WorkerCommand(models.Model):
    """One durable remote command queued for a worker (issue #12).

    Delivery lifecycle: queued -> dispatched -> done | error, exactly as #8.
    "dispatched" is terminal for dispatch attempts (delivery is never auto-
    retried because a create/prompt may already have executed). Bridge-side
    uncertain delivery (receipt lost after potentially executing) is reported
    as an error whose text marks uncertainty; the server then flags it
    delivery_uncertain and keeps it visible until staff resolve it explicitly
    (services.resolve_worker_command). Worker results are idempotent: repeated
    uploads of the same outcome change nothing.
    """

    ACTION_CHOICES = [
        ("create", "create"),
        ("prompt", "prompt"),
        ("interrupt", "interrupt"),
        ("permission.reply", "permission.reply"),
        ("question.reply", "question.reply"),
        ("question.reject", "question.reject"),
    ]

    worker = models.ForeignKey(Worker, on_delete=models.CASCADE, related_name="commands")
    created_by = models.ForeignKey(
        Agent, on_delete=models.PROTECT, null=True, blank=True, related_name="issued_commands"
    )
    actor_label = models.CharField(max_length=100, blank=True)
    # Human who caused this (#44); the message keeps the historical text label.
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    action = models.CharField(max_length=32, choices=ACTION_CHOICES)
    payload = models.JSONField(default=dict, blank=True)
    remote_session_id = models.CharField(max_length=128, blank=True)
    session = models.ForeignKey(
        "WorkerSession", on_delete=models.SET_NULL, null=True, blank=True, related_name="commands"
    )
    request_id = models.CharField(max_length=128, blank=True)
    # Absent ids are stored as NULL so empty strings cannot collide under the
    # (created_by, client_request_id) uniqueness across repeated commands.
    client_request_id = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    payload_fingerprint = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=16,
        choices=[
            ("queued", "queued"),
            ("dispatched", "dispatched"),
            ("done", "done"),
            ("error", "error"),
        ],
        default="queued",
        db_index=True,
    )
    delivery_uncertain = models.BooleanField(default=False)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(null=True, blank=True)
    error = models.TextField(blank=True)
    uncertain_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["worker", "status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["created_by", "client_request_id"], name="client_request_key"
            ),
        ]

    def __str__(self):
        return f"{self.worker.name}/{self.pk}:{self.action}"


class PendingInteraction(models.Model):
    """A worker-scoped permission approval or ordered question batch (#14).

    POC parity: request rows come from the bridge's authoritative pending
    snapshot inside the sync envelope. Resolution happens ONLY through a
    complete snapshot (another client/TUI answered) — command failures or a
    partial/incomplete batch never resolve central state. A dispatched reply
    command marks this row reply_pending (visible, single active reply per
    request enforced in services) but resolution is still snapshot-owned.
    """

    KIND_CHOICES = [("permission", "permission"), ("question", "question")]

    worker = models.ForeignKey(
        Worker, on_delete=models.CASCADE, related_name="pending_interactions"
    )
    remote_session_id = models.CharField(max_length=128, blank=True, db_index=True)
    session = models.ForeignKey(
        "WorkerSession",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pending_interactions",
    )
    kind = models.CharField(max_length=16, choices=KIND_CHOICES)
    request_id = models.CharField(max_length=128)
    data = models.JSONField(default=dict)
    reply_command = models.ForeignKey(
        "WorkerCommand", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    reply_command_id_remote = models.CharField(max_length=64, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True, db_index=True)
    resolution = models.CharField(max_length=64, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["worker", "kind"])]
        constraints = [
            models.UniqueConstraint(
                fields=["worker", "kind", "request_id"], name="worker_kind_request"
            ),
        ]

    def __str__(self):
        return f"{self.worker.name}/{self.kind}:{self.request_id}"


class WorkerSession(models.Model):
    """A session as seen by one worker, keyed by (worker, remote_session_id).

    Two workers reporting the same remote ID stay isolated. OpenCode remains the
    canonical history owner: the server keeps only the published bounded window
    plus completeness metadata, so a message missing from a later window is not
    silently treated as deleted.
    """

    worker = models.ForeignKey(Worker, on_delete=models.PROTECT, related_name="sessions")
    remote_id = models.CharField(max_length=128, db_index=True)
    directory = models.CharField(max_length=500, blank=True)
    title = models.CharField(max_length=500, blank=True)
    agent_name = models.CharField(max_length=100, blank=True)
    # Human workspace state, never overwritten by worker observations.
    pinned_at = models.DateTimeField(null=True, blank=True, db_index=True)
    model = models.JSONField(null=True, blank=True)
    # Remote parent/subagent linkage; parent resolves to a same-worker session row.
    remote_parent_id = models.CharField(max_length=128, blank=True, db_index=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="subagents"
    )
    # Remote endpoint execution state for this session (idle/busy/...), tracked
    # separately from machine-wide connectivity (#10) and discovery (#9 reads).
    execution_status = models.CharField(max_length=32, blank=True)
    last_error = models.TextField(blank=True)
    last_error_at = models.DateTimeField(null=True, blank=True)
    remote_created_ms = models.BigIntegerField(null=True, blank=True)
    remote_updated_ms = models.BigIntegerField(null=True, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True, db_index=True)
    last_seen_at = models.DateTimeField(null=True, blank=True, db_index=True)
    # Published-window completeness metadata for the latest message snapshot.
    window_count = models.PositiveIntegerField(default=0)
    window_oldest_id = models.CharField(max_length=128, blank=True)
    window_complete = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_seen_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["worker", "remote_id"], name="worker_remote_session")
        ]
        indexes = [models.Index(fields=["worker", "-last_seen_at"])]

    def __str__(self):
        return f"{self.worker.name}/{self.remote_id}"


class WorkerMessage(models.Model):
    """Upserted message snapshot with structured parts, per worker session."""

    session = models.ForeignKey(WorkerSession, on_delete=models.PROTECT, related_name="messages")
    remote_id = models.CharField(max_length=128, db_index=True)
    role = models.CharField(max_length=16, blank=True)
    content = models.JSONField(default=dict, blank=True)
    parts = models.JSONField(default=list, blank=True)
    remote_time = models.BigIntegerField(null=True, blank=True)
    published_at = models.DateTimeField(auto_now_add=True)
    in_last_window = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-remote_time", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["session", "remote_id"], name="session_remote_message")
        ]
        indexes = [models.Index(fields=["session", "-remote_time", "-id"])]

    def __str__(self):
        return f"{self.session.remote_id}/{self.remote_id}"


class WorkerEvent(models.Model):
    """Durable bounded worker observation; the global PK is the stable cursor."""

    worker = models.ForeignKey(Worker, on_delete=models.PROTECT, related_name="events")
    session = models.ForeignKey(
        WorkerSession, null=True, blank=True, on_delete=models.PROTECT, related_name="events"
    )
    remote_session_id = models.CharField(max_length=128, blank=True, db_index=True)
    event_type = models.CharField(max_length=64, db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    # Deduplication key for repeated/republished identical frames.
    body_hash = models.CharField(max_length=64, blank=True, db_index=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["worker", "-id"])]

    def __str__(self):
        return f"{self.worker.name}/{self.pk}:{self.event_type}"


class TaskExecutionAttempt(models.Model):
    """One durable ready-and-launchable execution attempt of a task (issue #13).

    Lifecycle rules (#1 contract): the owner agent claims the task through the
    existing atomic services; launch then queues a create command on the owner's
    bound worker and links worker + workspace directory + create/prompt commands
    + eventually the observed OpenCode session. Remote events never move Task
    status — review/done stay explicit with the existing permission rules — and
    a worker heartbeat never renews task ownership (independent clocks).
    Exactly ONE attempt stays outcome=pending per task (partial unique
    constraint): replacements require resolving the running one first (no
    silent dual execution). Outcomes: pending → accepted | error | uncertain.
    """

    class Outcome(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        ERROR = "error", "Error"
        UNCERTAIN = "uncertain", "Uncertain"

    task = models.ForeignKey(Task, on_delete=models.PROTECT, related_name="execution_attempts")
    owner = models.ForeignKey(Agent, on_delete=models.PROTECT, related_name="execution_attempts")
    worker = models.ForeignKey(Worker, on_delete=models.PROTECT, related_name="execution_attempts")
    directory = models.CharField(max_length=500, blank=True)
    create_command = models.ForeignKey(
        WorkerCommand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attempts_created",
    )
    prompt_command = models.ForeignKey(
        WorkerCommand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attempts_prompted",
    )
    remote_session_id = models.CharField(max_length=128, blank=True, db_index=True)
    session = models.ForeignKey(
        WorkerSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="execution_attempts",
    )
    outcome = models.CharField(
        max_length=16, choices=Outcome.choices, default=Outcome.PENDING, db_index=True
    )
    outcome_detail = models.TextField(blank=True)
    launched_at = models.DateTimeField(auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["task", "outcome"])]
        constraints = [
            models.UniqueConstraint(
                fields=["task"],
                name="one_pending_attempt_per_task",
                condition=Q(outcome="pending"),
            ),
        ]

    def __str__(self):
        return f"attempt {self.pk} task={self.task_id} worker={self.worker.name}:{self.outcome}"


def planning_columns():
    return ["Ideas", "Backlog", "Ready", "In progress", "Completed"]


class ProjectPlan(models.Model):
    project = models.OneToOneField(Project, on_delete=models.PROTECT, related_name="plan")
    default_worker = models.ForeignKey(Worker, null=True, blank=True, on_delete=models.PROTECT)
    directory = models.CharField(max_length=500, blank=True)
    model = models.JSONField(null=True, blank=True)
    # OpenCode agent name; blank inherits the worker's default agent.
    agent = models.CharField(max_length=100, blank=True)
    context = models.TextField(blank=True)
    instructions = models.TextField(blank=True)
    # Hand-off default for cards launched from this project (#137); a card may override it.
    handoff_mode = models.CharField(
        max_length=16, choices=Task.HandoffMode.choices, default=Task.HandoffMode.OFF
    )
    templates = models.JSONField(default=list, blank=True)
    columns = models.JSONField(default=planning_columns)
    playing = models.BooleanField(default=False)
    pause_reason = models.TextField(blank=True)
    revision = models.PositiveIntegerField(default=0)


class PlanningCard(models.Model):
    plan = models.ForeignKey(ProjectPlan, on_delete=models.PROTECT, related_name="cards")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    checklist = models.JSONField(default=list, blank=True)
    labels = models.JSONField(default=list, blank=True)
    column = models.CharField(max_length=100, default="Backlog")
    position = models.PositiveIntegerField(default=0)
    instructions = models.TextField(blank=True)
    # Per-task overrides; blank/None inherit the project defaults.
    worker = models.ForeignKey(
        Worker, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    agent = models.CharField(max_length=100, blank=True)
    model = models.JSONField(null=True, blank=True)
    # Blank inherits the project's hand-off default (#137). Unlike agent/model this
    # is not a worker capability, so it inherits even on a non-default worker.
    handoff_mode = models.CharField(
        max_length=16, choices=Task.HandoffMode.choices, blank=True, default=""
    )
    task = models.OneToOneField(Task, null=True, blank=True, on_delete=models.PROTECT)
    archived = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "pk"]


class PlanningJob(models.Model):
    plan = models.ForeignKey(ProjectPlan, on_delete=models.PROTECT, related_name="jobs")
    card = models.ForeignKey(PlanningCard, on_delete=models.PROTECT, related_name="jobs")
    worker = models.ForeignKey(Worker, on_delete=models.PROTECT)
    position = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, default="queued", db_index=True)
    # Frozen configuration/card context at admission; final prompt adds prior results.
    snapshot = models.JSONField(default=dict)
    prompt = models.TextField(blank=True)
    report_token_hash = models.CharField(max_length=64, blank=True, editable=False)
    # Set when this job executes one stage of a pipe (#437). Stage order, worker
    # and model live on PipeStage; the queue remains the only executor.
    pipe_stage = models.ForeignKey(
        "PipeStage", null=True, blank=True, on_delete=models.SET_NULL, related_name="jobs"
    )
    attempt = models.OneToOneField(
        TaskExecutionAttempt, null=True, blank=True, on_delete=models.PROTECT
    )
    stop_command = models.ForeignKey(
        WorkerCommand,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="planning_stops",
    )
    detail = models.TextField(blank=True)
    actor = models.CharField(max_length=100)
    # Human who caused this (#44); the message keeps the historical text label.
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["plan"], condition=Q(status="running"), name="one_running_planning_job"
            ),
            models.UniqueConstraint(
                fields=["card"],
                condition=Q(status__in=["queued", "running"]),
                name="one_live_job_per_card",
            ),
        ]


class Pipe(models.Model):
    """Named, ordered plan -> execute -> test pipeline (#437).

    A pipe is not a second executor: each stage becomes an ordinary
    ``PlanningJob`` in the project's durable queue, and only the next stage is
    admitted after the previous stage's task is explicitly done (or after an
    explicit checkpoint approval).
    """

    class Failure(models.TextChoices):
        STOP = "stop", "Stop and ask a human"
        LOOP = "loop", "Loop back and retry"

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        AWAITING_APPROVAL = "awaiting_approval", "Awaiting approval"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    plan = models.ForeignKey(ProjectPlan, on_delete=models.PROTECT, related_name="pipes")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True
    )
    # Test-stage failure policy and its bounded retry budget.
    on_failure = models.CharField(max_length=10, choices=Failure.choices, default=Failure.STOP)
    max_retries = models.PositiveSmallIntegerField(default=1)
    retries_used = models.PositiveSmallIntegerField(default=0)
    # Highest stage position whose checkpoint a human approved.
    approved_stage = models.PositiveIntegerField(default=0)
    # Latest failed artifact, kept across retries for the next attempt's prompt.
    last_failure = models.TextField(blank=True)
    detail = models.TextField(blank=True)
    # Removed pipes stay for audit but drop out of the active dashboard/queue.
    archived = models.BooleanField(default=False, db_index=True)
    actor = models.CharField(max_length=100, blank=True)
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return f"Pipe {self.pk}:{self.title}"


class PipeStage(models.Model):
    """One ordered step of a pipe, bound to a card (and so to a task on launch)."""

    class Role(models.TextChoices):
        PLAN = "plan", "Plan"
        EXECUTE = "execute", "Execute"
        TEST = "test", "Test"
        CUSTOM = "custom", "Custom"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped"

    pipe = models.ForeignKey(Pipe, on_delete=models.PROTECT, related_name="stages")
    position = models.PositiveIntegerField(default=1)
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOM)
    instructions = models.TextField(blank=True)
    worker = models.ForeignKey(Worker, on_delete=models.PROTECT, related_name="+")
    agent = models.CharField(max_length=100, blank=True)
    model = models.JSONField(null=True, blank=True)
    directory = models.CharField(max_length=500, blank=True)
    requires_approval = models.BooleanField(default=False)
    card = models.ForeignKey(
        PlanningCard, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    # Handoff artifact: the completed task's result summary for this stage.
    artifact = models.TextField(blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["pipe", "position"], name="unique_pipe_stage_position")
        ]

    def __str__(self):
        return f"Pipe {self.pipe_id} stage {self.position}:{self.name}"


class NotionLink(models.Model):
    """Outbound Notion mirror state for one project or task (GH #94).

    The coordinator stays authoritative; this row only remembers which Notion page
    mirrors an object and what was last pushed, so the sync can skip unchanged rows.
    A task is due for sync when it has no link or ``task.updated_at`` moved past
    ``source_updated_at``; projects are compared by payload hash each pass.
    """

    project = models.OneToOneField(
        Project, null=True, blank=True, on_delete=models.CASCADE, related_name="notion_link"
    )
    task = models.OneToOneField(
        Task, null=True, blank=True, on_delete=models.CASCADE, related_name="notion_link"
    )
    page_id = models.CharField(max_length=64, blank=True, db_index=True)
    # Task.updated_at consumed by the last successful pass (tasks only).
    source_updated_at = models.DateTimeField(null=True, blank=True)
    props_hash = models.CharField(max_length=64, blank=True)
    body_hash = models.CharField(max_length=64, blank=True)
    # Heartbeat and Updated are pushed on a throttle, separately from props_hash.
    heartbeat_pushed = models.DateTimeField(null=True, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    failures = models.PositiveIntegerField(default=0)
    retry_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(project__isnull=False, task__isnull=True)
                | Q(project__isnull=True, task__isnull=False),
                name="notion_link_single_target",
            ),
        ]

    def __str__(self):
        target = f"project {self.project_id}" if self.project_id else f"task {self.task_id}"
        return f"Notion {target} → {self.page_id or 'unlinked'}"


class ChatRoom(models.Model):
    """A persisted multi-participant conversation scoped to one project (GH #149).

    Several AI participants, each holding a distinct role and bound to its own
    model, read one shared history and answer in character. Turn exclusivity uses
    the ``VoiceConversation.busy_until`` lease pattern: the lease identity is the
    exact ``turn_busy_until`` value, so a turn proves ownership by matching its own
    deadline and a successor that overwrote it makes the loser abort without
    mutating. ``pending_speakers`` keeps the round-robin order durable, so a crash
    mid-turn loses at most the speaker in flight instead of skipping it.
    """

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="chat_rooms")
    name = models.CharField(max_length=120)
    topic = models.TextField(blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True
    )
    rounds_per_turn = models.PositiveSmallIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="chat_rooms"
    )
    turn_busy_until = models.DateTimeField(null=True, blank=True)
    turn_seq = models.PositiveIntegerField(default=0)
    # Participant ids still owed a reply for the current turn, consumed from the front.
    pending_speakers = models.JSONField(default=list, blank=True)
    # Only ever written under the room row lock, so they cannot drift from the rows.
    message_count = models.PositiveIntegerField(default=0)
    history_bytes = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["project", "name"], name="chat_room_name_per_project")
        ]
        indexes = [models.Index(fields=["status", "-updated_at"])]

    def __str__(self):
        return f"Room {self.pk}:{self.name}"


class ChatParticipant(models.Model):
    """A role in a room, bound to a model and (for the worker kind) to a worker.

    ``PipeStage`` is the existing (role, worker, agent, model) binding shape, but
    ``PipeStage.role`` is a closed pipeline label that cannot carry a persona, so a
    participant keeps a free-text ``role`` label plus its own ``persona`` prompt.
    """

    class Kind(models.TextChoices):
        PROVIDER = "provider", "Server-side provider call"
        WORKER = "worker", "Bridge worker session"

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="participants")
    position = models.PositiveSmallIntegerField()
    role = models.CharField(max_length=60)
    persona = models.TextField(blank=True)
    # Named ProjectPlan template, not the free-text conversational role label.
    # Blank resolves a matching role name, then the project's custom template.
    prompt_template = models.CharField(max_length=100, blank=True)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.PROVIDER)
    model = models.JSONField(null=True, blank=True)
    worker = models.ForeignKey(
        Worker, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    agent = models.CharField(max_length=100, blank=True)
    # At most one acting participant per room; every other participant is read-only.
    can_act = models.BooleanField(default=False)
    is_muted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["room", "position"], name="chat_participant_position"),
            models.UniqueConstraint(fields=["room", "role"], name="chat_participant_role"),
            models.UniqueConstraint(
                fields=["room"],
                condition=Q(can_act=True),
                name="chat_room_single_actor",
            ),
            models.CheckConstraint(
                condition=Q(kind="provider", worker__isnull=True)
                | Q(kind="worker", worker__isnull=False),
                name="chat_participant_kind_binding",
            ),
        ]

    def __str__(self):
        return f"Room {self.room_id} {self.position}:{self.role}"


class ChatPromptRun(models.Model):
    """Immutable snapshot recorded before each provider attempt, even failed calls."""

    room = models.ForeignKey(ChatRoom, on_delete=models.PROTECT, related_name="prompt_runs")
    participant = models.ForeignKey(ChatParticipant, null=True, on_delete=models.SET_NULL)
    turn = models.PositiveIntegerField()
    role = models.CharField(max_length=60)
    snapshot = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]


class ChatMessage(models.Model):
    """One persisted room message. The server-owned ``seq`` is the read cursor.

    Unlike the observed worker transcript, every write here is ours, so there are
    no out-of-order backfills and no retention gaps: a gapless per-room sequence
    replaces the worker path's ``remote_time``/pk compound cursor.
    """

    class Author(models.TextChoices):
        HUMAN = "human", "Human"
        PARTICIPANT = "participant", "Participant"
        SYSTEM = "system", "System"

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="messages")
    seq = models.PositiveIntegerField()
    turn = models.PositiveIntegerField(default=0)
    author_kind = models.CharField(max_length=16, choices=Author.choices)
    participant = models.ForeignKey(
        ChatParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages"
    )
    author_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # Denormalized so a removed participant's lines keep their speaker name.
    role_label = models.CharField(max_length=60, blank=True)
    text = models.TextField()
    tool_events = models.JSONField(default=list, blank=True)
    model = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-seq", "-pk"]
        constraints = [models.UniqueConstraint(fields=["room", "seq"], name="chat_message_seq")]
        indexes = [models.Index(fields=["room", "-seq"])]

    def __str__(self):
        return f"Room {self.room_id} message {self.seq}"


class ChatToolResult(models.Model):
    """Write-idempotency ledger for an acting participant's tool calls.

    Same shape and purpose as ``VoiceToolResult``: a replayed write returns the
    first result instead of performing the side effect twice.
    """

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="tool_results")
    participant = models.ForeignKey(
        ChatParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    fingerprint = models.CharField(max_length=64)
    tool = models.CharField(max_length=40)
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["room", "fingerprint"], name="chat_tool_result_once")
        ]

    def __str__(self):
        return f"Room {self.room_id} tool {self.tool}"


class ChatWorkerTurn(models.Model):
    """Correlates a worker-backed participant's turn to its dispatched command.

    Unused until worker-backed participants land (GH #150); it ships now so that
    phase stays additive and needs no second migration of the participant table.
    A ``prompt`` command returns no reply text, so the reply is recovered by
    matching new assistant ``WorkerMessage`` rows above ``watermark_message_id``.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        DISPATCHED = "dispatched", "Dispatched"
        ANSWERED = "answered", "Answered"
        FAILED = "failed", "Failed"

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="worker_turns")
    participant = models.ForeignKey(
        ChatParticipant, on_delete=models.CASCADE, related_name="worker_turns"
    )
    turn = models.PositiveIntegerField()
    create_command = models.ForeignKey(
        WorkerCommand, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    prompt_command = models.ForeignKey(
        WorkerCommand, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    remote_session_id = models.CharField(max_length=128, blank=True)
    watermark_message_id = models.BigIntegerField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    reply = models.ForeignKey(
        ChatMessage, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    dispatched_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["turn", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["room", "turn", "participant"], name="chat_worker_turn_once"
            )
        ]

    def __str__(self):
        return f"Room {self.room_id} turn {self.turn} participant {self.participant_id}"


class ProjectDocument(models.Model):
    """A project's document. Names live here; the files live in the document bucket.

    Archiving hides a document but keeps its versions and files, so it can be undone.
    """

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="documents")
    title = models.CharField(max_length=200)
    filename = models.CharField(max_length=200)
    description = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.CharField(max_length=160, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    archived_by = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["-updated_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "filename"],
                condition=Q(archived_at__isnull=True),
                name="document_filename_once_per_project",
            )
        ]

    def __str__(self):
        return f"{self.project_id}/{self.filename}"


class DocumentVersion(models.Model):
    """One immutable file. Saving a document again adds a version, never replaces one."""

    document = models.ForeignKey(ProjectDocument, on_delete=models.CASCADE, related_name="versions")
    number = models.PositiveIntegerField()
    storage_key = models.CharField(max_length=200, unique=True, editable=False)
    content_type = models.CharField(max_length=120)
    size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(max_length=160)

    class Meta:
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(fields=["document", "number"], name="document_version_once")
        ]

    def __str__(self):
        return f"Document {self.document_id} version {self.number}"
