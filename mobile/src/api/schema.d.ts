// Generated from openapi/schema.json by `npm run api:generate --prefix frontend`. Do not edit.
export interface paths {
  "/api/v1/agents": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Owner configuration surface; agent keys never grant provisioning rights. */
    get: operations["agents_list"];
    put?: never;
    /** @description Owner configuration surface; agent keys never grant provisioning rights. */
    post: operations["agents_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/attempts/{id}/link": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Explicit authorized attempt↔session link after ownership checks (#13). */
    post: operations["attempts_link_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/csrf": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** Set the csrftoken cookie and return the token for the X-CSRFToken header */
    get: operations["auth_csrf"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/login": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Start a browser session (requires X-CSRFToken) */
    post: operations["auth_login"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/logout": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** End the browser session (requires X-CSRFToken) */
    post: operations["auth_logout"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/me": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** The signed-in user */
    get: operations["auth_me"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/password": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Change your own password (requires the current one) */
    post: operations["auth_change_password"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/tokens": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Your device tokens (owners: ?all=true for everyone's)
     * @description Issue (public, credentials in the body) and list (signed in) device tokens.
     */
    get: operations["auth_tokens_list"];
    put?: never;
    /**
     * Sign in from a device and receive a token (shown once)
     * @description Issue (public, credentials in the body) and list (signed in) device tokens.
     */
    post: operations["auth_tokens_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/auth/tokens/{id}/revoke": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Revoke one of your tokens ('current' for this device); owners revoke any */
    post: operations["auth_tokens_revoke"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/models": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    get: operations["chat_models_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/rooms": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    get: operations["chat_rooms_list"];
    put?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    post: operations["chat_rooms_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    get: operations["chat_room_retrieve"];
    put?: never;
    post?: never;
    /** @description Close the room. History is retained; hard deletion is admin-only. */
    delete: operations["chat_room_close"];
    options?: never;
    head?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    patch: operations["chat_room_update"];
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}/advance": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    post: operations["chat_room_advance"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}/messages": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    get: operations["chat_messages_list"];
    put?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    post: operations["chat_messages_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}/participants": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    post: operations["chat_participant_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}/participants/{participant_id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    delete: operations["chat_participant_delete"];
    options?: never;
    head?: never;
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    patch: operations["chat_participant_update"];
    trace?: never;
  };
  "/api/v1/chat/rooms/{id}/prompts": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Base: owners write, agent keys and signed-in viewers read. */
    get: operations["chat_prompt_runs_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/commands": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Durable command queue APIs (issue #12): members any worker; agents own worker. */
    get: operations["commands_list"];
    put?: never;
    /** @description Durable command queue APIs (issue #12): members any worker; agents own worker. */
    post: operations["commands_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/commands/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Durable command queue APIs (issue #12): members any worker; agents own worker. */
    get: operations["commands_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/commands/{id}/resolve": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Explicit member reconciliation for uncertain or pending commands (#12). */
    post: operations["commands_resolve_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/dashboard/state": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** Dashboard snapshot: counts, projects, agents, recent tasks and events */
    get: operations["dashboard_state"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/dashboard/workspace": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** Workspace totals, agent assignments and events for a task filter */
    get: operations["dashboard_workspace"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/documents": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description List documents. Answers from the main database even if the storage is off. */
    get: operations["documents_list"];
    put?: never;
    post: operations["documents_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/documents/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["documents_retrieve"];
    put?: never;
    post?: never;
    /** @description Hide a document; its files are kept. Agents add documents, people remove them. */
    delete: operations["documents_archive"];
    options?: never;
    head?: never;
    patch: operations["documents_update"];
    trace?: never;
  };
  "/api/v1/documents/{id}/file": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["documents_file"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/documents/{id}/text": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Read a text document in parts. Other formats answer 415: download the file. */
    get: operations["documents_text"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/documents/{id}/versions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["documents_add_version"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/documents/storage": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Whether files can be opened and saved right now. */
    get: operations["documents_storage"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/interactions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Unresolved permission and question requests across workers (#55)
     * @description Pending approvals for the mobile and web inboxes.
     *
     *     Humans see every worker's requests; agent keys only their bound worker's.
     *     Answer with POST /api/v1/commands (permission.reply, question.reply,
     *     question.reject), which requires a member.
     */
    get: operations["interactions_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/invites": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["invites_list"];
    put?: never;
    /** Create a single-use invite link (returned once) */
    post: operations["invites_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/invites/{id}/revoke": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["invites_revoke"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/invites/accept": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Accept an invite: create the account and start a session */
    post: operations["invites_accept"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/invites/check": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Preview a pending invite before accepting (requires X-CSRFToken) */
    post: operations["invites_check"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/meta": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Deployment facts for the SPA (no authentication)
     * @description Public, data-free facts the SPA needs before sign-in (#50).
     */
    get: operations["meta"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/overview": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["overview_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/planning/jobs/{id}/report": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["planning_jobs_report_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/projects": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["projects_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/projects/{slug}/pipes": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Read a project's pipes and stages; agent keys and viewers may read. */
    get: operations["project_pipes_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/projects/{slug}/pipes/{pipe_id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Read one pipe owned by the project; a foreign pipe is a 404. */
    get: operations["project_pipe_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/projects/{slug}/planning": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["projects_planning_retrieve"];
    put?: never;
    post: operations["projects_planning_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/realtime/ticket": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Single-use ticket for /ws/dashboard/ (send as WebSocket subprotocols) */
    post: operations["realtime_ticket"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/session-pins": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["session_pins_retrieve"];
    put?: never;
    post: operations["session_pins_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/sessions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Unified cross-worker session list (#15).
     *
     *     Workers stay isolated: the same remote ID on two workers remains two rows.
     *     Agents read only sessions of their bound worker; humans read everything.
     */
    get: operations["sessions_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["tasks_list"];
    put?: never;
    post: operations["tasks_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["tasks_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch: operations["tasks_partial_update"];
    trace?: never;
  };
  "/api/v1/tasks/{id}/claim": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_claim_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/events": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["tasks_events_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/heartbeat": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_heartbeat_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/launch": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Authorized remote launch (issue #13): atomic-claim-based, idempotent. */
    post: operations["tasks_launch_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/notes": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_notes_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/release": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_release_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/{id}/status": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_status_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/tasks/next": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["tasks_next_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/users": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["users_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/users/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    /** Change a user's role and/or active state (keeps an active owner) */
    patch: operations["users_update"];
    trace?: never;
  };
  "/api/v1/users/{id}/password": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** Set a new password for a user (their sessions end) */
    post: operations["users_set_password"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/chat": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["voice_chat_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/sessions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["voice_sessions_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/sessions/{id}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["voice_sessions_retrieve"];
    put?: never;
    post?: never;
    delete: operations["voice_sessions_destroy"];
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/speech": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["voice_speech_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/status": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["voice_status_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/tools/{operation}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Owner-scoped PM capability tool. Task operations: update_task edits title, description or priority (at least one); update_task_status requires reason for blocked and result_summary for done/review; add_task_note appends an audited note. VOICE_TASK_AGENT binds an existing active Agent server-side. Unclaimed/unstarted tasks can be edited directly; started/queued/running tasks require that Agent's claim. claim_task reuses readiness rules, never steals a reservation or launches work. Refusals name task and owner and are mutation-free; successful task actions return current id/title/status. Queue operations: get_queue/play_queue/pause_queue/stop_queue require project; remove_queued_job requires project and job_id; retarget_queued_job also requires at least one of worker, agent, model (provider/model). Only queued jobs can be removed/retargeted. Responses contain result.action, affected job/task/worker/agent/model/directory and truthful state. Stop accepts a durable interrupt, not confirmed completion. Cancellation invalidates queued execution. Every call rechecks capability and owner access. */
    post: operations["voice_tools_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/voice/transcriptions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations["voice_transcriptions_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/worker/sync": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Outbound bridge sync (#11): one authenticated envelope per cycle. */
    post: operations["worker_sync_create"];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}/events": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_events_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}/sessions": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_sessions_list"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}/sessions/{sid}": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_sessions_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}/sessions/{sid}/export": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_sessions_export_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/workers/{name}/sessions/{sid}/messages": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * @description Authenticated, credential-free worker registry reads (#10, #15).
     *
     *     The registry stays readable by every agent; session data is scoped to the
     *     bound agent (#15): worker-scoped identity extends the project/task rules.
     */
    get: operations["workers_sessions_messages_retrieve"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
}
export type webhooks = Record<string, never>;
export interface components {
  schemas: {
    AcceptInviteInputRequest: {
      token: string;
      username: string;
      password: string;
      email?: string;
    };
    /**
     * @description * `owner` - Owner
     *     * `member` - Member
     *     * `viewer` - Viewer
     * @enum {string}
     */
    AccountRoleEnum: "owner" | "member" | "viewer";
    /**
     * @description * `create` - create
     *     * `prompt` - prompt
     *     * `interrupt` - interrupt
     *     * `permission.reply` - permission.reply
     *     * `question.reply` - question.reply
     *     * `question.reject` - question.reject
     * @enum {string}
     */
    ActionEnum:
      | "create"
      | "prompt"
      | "interrupt"
      | "permission.reply"
      | "question.reply"
      | "question.reject";
    AdvanceInputRequest: {
      rounds?: number;
      reset?: boolean;
    };
    AgentCard: {
      id: number;
      name: string;
      is_active: boolean;
      /** Format: date-time */
      last_seen: string | null;
      /** Format: date-time */
      created_at: string;
    };
    AgentCardPage: {
      count: number;
      items: components["schemas"]["AgentCard"][];
    };
    AgentCredentials: {
      id: number;
      name: string;
      is_active: boolean;
      /** Format: date-time */
      last_seen: string | null;
      /** Format: date-time */
      created_at: string;
      /** @description Shown once. */
      api_key: string;
    };
    AgentRegistrationRequest: {
      name: string;
    };
    Assignment: {
      id: number;
      title: string;
      status: components["schemas"]["TaskStatusEnum"];
      /** Format: date-time */
      heartbeat_at: string | null;
    };
    AttemptLinkRequest: {
      sessionID: string;
    };
    /** @enum {unknown} */
    BlankEnum: "";
    CardInputRequest: {
      id?: number;
      title: string;
      description: string;
      column: string;
      position?: number;
      labels: string[];
      checklist: components["schemas"]["ChecklistItemRequest"][];
      instructions: string;
      worker?: string;
      agent?: string;
      model?: components["schemas"]["ModelChoiceRequest"] | null;
      handoff_mode?:
        | components["schemas"]["HandoffModeEnum"]
        | components["schemas"]["BlankEnum"];
    };
    ChatInputRequest: {
      text: string;
    };
    ChatModelChoiceRequest: {
      providerID: string;
      modelID: string;
    };
    ChatOutput: {
      text: string;
      events: components["schemas"]["ToolEvent"][];
    };
    ChecklistItemRequest: {
      text: string;
      /** @default false */
      done: boolean;
    };
    ClaimNextRequest: {
      project?: string | null;
    };
    CommandRequest: {
      worker: string;
      action: components["schemas"]["ActionEnum"];
      payload?: {
        [key: string]: unknown;
      };
      sessionID?: string;
      client_request_id?: string;
    };
    /**
     * @description * `done` - done
     *     * `error` - error
     * @enum {string}
     */
    CommandResolutionEnum: "done" | "error";
    ConversationLimitsOutput: {
      max_messages: number;
      max_history_bytes: number;
      max_output_tokens: number;
      context_window_tokens: number;
      context_accounting: string;
    };
    CreatedInvite: {
      id: number;
      role: components["schemas"]["AccountRoleEnum"];
      token_prefix: string;
      note: string;
      readonly status: string;
      readonly created_by: string | null;
      /** Format: date-time */
      created_at: string;
      /** Format: date-time */
      expires_at: string;
      /** Format: date-time */
      used_at: string | null;
      readonly used_by: string | null;
      /** Format: date-time */
      revoked_at: string | null;
      /** @description Shown once; only its hash is stored. */
      token: string;
      /** @description Share this link manually. Shown once. */
      url: string;
    };
    CsrfToken: {
      csrfToken: string;
    };
    DashboardAgent: {
      name: string;
      is_active: boolean;
      /** Format: date-time */
      last_seen: string | null;
    };
    DashboardEvent: {
      id: number;
      task_id: number;
      title: string;
      project: string;
      readonly agent: string;
      event_type: string;
      message: string;
      /** Format: date-time */
      created_at: string;
    };
    DashboardState: {
      /** Format: date-time */
      server_time: string;
      counts: components["schemas"]["StatusCounts"];
      projects: components["schemas"]["StateProject"][];
      agents: components["schemas"]["DashboardAgent"][];
      tasks: components["schemas"]["Task"][];
      events: components["schemas"]["DashboardEvent"][];
      ready_count: number;
      total_tasks: number;
      displayed_tasks: number;
      scope_project: string;
      scope_total_tasks: number;
    };
    DependencyProgress: {
      done: number;
      total: number;
    };
    Detail: {
      detail: string;
    };
    Document: {
      readonly id: number;
      readonly project: string;
      project_name: string;
      title: string;
      filename: string;
      description: string;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
      updated_by: string;
      readonly current: components["schemas"]["DocumentVersion"];
    };
    DocumentDetail: {
      readonly id: number;
      readonly project: string;
      project_name: string;
      title: string;
      filename: string;
      description: string;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
      updated_by: string;
      readonly current: components["schemas"]["DocumentVersion"];
      versions: components["schemas"]["DocumentVersion"][];
    };
    /** @description The new file: an upload (multipart) or text written directly (JSON). */
    DocumentInputRequest: {
      /** Format: binary */
      file?: string;
      text?: string;
      project: string;
      title?: string;
      description?: string;
      filename?: string;
    };
    DocumentPage: {
      count: number;
      items: components["schemas"]["Document"][];
    };
    DocumentStorage: {
      available: boolean;
      detail: string;
      max_bytes: number;
    };
    DocumentText: {
      id: number;
      title: string;
      filename: string;
      version: number;
      text: string;
      length: number;
      next_offset: number | null;
    };
    DocumentVersion: {
      readonly number: number;
      readonly content_type: string;
      readonly size: number;
      readonly sha256: string;
      /** Format: date-time */
      readonly created_at: string;
      readonly created_by: string;
    };
    /**
     * @description * `created` - Created
     *     * `claimed` - Claimed
     *     * `heartbeat` - Heartbeat
     *     * `status_changed` - Status changed
     *     * `released` - Released
     *     * `note` - Note
     *     * `execution.launched` - Execution launched
     *     * `execution.linked` - Execution session linked
     *     * `execution.done` - Execution outcome
     *     * `handoff.auto_answer` - Hand-off auto-answer
     * @enum {string}
     */
    EventTypeEnum:
      | "created"
      | "claimed"
      | "heartbeat"
      | "status_changed"
      | "released"
      | "note"
      | "execution.launched"
      | "execution.linked"
      | "execution.done"
      | "handoff.auto_answer";
    /**
     * @description * `off` - Off
     *     * `semi_auto` - Semi-automatic
     * @enum {string}
     */
    HandoffModeEnum: "off" | "semi_auto";
    HeartbeatResult: {
      ok: boolean;
      /** Format: date-time */
      heartbeat_at: string;
    };
    Invite: {
      id: number;
      role: components["schemas"]["AccountRoleEnum"];
      token_prefix: string;
      note: string;
      readonly status: string;
      readonly created_by: string | null;
      /** Format: date-time */
      created_at: string;
      /** Format: date-time */
      expires_at: string;
      /** Format: date-time */
      used_at: string | null;
      readonly used_by: string | null;
      /** Format: date-time */
      revoked_at: string | null;
    };
    InviteInputRequest: {
      /** @default member */
      role: components["schemas"]["AccountRoleEnum"];
      /** @default 72 */
      expires_in_hours: number;
      /** @default  */
      note: string;
    };
    InvitePreview: {
      role: components["schemas"]["AccountRoleEnum"];
      /** Format: date-time */
      expires_at: string;
    };
    InviteTokenInputRequest: {
      token: string;
    };
    IssuedToken: {
      id: number;
      name: string;
      key_prefix: string;
      username: string;
      /** Format: date-time */
      created_at: string;
      /** Format: date-time */
      last_used_at: string | null;
      /** Format: date-time */
      revoked_at: string | null;
      readonly current: boolean;
      /** @description Shown once; send as `Authorization: Token <key>`. */
      token: string;
      user: components["schemas"]["Me"];
    };
    JobReportRequest: {
      token: string;
      status: components["schemas"]["PlanningJobReportStatusEnum"];
      /** @default  */
      summary: string;
    };
    LaunchRequest: {
      worker: string;
      directory?: string;
      client_request_id?: string;
    };
    LoginError: {
      detail: string;
    };
    LoginRequest: {
      username: string;
      password: string;
    };
    Me: {
      id: number;
      username: string;
      /** Format: email */
      email: string;
      role: components["schemas"]["AccountRoleEnum"];
      is_superuser: boolean;
    };
    Meta: {
      demo: boolean;
      admin_url: string | null;
    };
    ModelChoiceRequest: {
      providerID: string;
      modelID: string;
    };
    NoteRequest: {
      message: string;
    };
    Ok: {
      ok: boolean;
    };
    /**
     * @description * `settings` - settings
     *     * `card` - card
     *     * `enqueue` - enqueue
     *     * `run` - run
     *     * `play` - play
     *     * `pause` - pause
     *     * `stop` - stop
     *     * `reorder` - reorder
     *     * `remove` - remove
     *     * `reset` - reset
     *     * `archive` - archive
     *     * `pipe_create` - pipe_create
     *     * `pipe_approve` - pipe_approve
     *     * `pipe_stop` - pipe_stop
     *     * `pipe_edit` - pipe_edit
     *     * `pipe_remove` - pipe_remove
     * @enum {string}
     */
    OperationEnum:
      | "settings"
      | "card"
      | "enqueue"
      | "run"
      | "play"
      | "pause"
      | "stop"
      | "reorder"
      | "remove"
      | "reset"
      | "archive"
      | "pipe_create"
      | "pipe_approve"
      | "pipe_stop"
      | "pipe_edit"
      | "pipe_remove";
    OwnPasswordInputRequest: {
      current_password: string;
      new_password: string;
    };
    PaginatedTaskList: {
      count: number;
      items: components["schemas"]["Task"][];
    };
    /**
     * @description * `provider` - Server-side provider call
     *     * `worker` - Bridge worker session
     * @enum {string}
     */
    ParticipantInputKindEnum: "provider" | "worker";
    ParticipantInputRequest: {
      role: string;
      promptTemplate?: string;
      persona?: string;
      kind?: components["schemas"]["ParticipantInputKindEnum"];
      model?: components["schemas"]["ChatModelChoiceRequest"];
      worker?: string;
      agent?: string;
      canAct?: boolean;
      isMuted?: boolean;
      position?: number;
    };
    PasswordInputRequest: {
      password: string;
    };
    PatchedDocumentEditRequest: {
      title?: string;
      description?: string;
    };
    PatchedParticipantPatchInputRequest: {
      role?: string;
      promptTemplate?: string;
      persona?: string;
      model?: components["schemas"]["ChatModelChoiceRequest"];
      agent?: string;
      canAct?: boolean;
      isMuted?: boolean;
      position?: number;
    };
    PatchedRoomPatchInputRequest: {
      name?: string;
      topic?: string;
      status?: components["schemas"]["RoomPatchInputStatusEnum"];
      roundsPerTurn?: number;
    };
    PatchedTaskRequest: {
      title?: string;
      description?: string;
      project?: string;
      priority?: number;
      depends_on?: number[];
      handoff_mode?: components["schemas"]["HandoffModeEnum"];
    };
    PatchedUserUpdateRequest: {
      role?: components["schemas"]["AccountRoleEnum"];
      is_active?: boolean;
    };
    PendingInteractionCard: {
      /** @description Request ID; send it back as payload.requestID. */
      id: string;
      kind: components["schemas"]["PendingInteractionCardKindEnum"];
      /**
       * @description Hand-off classification (#431); only approve_deny can be auto-answered.
       *
       *     * `approve_deny` - approve_deny
       *     * `multiple_choice` - multiple_choice
       *     * `free_text` - free_text
       *     * `unknown` - unknown
       */
      promptType: components["schemas"]["PromptTypeEnum"];
      worker: string;
      sessionID: string | null;
      sessionTitle: string | null;
      lastSeenAt: string | null;
      replyDispatched: boolean;
      replyCommandId: string | null;
      type: string | null;
      title: string | null;
      description: string | null;
      patterns: string[];
      questions: unknown[];
    };
    /**
     * @description * `permission` - permission
     *     * `question` - question
     * @enum {string}
     */
    PendingInteractionCardKindEnum: "permission" | "question";
    PendingInteractionPage: {
      count: number;
      items: components["schemas"]["PendingInteractionCard"][];
    };
    PipeEditInputRequest: {
      pipe_id: number;
      title?: string;
      description?: string;
      on_failure?: components["schemas"]["PipeFailureEnum"];
      max_retries?: number;
      stages?: components["schemas"]["PipeStageEditInputRequest"][];
    };
    /**
     * @description * `stop` - Stop and ask a human
     *     * `loop` - Loop back and retry
     * @enum {string}
     */
    PipeFailureEnum: "stop" | "loop";
    PipeInputRequest: {
      title: string;
      /** @default  */
      description: string;
      /** @default stop */
      on_failure: components["schemas"]["PipeFailureEnum"];
      /** @default 1 */
      max_retries: number;
      /** @default false */
      play: boolean;
      stages: components["schemas"]["PipeStageInputRequest"][];
    };
    PipeStageEditInputRequest: {
      id?: number;
      name?: string;
      role?: components["schemas"]["PipeStageRoleEnum"];
      instructions?: string;
      worker?: string;
      agent?: string;
      model?: components["schemas"]["ModelChoiceRequest"] | null;
      directory?: string;
      requires_approval?: boolean;
    };
    PipeStageInputRequest: {
      name: string;
      /** @default custom */
      role: components["schemas"]["PipeStageRoleEnum"];
      /** @default  */
      instructions: string;
      /** @default  */
      worker: string;
      /** @default  */
      agent: string;
      model?: components["schemas"]["ModelChoiceRequest"] | null;
      /** @default  */
      directory: string;
      /** @default false */
      requires_approval: boolean;
      card_id?: number;
    };
    /**
     * @description * `plan` - Plan
     *     * `execute` - Execute
     *     * `test` - Test
     *     * `custom` - Custom
     * @enum {string}
     */
    PipeStageRoleEnum: "plan" | "execute" | "test" | "custom";
    PlanSettingsRequest: {
      worker: string;
      directory: string;
      model: components["schemas"]["ModelChoiceRequest"] | null;
      /** @default  */
      agent: string;
      context: string;
      instructions: string;
      /** @default off */
      handoff_mode: components["schemas"]["HandoffModeEnum"];
      templates: components["schemas"]["PromptTemplateRequest"][];
      columns: string[];
    };
    /**
     * @description * `heartbeat` - heartbeat
     *     * `done` - done
     *     * `blocked` - blocked
     *     * `review` - review
     * @enum {string}
     */
    PlanningJobReportStatusEnum: "heartbeat" | "done" | "blocked" | "review";
    PlanningMutationRequest: {
      revision: number;
      operation: components["schemas"]["OperationEnum"];
      settings?: components["schemas"]["PlanSettingsRequest"];
      card?: components["schemas"]["CardInputRequest"];
      card_id?: number;
      job_id?: number;
      job_ids?: number[];
      instructions?: string;
      template?: string;
      pipe?: components["schemas"]["PipeInputRequest"];
      pipe_id?: number;
      pipe_edit?: components["schemas"]["PipeEditInputRequest"];
    };
    PostMessageInputRequest: {
      text: string;
      rounds?: number;
    };
    ProjectCreated: {
      slug: string;
      name: string;
      kind: string;
      repo_url: string;
      docs_path: string;
      active_count: number;
    };
    /**
     * @description * `code` - Code
     *     * `design` - Design
     *     * `content` - Content
     *     * `other` - Other
     * @enum {string}
     */
    ProjectInputKindEnum: "code" | "design" | "content" | "other";
    ProjectInputRequest: {
      slug: string;
      name: string;
      /** @default code */
      kind: components["schemas"]["ProjectInputKindEnum"];
      repo_url?: string;
      /** @default  */
      docs_path: string;
    };
    ProjectOverview: {
      project: string;
      name: string;
      kind: string;
      repo_url: string;
      docs_path: string;
      counts: {
        [key: string]: number;
      };
      in_progress: unknown[];
      blocked: unknown[];
      ready_count: number;
      waiting: components["schemas"]["Task"][];
    };
    PromptTemplateRequest: {
      name: string;
      text: string;
    };
    /**
     * @description * `approve_deny` - approve_deny
     *     * `multiple_choice` - multiple_choice
     *     * `free_text` - free_text
     *     * `unknown` - unknown
     * @enum {string}
     */
    PromptTypeEnum:
      "approve_deny" | "multiple_choice" | "free_text" | "unknown";
    RealtimeTicket: {
      ticket: string;
      expires_in: number;
      subprotocols: string[];
    };
    ReleaseRequest: {
      reason?: string;
    };
    ResolveRequest: {
      status: components["schemas"]["CommandResolutionEnum"];
      result?: unknown;
      error?: string;
    };
    RoomInputRequest: {
      project: string;
      name: string;
      topic?: string;
      roundsPerTurn?: number;
    };
    /**
     * @description * `open` - Open
     *     * `closed` - Closed
     * @enum {string}
     */
    RoomPatchInputStatusEnum: "open" | "closed";
    SessionInputRequest: {
      /** @default false */
      text_only: boolean;
    };
    SessionOutput: {
      /** Format: uuid */
      id: string;
      tool_token: string;
      /** Format: date-time */
      expires_at: string;
    };
    SessionPage: {
      count: number;
      items: unknown[];
    };
    SessionPin: {
      worker: string;
      sessionID: string;
      title: string;
      /** Format: date-time */
      pinned_at: string;
    };
    SessionPinInput: {
      worker: string;
      sessionID: string;
      pinned: boolean;
    };
    SessionPinInputRequest: {
      worker: string;
      sessionID: string;
      pinned: boolean;
    };
    SessionPinList: {
      items: components["schemas"]["SessionPin"][];
    };
    SpeechInputRequest: {
      text: string;
    };
    StateProject: {
      slug: string;
      name: string;
      kind: string;
      docs_path: string;
      counts: components["schemas"]["StatusCounts"];
      ready_count: number;
    };
    StatusCounts: {
      pending: number;
      in_progress: number;
      blocked: number;
      review: number;
      done: number;
      cancelled: number;
      removed: number;
    };
    StatusUpdateRequest: {
      /**
       * @description removed (any unfinished task) and pending (reopen a removed task) are operator-only and release the claim.
       *
       *     * `in_progress` - in_progress
       *     * `blocked` - blocked
       *     * `review` - review
       *     * `done` - done
       *     * `cancelled` - cancelled
       *     * `removed` - removed
       *     * `pending` - pending
       */
      status: components["schemas"]["StatusUpdateStatusEnum"];
      reason?: string;
      result_summary?: string;
    };
    /**
     * @description * `in_progress` - in_progress
     *     * `blocked` - blocked
     *     * `review` - review
     *     * `done` - done
     *     * `cancelled` - cancelled
     *     * `removed` - removed
     *     * `pending` - pending
     * @enum {string}
     */
    StatusUpdateStatusEnum:
      | "in_progress"
      | "blocked"
      | "review"
      | "done"
      | "cancelled"
      | "removed"
      | "pending";
    Task: {
      readonly id: number;
      title: string;
      description: string;
      project: string;
      readonly status: components["schemas"]["TaskStatusEnum"];
      priority: number;
      readonly claimed_by: string | null;
      /** Format: date-time */
      readonly claimed_at: string | null;
      /** Format: date-time */
      readonly heartbeat_at: string | null;
      depends_on: number[];
      readonly blocked_reason: string;
      readonly result_summary: string;
      handoff_mode: components["schemas"]["HandoffModeEnum"];
      readonly is_ready: boolean;
      readonly dependency_progress: components["schemas"]["DependencyProgress"];
      readonly created_by: string | null;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    /** @description Task detail as returned by retrieve, including execution attempts (#13). */
    TaskDetailResponse: {
      readonly id: number;
      title: string;
      description: string;
      project: string;
      readonly status: components["schemas"]["TaskStatusEnum"];
      priority: number;
      readonly claimed_by: string | null;
      /** Format: date-time */
      readonly claimed_at: string | null;
      /** Format: date-time */
      readonly heartbeat_at: string | null;
      depends_on: number[];
      readonly blocked_reason: string;
      readonly result_summary: string;
      handoff_mode: components["schemas"]["HandoffModeEnum"];
      readonly is_ready: boolean;
      readonly dependency_progress: components["schemas"]["DependencyProgress"];
      readonly created_by: string | null;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
      readonly recent_events: components["schemas"]["TaskEvent"][];
      readonly dependencies: components["schemas"]["Task"][];
      readonly attempts: unknown[];
    };
    TaskEvent: {
      readonly id: number;
      event_type: components["schemas"]["EventTypeEnum"];
      readonly agent: string;
      message: string;
      /** Format: date-time */
      readonly created_at: string;
    };
    TaskEventPage: {
      items: components["schemas"]["TaskEvent"][];
      next_before: number | null;
    };
    TaskLaunch: {
      attempt: unknown;
      createCommand: unknown;
    };
    TaskRequest: {
      title: string;
      description?: string;
      project: string;
      priority?: number;
      depends_on?: number[];
      handoff_mode?: components["schemas"]["HandoffModeEnum"];
    };
    /**
     * @description * `pending` - Pending
     *     * `in_progress` - In progress
     *     * `blocked` - Blocked
     *     * `review` - Review
     *     * `done` - Done
     *     * `cancelled` - Cancelled
     *     * `removed` - Removed
     * @enum {string}
     */
    TaskStatusEnum:
      | "pending"
      | "in_progress"
      | "blocked"
      | "review"
      | "done"
      | "cancelled"
      | "removed";
    Token: {
      id: number;
      name: string;
      key_prefix: string;
      username: string;
      /** Format: date-time */
      created_at: string;
      /** Format: date-time */
      last_used_at: string | null;
      /** Format: date-time */
      revoked_at: string | null;
      readonly current: boolean;
    };
    TokenRequestRequest: {
      username: string;
      password: string;
      /** @description Device label, e.g. 'Ana's iPhone'. */
      name: string;
    };
    ToolEvent: {
      tool: string;
      is_error: boolean;
    };
    TranscriptionInputRequest: {
      /**
       * Format: binary
       * @description Mono 24 kHz PCM16 WAV audio within the configured size and duration safety ceiling
       */
      file: string;
    };
    TranscriptionOutput: {
      text: string;
    };
    User: {
      id: number;
      username: string;
      /** Format: email */
      email: string;
      readonly role: string;
      is_active: boolean;
      is_superuser: boolean;
      /** Format: date-time */
      last_login: string | null;
      /** Format: date-time */
      date_joined: string;
    };
    /** @description The new file: an upload (multipart) or text written directly (JSON). */
    VersionInputRequest: {
      /** Format: binary */
      file?: string;
      text?: string;
      /** @description The version you edited. Refused with 409 if a newer one exists. */
      base_version?: number;
    };
    VoiceStatusOutput: {
      provider: string;
      configured: boolean;
      policy_version: string;
      speech_configured: boolean;
      speech_provider: string;
      transcription_configured: boolean;
      tts_configured: boolean;
      limits: components["schemas"]["ConversationLimitsOutput"];
    };
    WorkerCommandPage: {
      count: number;
      items: unknown[];
    };
    WorkerPage: {
      count: number;
      items: unknown[];
    };
    WorkerSessionPage: {
      count: number;
      items: unknown[];
    };
    WorkspaceAgent: {
      name: string;
      is_active: boolean;
      /** Format: date-time */
      last_seen: string | null;
      assignments: components["schemas"]["Assignment"][];
    };
    WorkspaceFilterError: {
      detail: {
        [key: string]: string;
      };
    };
    WorkspaceProject: {
      slug: string;
      name: string;
      kind: string;
      docs_path: string;
      active_count: number;
    };
    WorkspaceState: {
      /** Format: date-time */
      server_time: string;
      counts: components["schemas"]["StatusCounts"];
      total: number;
      ready_count: number;
      projects: components["schemas"]["WorkspaceProject"][];
      agents: components["schemas"]["WorkspaceAgent"][];
      events: components["schemas"]["DashboardEvent"][];
    };
  };
  responses: never;
  parameters: never;
  requestBodies: never;
  headers: never;
  pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
  agents_list: {
    parameters: {
      query?: {
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["AgentCardPage"];
        };
      };
    };
  };
  agents_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["AgentRegistrationRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["AgentRegistrationRequest"];
        "multipart/form-data": components["schemas"]["AgentRegistrationRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["AgentCredentials"];
        };
      };
    };
  };
  attempts_link_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["AttemptLinkRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["AttemptLinkRequest"];
        "multipart/form-data": components["schemas"]["AttemptLinkRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  auth_csrf: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["CsrfToken"];
        };
      };
    };
  };
  auth_login: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["LoginRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["LoginRequest"];
        "multipart/form-data": components["schemas"]["LoginRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Me"];
        };
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      403: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      429: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  auth_logout: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  auth_me: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Me"];
        };
      };
    };
  };
  auth_change_password: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["OwnPasswordInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["OwnPasswordInputRequest"];
        "multipart/form-data": components["schemas"]["OwnPasswordInputRequest"];
      };
    };
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  auth_tokens_list: {
    parameters: {
      query?: {
        /** @description Owners only: include every user's tokens */
        all?: boolean;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Token"][];
        };
      };
    };
  };
  auth_tokens_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["TokenRequestRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["TokenRequestRequest"];
        "multipart/form-data": components["schemas"]["TokenRequestRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["IssuedToken"];
        };
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      429: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  auth_tokens_revoke: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Token"];
        };
      };
      404: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  chat_models_list: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_rooms_list: {
    parameters: {
      query?: {
        /** @description Registered project slug. */
        project?: string;
        /** @description open or closed. */
        status?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_rooms_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["RoomInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["RoomInputRequest"];
        "multipart/form-data": components["schemas"]["RoomInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_room_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_room_close: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  chat_room_update: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["PatchedRoomPatchInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PatchedRoomPatchInputRequest"];
        "multipart/form-data": components["schemas"]["PatchedRoomPatchInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_room_advance: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["AdvanceInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["AdvanceInputRequest"];
        "multipart/form-data": components["schemas"]["AdvanceInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_messages_list: {
    parameters: {
      query?: {
        /** @description Exclusive newer-page cursor. */
        after?: number;
        /** @description Exclusive older-page cursor. */
        before?: number;
        /** @description Newest page, oldest-first. */
        latest?: boolean;
        /** @description Page size, capped. */
        limit?: number;
      };
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_messages_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["PostMessageInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PostMessageInputRequest"];
        "multipart/form-data": components["schemas"]["PostMessageInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_participant_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["ParticipantInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ParticipantInputRequest"];
        "multipart/form-data": components["schemas"]["ParticipantInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_participant_delete: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
        participant_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  chat_participant_update: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
        participant_id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["PatchedParticipantPatchInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PatchedParticipantPatchInputRequest"];
        "multipart/form-data": components["schemas"]["PatchedParticipantPatchInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  chat_prompt_runs_list: {
    parameters: {
      query?: {
        /** @description Exclusive older audit ID. */
        before?: number;
        /** @description Participant ID filter. */
        participant?: number;
      };
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  commands_list: {
    parameters: {
      query?: {
        /** @description Command action. */
        action?: string;
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
        /** @description Command status. */
        status?: string;
        /** @description Worker name. */
        worker?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["WorkerCommandPage"];
        };
      };
    };
  };
  commands_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["CommandRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["CommandRequest"];
        "multipart/form-data": components["schemas"]["CommandRequest"];
      };
    };
    responses: {
      202: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  commands_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  commands_resolve_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["ResolveRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ResolveRequest"];
        "multipart/form-data": components["schemas"]["ResolveRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  dashboard_state: {
    parameters: {
      query?: {
        /** @description Scope tasks and events to a slug. */
        project?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DashboardState"];
        };
      };
    };
  };
  dashboard_workspace: {
    parameters: {
      query?: {
        /** @description Agent name, or __unclaimed__. */
        claimed_by?: string;
        /** @description Sort field, optionally prefixed with '-'. */
        ordering?:
          | "-claimed_by"
          | "-priority"
          | "-project"
          | "-status"
          | "-title"
          | "-updated_at"
          | "claimed_by"
          | "priority"
          | "project"
          | "status"
          | "title"
          | "updated_at";
        /** @description Project slug. */
        project?: string;
        /** @description Search title/description, or #id. */
        q?: string;
        /** @description true for ready tasks, false for not-ready tasks. */
        ready?: "false" | "true";
        /** @description Task status. */
        status?:
          | "blocked"
          | "cancelled"
          | "done"
          | "in_progress"
          | "pending"
          | "review";
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["WorkspaceState"];
        };
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["WorkspaceFilterError"];
        };
      };
    };
  };
  documents_list: {
    parameters: {
      query?: {
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
        /** @description Project slug. */
        project?: string;
        /** @description Search titles, file names and descriptions. */
        q?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentPage"];
        };
      };
    };
  };
  documents_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "multipart/form-data": components["schemas"]["DocumentInputRequest"];
        "application/json": components["schemas"]["DocumentInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentDetail"];
        };
      };
    };
  };
  documents_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentDetail"];
        };
      };
    };
  };
  documents_archive: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  documents_update: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["PatchedDocumentEditRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PatchedDocumentEditRequest"];
        "multipart/form-data": components["schemas"]["PatchedDocumentEditRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentDetail"];
        };
      };
    };
  };
  documents_file: {
    parameters: {
      query?: {
        /** @description Version number (default: the newest). */
        version?: number;
      };
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/octet-stream": string;
        };
      };
    };
  };
  documents_text: {
    parameters: {
      query?: {
        /** @description Characters to return, up to 200000. */
        limit?: number;
        /** @description First character to return. */
        offset?: number;
        /** @description Version number (default: the newest). */
        version?: number;
      };
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentText"];
        };
      };
    };
  };
  documents_add_version: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "multipart/form-data": components["schemas"]["VersionInputRequest"];
        "application/json": components["schemas"]["VersionInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentDetail"];
        };
      };
    };
  };
  documents_storage: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["DocumentStorage"];
        };
      };
    };
  };
  interactions_list: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["PendingInteractionPage"];
        };
      };
    };
  };
  invites_list: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Invite"][];
        };
      };
    };
  };
  invites_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["InviteInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["InviteInputRequest"];
        "multipart/form-data": components["schemas"]["InviteInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["CreatedInvite"];
        };
      };
    };
  };
  invites_revoke: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Invite"];
        };
      };
    };
  };
  invites_accept: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["AcceptInviteInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["AcceptInviteInputRequest"];
        "multipart/form-data": components["schemas"]["AcceptInviteInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Me"];
        };
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      409: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      410: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  invites_check: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["InviteTokenInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["InviteTokenInputRequest"];
        "multipart/form-data": components["schemas"]["InviteTokenInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["InvitePreview"];
        };
      };
      410: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  meta: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Meta"];
        };
      };
    };
  };
  overview_list: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["ProjectOverview"][];
        };
      };
    };
  };
  planning_jobs_report_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["JobReportRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["JobReportRequest"];
        "multipart/form-data": components["schemas"]["JobReportRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  projects_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["ProjectInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ProjectInputRequest"];
        "multipart/form-data": components["schemas"]["ProjectInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["ProjectCreated"];
        };
      };
    };
  };
  project_pipes_list: {
    parameters: {
      query?: {
        /** @description Pipes to return, 1–100 (newest first). */
        limit?: number;
        /** @description Pipes to skip. */
        offset?: number;
      };
      header?: never;
      path: {
        slug: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  project_pipe_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        pipe_id: number;
        slug: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  projects_planning_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        slug: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  projects_planning_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        slug: string;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["PlanningMutationRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PlanningMutationRequest"];
        "multipart/form-data": components["schemas"]["PlanningMutationRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  realtime_ticket: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["RealtimeTicket"];
        };
      };
    };
  };
  session_pins_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["SessionPinList"];
        };
      };
    };
  };
  session_pins_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["SessionPinInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["SessionPinInputRequest"];
        "multipart/form-data": components["schemas"]["SessionPinInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["SessionPinInput"];
        };
      };
    };
  };
  sessions_retrieve: {
    parameters: {
      query?: {
        /** @description Only sessions in this worker directory. */
        directory?: string;
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
        /** @description recent for most recently updated first. */
        ordering?: "recent";
        /** @description Only sessions linked to this project id. */
        project?: string;
        /** @description Only sessions with this status. */
        status?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["SessionPage"];
        };
      };
    };
  };
  tasks_list: {
    parameters: {
      query?: {
        /** @description Agent name, or __unclaimed__. */
        claimed_by?: string;
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
        /** @description Sort field, optionally prefixed with '-'. */
        ordering?:
          | "-claimed_by"
          | "-priority"
          | "-project"
          | "-status"
          | "-title"
          | "-updated_at"
          | "claimed_by"
          | "priority"
          | "project"
          | "status"
          | "title"
          | "updated_at";
        /** @description Project slug. */
        project?: string;
        /** @description Search title/description, or #id. */
        q?: string;
        /** @description true for ready tasks, false for not-ready tasks. */
        ready?: "false" | "true";
        /** @description Task status. */
        status?:
          | "blocked"
          | "cancelled"
          | "done"
          | "in_progress"
          | "pending"
          | "review";
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["PaginatedTaskList"];
        };
      };
    };
  };
  tasks_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["TaskRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["TaskRequest"];
        "multipart/form-data": components["schemas"]["TaskRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
    };
  };
  tasks_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["TaskDetailResponse"];
        };
      };
    };
  };
  tasks_partial_update: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["PatchedTaskRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PatchedTaskRequest"];
        "multipart/form-data": components["schemas"]["PatchedTaskRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
    };
  };
  tasks_claim_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
    };
  };
  tasks_events_retrieve: {
    parameters: {
      query?: {
        /** @description Return events older than this event ID. */
        before?: number;
      };
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["TaskEventPage"];
        };
      };
    };
  };
  tasks_heartbeat_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["HeartbeatResult"];
        };
      };
    };
  };
  tasks_launch_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["LaunchRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["LaunchRequest"];
        "multipart/form-data": components["schemas"]["LaunchRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["TaskLaunch"];
        };
      };
      202: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["TaskLaunch"];
        };
      };
    };
  };
  tasks_notes_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["NoteRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["NoteRequest"];
        "multipart/form-data": components["schemas"]["NoteRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Ok"];
        };
      };
    };
  };
  tasks_release_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["ReleaseRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ReleaseRequest"];
        "multipart/form-data": components["schemas"]["ReleaseRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
    };
  };
  tasks_status_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["StatusUpdateRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["StatusUpdateRequest"];
        "multipart/form-data": components["schemas"]["StatusUpdateRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
    };
  };
  tasks_next_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["ClaimNextRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ClaimNextRequest"];
        "multipart/form-data": components["schemas"]["ClaimNextRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Task"];
        };
      };
      404: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["Detail"];
        };
      };
    };
  };
  users_list: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["User"][];
        };
      };
    };
  };
  users_update: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["PatchedUserUpdateRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PatchedUserUpdateRequest"];
        "multipart/form-data": components["schemas"]["PatchedUserUpdateRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["User"];
        };
      };
      404: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      409: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  users_set_password: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["PasswordInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["PasswordInputRequest"];
        "multipart/form-data": components["schemas"]["PasswordInputRequest"];
      };
    };
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      400: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
      404: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["LoginError"];
        };
      };
    };
  };
  voice_chat_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["ChatInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["ChatInputRequest"];
        "multipart/form-data": components["schemas"]["ChatInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["ChatOutput"];
        };
      };
    };
  };
  voice_sessions_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": components["schemas"]["SessionInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["SessionInputRequest"];
        "multipart/form-data": components["schemas"]["SessionInputRequest"];
      };
    };
    responses: {
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["SessionOutput"];
        };
      };
    };
  };
  voice_sessions_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  voice_sessions_destroy: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        id: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description No response body */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  voice_speech_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "application/json": components["schemas"]["SpeechInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["SpeechInputRequest"];
        "multipart/form-data": components["schemas"]["SpeechInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "audio/mpeg": string;
        };
      };
    };
  };
  voice_status_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["VoiceStatusOutput"];
        };
      };
    };
  };
  voice_tools_create: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        operation:
          | "add_task_note"
          | "approve_pipe"
          | "claim_task"
          | "create_pipe"
          | "create_task"
          | "get_project"
          | "get_queue"
          | "get_task"
          | "launch_task"
          | "list_projects"
          | "list_tasks"
          | "pause_queue"
          | "play_queue"
          | "remove_queued_job"
          | "retarget_queued_job"
          | "stop_pipe"
          | "stop_queue"
          | "update_task"
          | "update_task_status";
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json":
          | {
              conversation_id: string;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug; omit for all projects. */
              project?: string;
              /**
               * @description Status filter; omit for all statuses.
               * @enum {string}
               */
              status?:
                | "pending"
                | "in_progress"
                | "blocked"
                | "review"
                | "done"
                | "cancelled"
                | "removed";
              /** @description Search task titles/descriptions or numeric task ID. */
              q?: string;
              /** @description Page size between1 and20; default10. */
              limit?: number;
              /** @description Pagination offset, default0. */
              offset?: number;
            }
          | {
              conversation_id: string;
              /** @description Existing task ID. */
              id: number;
            }
          | {
              conversation_id: string;
              /** @description Exact registered project slug. */
              project: string;
              /** @description Concise action-oriented task title, max300 characters. */
              title: string;
              /** @description Objective, context, outcome and acceptance criteria. */
              description?: string;
              /** @description Smaller means earlier; default100. */
              priority?: number;
              /** @description Verified prerequisite task IDs; omit if none. */
              depends_on?: number[];
            }
          | {
              conversation_id: string;
              /** @description Existing task ID. */
              id: number;
              /**
               * @description Requested lifecycle status.
               * @enum {string}
               */
              status:
                "in_progress" | "blocked" | "review" | "done" | "cancelled";
              /** @description Reason, required when blocked. */
              reason?: string;
              /** @description Concrete outcome or user confirmation; required for done/review. */
              result_summary?: string;
            }
          | {
              conversation_id: string;
              /** @description Existing task ID. */
              id: number;
              /** @description Note to add. */
              message: string;
            }
          | {
              conversation_id: string;
              /** @description Existing task ID. */
              id: number;
              /** @description New title, max300 characters. */
              title?: string;
              /** @description New description, max50000 characters; empty clears it. */
              description?: string;
              /** @description New priority; smaller means earlier; zero is valid. */
              priority?: number;
            }
          | {
              conversation_id: string;
              /** @description Existing task ID. */
              id: number;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
            }
          | {
              conversation_id: string;
              /** @description Existing pending task ID; omit when creating a new task. */
              id?: number;
              /** @description Project slug for a new task; omit with id. */
              project?: string;
              /** @description New task title, max300 characters; omit with id. */
              title?: string;
              /** @description New task objective and acceptance criteria. */
              description?: string;
              /** @description New task priority; smaller means earlier. */
              priority?: number;
              /** @description Verified prerequisite task IDs for a new task; omit if none. */
              depends_on?: number[];
              /** @description Worker name, only when the user names one. */
              worker?: string;
              /** @description provider/model from get_queue, only when the user asks. */
              model?: string;
              /** @description Play the queue after queueing; default true. */
              start?: boolean;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
              /** @description Queued job ID from get_queue, not task ID. */
              job_id: number;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
              /** @description Queued job ID from get_queue, not task ID. */
              job_id: number;
              /** @description Registered worker name requested by the user. */
              worker?: string;
              /** @description Exact provider/model from that worker's catalog. */
              model?: string;
              /** @description Agent on the selected worker; empty resets to defaults. */
              agent?: string;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
              /** @description Pipe title, max300 characters. */
              title: string;
              /** @description Shared pipe objective and context. */
              description?: string;
              /** @description Ordered stages, at most10. Each stage becomes one queued task. */
              stages: {
                /** @description Stage name, e.g. Plan. */
                name: string;
                /**
                 * @description Stage role.
                 * @enum {string}
                 */
                role?: "plan" | "execute" | "test" | "custom";
                /** @description Stage-specific instructions. */
                instructions?: string;
                /** @description Registered worker name; omit for default. */
                worker?: string;
                /** @description Exact provider/model from that worker. */
                model?: string;
                /** @description Agent name on that worker. */
                agent?: string;
                /** @description Working directory; omit for project. */
                directory?: string;
                /** @description Pause for human approval after this stage. */
                requires_approval?: boolean;
              }[];
              /**
               * @description Test-stage failure policy: stop for a human or loop back to execute.
               * @enum {string}
               */
              on_failure?: "stop" | "loop";
              /** @description Bounded retry budget 0-5 for loop; default1. */
              max_retries?: number;
              /** @description Play the queue after queueing; default true. */
              play?: boolean;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
              /** @description Pipe ID from get_queue. */
              pipe_id: number;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
              /** @description Pipe ID from get_queue. */
              pipe_id: number;
            }
          | {
              conversation_id: string;
              /** @description Registered project slug. */
              project: string;
            };
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  voice_transcriptions_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        "multipart/form-data": components["schemas"]["TranscriptionInputRequest"];
        "application/x-www-form-urlencoded": components["schemas"]["TranscriptionInputRequest"];
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["TranscriptionOutput"];
        };
      };
    };
  };
  worker_sync_create: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: {
      content: {
        "application/json": {
          [key: string]: unknown;
        };
        "application/x-www-form-urlencoded": {
          [key: string]: unknown;
        };
        "multipart/form-data": {
          [key: string]: unknown;
        };
      };
    };
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  workers_list: {
    parameters: {
      query?: {
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["WorkerPage"];
        };
      };
    };
  };
  workers_retrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  workers_events_retrieve: {
    parameters: {
      query?: {
        /** @description Return events after this cursor. */
        after?: string;
        /** @description Maximum number of events. */
        limit?: number;
      };
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  workers_sessions_list: {
    parameters: {
      query?: {
        /** @description Only sessions in this worker directory. */
        directory?: string;
        /** @description Page size, 1-500 (default 100). */
        limit?: number;
        /** @description Number of items to skip. */
        offset?: number;
        /** @description Only sessions linked to this project id. */
        project?: string;
        /** @description Only sessions with this status. */
        status?: string;
      };
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": components["schemas"]["WorkerSessionPage"];
        };
      };
    };
  };
  workers_sessions_retrieve: {
    parameters: {
      query?: {
        /** @description true for a compact detail. */
        compact?: string;
      };
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
        /** @description Remote session ID */
        sid: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
  workers_sessions_export_retrieve: {
    parameters: {
      query?: {
        /** @description md for Markdown or zip for Markdown plus attachments. */
        kind?: "md" | "zip";
      };
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
        /** @description Remote session ID */
        sid: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "text/markdown": string;
          "application/zip": string;
        };
      };
    };
  };
  workers_sessions_messages_retrieve: {
    parameters: {
      query?: {
        /** @description Return messages after this cursor. */
        after?: string;
        /** @description Return messages before this cursor. */
        before?: string;
        /** @description true for the most recent messages. */
        latest?: "true";
        /** @description Maximum number of messages. */
        limit?: number;
      };
      header?: never;
      path: {
        /** @description Worker name */
        name: string;
        /** @description Remote session ID */
        sid: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          "application/json": {
            [key: string]: unknown;
          };
        };
      };
    };
  };
}
