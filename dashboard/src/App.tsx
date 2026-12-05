import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { fetchOverview, fetchRequestDetail } from "./api";
import type {
  AgentView,
  NotificationView,
  Overview,
  RequestDetail,
  RequestView,
  TaskView,
} from "./types";

type LoadState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; data: Overview }
  | { status: "unauthenticated" }
  | { status: "error"; message: string };

const REFRESH_MS = 30_000;

export function App() {
  const [state, setState] = useState<LoadState>({ status: "idle" });
  const [lastRefresh, setLastRefresh] = useState<string | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const load = useCallback(async () => {
    setState((current) => (current.status === "ready" ? { status: "loading" } : current));
    try {
      const data = await fetchOverview();
      setState({ status: "ready", data });
      setLastRefresh(new Date().toLocaleTimeString());
    } catch (error) {
      if (error instanceof Error && error.message === "NOT_AUTHENTICATED") {
        setState({ status: "unauthenticated" });
        return;
      }
      setState({ status: "error", message: error instanceof Error ? error.message : "Unknown error" });
    }
  }, []);

  useEffect(() => {
    void load();
    timerRef.current = setInterval(() => void load(), REFRESH_MS);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [load]);

  if (state.status === "unauthenticated") {
    return (
      <main className="page">
        <h1>VisaFG Dashboard</h1>
        <section className="card">
          <h2>Sign in required</h2>
          <p>
            You are not signed in. Use the backend owner login to create a session, then open this
            dashboard in the same browser.
          </p>
        </section>
      </main>
    );
  }

  if (state.status === "error") {
    return (
      <main className="page">
        <h1>VisaFG Dashboard</h1>
        <section className="card" role="alert">
          <h2>Could not load status</h2>
          <p>{state.message}</p>
          <button type="button" onClick={() => void load()}>
            Try again
          </button>
        </section>
      </main>
    );
  }

  const data = state.status === "ready" ? state.data : null;
  const loading = state.status === "loading" || state.status === "idle";

  return (
    <main className="page">
      <header className="page-header">
        <h1>VisaFG Dashboard</h1>
        <div className="page-actions">
          {lastRefresh && <span className="muted">Last refresh {lastRefresh}</span>}
          <button type="button" onClick={() => void load()} disabled={loading}>
            {loading ? "Refreshing…" : "Refresh"}
          </button>
        </div>
      </header>

      {data && (
        <>
          <Section title="Requests" subtitle={`${data.requests.count} total`}>
            <RequestSection items={data.requests.items} />
          </Section>

          <Section title="Tasks" subtitle={`${data.tasks.open_count} open`}>
            <TaskTable items={data.tasks.open} />
          </Section>

          <Section title="Agents" subtitle={`${data.agents.count} enrolled`}>
            <AgentTable items={data.agents.items} />
          </Section>

          <Section title="Devices" subtitle={`${data.devices.count} enrolled`}>
            <p className="muted">{data.devices.note}</p>
          </Section>

          <Section
            title="Notifications"
            subtitle={`${data.notifications.unread_count} unread`}
          >
            <NotificationList items={data.notifications.recent} />
          </Section>
        </>
      )}
      {!data && !loading && <p className="muted">Press Refresh to load status.</p>}
    </main>
  );
}

function RequestSection({ items }: { items: RequestView[] }) {
  const [openId, setOpenId] = useState<string | null>(null);
  if (items.length === 0) return <p className="muted">No requests yet.</p>;

  return (
    <>
      <table>
        <thead>
          <tr>
            <th scope="col">Request</th>
            <th scope="col">Center</th>
            <th scope="col">Status</th>
            <th scope="col">Applicants</th>
            <th scope="col">Next action</th>
          </tr>
        </thead>
        <tbody>
          {items.map((request) => (
            <tr key={request.id}>
              <td>
                <button
                  type="button"
                  className="link-button"
                  onClick={() =>
                    setOpenId(openId === request.id ? null : request.id)
                  }
                >
                  {request.label ?? request.short_id}
                </button>
              </td>
              <td>{request.center}</td>
              <td>
                <StatusBadge status={request.status} />
              </td>
              <td>{request.applicant_count}</td>
              <td>{request.next_action ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {openId && <RequestDetailPanel key={openId} requestId={openId} />}
    </>
  );
}

function RequestDetailPanel({ requestId }: { requestId: string }) {
  const [detail, setDetail] = useState<RequestDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRequestDetail(requestId)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Unknown error");
      });
    return () => {
      cancelled = true;
    };
  }, [requestId]);

  if (error) return <p className="muted" role="alert">Could not load detail: {error}</p>;
  if (!detail) return <p className="muted">Loading request detail…</p>;

  return (
    <div className="request-detail">
      <div className="request-detail-head">
        <strong>{detail.request.label ?? detail.request.id.slice(0, 8)}</strong>
        <StatusBadge status={detail.request.status} />
        {detail.request.status_reason && (
          <span className="muted">{detail.request.status_reason}</span>
        )}
      </div>
      <dl className="detail-facts">
        <dt>Applicants</dt>
        <dd>
          {detail.request.applicants.length === 0
            ? "None yet"
            : detail.request.applicants.map((a) => a.person.full_name).join(", ")}
        </dd>
        <dt>Center</dt>
        <dd>{detail.request.center}</dd>
        <dt>Next action</dt>
        <dd>{detail.next_action ?? "—"}</dd>
      </dl>
      {detail.tasks.length > 0 && (
        <>
          <h3>Tasks</h3>
          <TaskTable items={detail.tasks} />
        </>
      )}
      {detail.latest_sightings.length > 0 && (
        <>
          <h3>Latest availability</h3>
          <ul className="sighting-list">
            {detail.latest_sightings.map((sighting) => (
              <li key={sighting.id}>
                {sighting.day} {sighting.at} — {sighting.center} ({sighting.kind})
              </li>
            ))}
          </ul>
        </>
      )}
      {detail.notifications.length > 0 && (
        <>
          <h3>Notifications</h3>
          <NotificationList items={detail.notifications} />
        </>
      )}
    </div>
  );
}

function Section({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <section className="card">
      <div className="card-header">
        <h2>{title}</h2>
        {subtitle && <span className="muted">{subtitle}</span>}
      </div>
      {children}
    </section>
  );
}

function StatusBadge({ status }: { status: string }) {
  return <span className={`badge badge-${status}`}>{status}</span>;
}

function TaskTable({ items }: { items: TaskView[] }) {
  if (items.length === 0) return <p className="muted">No tasks.</p>;
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Task</th>
          <th scope="col">Request</th>
          <th scope="col">State</th>
          <th scope="col">Attempt</th>
          <th scope="col">Last error</th>
        </tr>
      </thead>
      <tbody>
        {items.map((task) => (
          <tr key={task.id}>
            <td>{task.id.slice(0, 8)}</td>
            <td>{task.request_id.slice(0, 8)}</td>
            <td>
              <StatusBadge status={task.state} />
            </td>
            <td>
              {task.attempt}/{task.max_attempts}
            </td>
            <td>{task.last_error_code ?? "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function AgentTable({ items }: { items: AgentView[] }) {
  if (items.length === 0) return <p className="muted">No agents enrolled.</p>;
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Agent</th>
          <th scope="col">Status</th>
          <th scope="col">Last state</th>
          <th scope="col">Last heartbeat</th>
          <th scope="col">Online</th>
        </tr>
      </thead>
      <tbody>
        {items.map((agent) => (
          <tr key={agent.id}>
            <td>{agent.name}</td>
            <td>
              <StatusBadge status={agent.status} />
            </td>
            <td>{agent.last_state ?? "—"}</td>
            <td>{agent.last_heartbeat_at ?? "never"}</td>
            <td>{agent.online ? "yes" : "no"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function NotificationList({ items }: { items: NotificationView[] }) {
  if (items.length === 0) return <p className="muted">No notifications.</p>;
  return (
    <ul className="notification-list">
      {items.map((item) => (
        <li key={item.id}>
          <span className={`badge badge-${item.state}`}>{item.state}</span>
          <span>{item.message}</span>
        </li>
      ))}
    </ul>
  );
}
