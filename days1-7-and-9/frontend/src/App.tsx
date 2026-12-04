import { useEffect, useMemo, useRef, useState } from "react";
import DeviceDialog from "./DeviceDialog";
import LoginPage from "./LoginPage";
import { useAuth } from "./AuthContext";
import { getDeviceAnalytics, getDevices, registerDevice, updateDeviceStatus, type Device, type DeviceAnalytics, type DeviceCreate, type DeviceQuery, type DeviceStatus, type DeviceType } from "./api";

function Dashboard({ username, role, onLogout }: { username: string; role: "admin" | "viewer"; onLogout: () => void }) {
  const mutationController = useRef<AbortController | null>(null);
  const [inventory, setInventory] = useState<Device[]>([]);
  const [devices, setDevices] = useState<Device[]>([]);
  const [inventoryLoading, setInventoryLoading] = useState(true);
  const [devicesLoading, setDevicesLoading] = useState(true);
  const [inventoryError, setInventoryError] = useState<string | null>(null);
  const [devicesError, setDevicesError] = useState<string | null>(null);
  const [filters, setFilters] = useState<DeviceQuery>({ search: "", status: "", device_type: "" });
  const [refreshKey, setRefreshKey] = useState(0);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [statusSaving, setStatusSaving] = useState<string | null>(null);
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);

  useEffect(() => () => {
    const controller = mutationController.current;
    mutationController.current = null;
    controller?.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setAnalyticsLoading(true);
    setAnalyticsError(null);
    getDeviceAnalytics(controller.signal)
      .then(setAnalytics)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setAnalyticsError(cause instanceof Error ? cause.message : "Unable to load device analytics.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setAnalyticsLoading(false);
      });
    return () => controller.abort();
  }, [refreshKey]);

  useEffect(() => {
    const controller = new AbortController();
    setInventoryLoading(true);
    setInventoryError(null);
    getDevices({}, controller.signal)
      .then(setInventory)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setInventoryError(cause instanceof Error ? cause.message : "Unable to load device counts.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setInventoryLoading(false);
      });
    return () => controller.abort();
  }, [refreshKey]);

  useEffect(() => {
    const controller = new AbortController();
    setDevicesLoading(true);
    setDevicesError(null);
    getDevices(filters, controller.signal)
      .then(setDevices)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setDevicesError(cause instanceof Error ? cause.message : "Unable to load devices.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setDevicesLoading(false);
      });
    return () => controller.abort();
  }, [filters, refreshKey]);

  const onlineCount = useMemo(
    () => inventory.filter((device) => device.status === "online").length,
    [inventory],
  );
  const offlineCount = inventory.length - onlineCount;
  const hasFilters = Boolean(filters.search?.trim() || filters.status || filters.device_type);
  const hasError = Boolean(inventoryError || devicesError);

  function updateFilter<Key extends keyof DeviceQuery>(key: Key, value: DeviceQuery[Key]) {
    setSuccessMessage(null);
    setFilters((current) => ({ ...current, [key]: value }));
  }

  async function handleRegister(payload: DeviceCreate) {
    mutationController.current?.abort();
    const controller = new AbortController();
    mutationController.current = controller;
    setSaving(true);
    setFormError(null);
    try {
      const created = await registerDevice(payload, controller.signal);
      setDialogOpen(false);
      setSuccessMessage(`${created.name} was added to the device inventory.`);
      setRefreshKey((current) => current + 1);
    } catch (cause) {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setFormError(cause instanceof Error ? cause.message : "Unable to add the device.");
    } finally {
      if (mutationController.current === controller) {
        mutationController.current = null;
        setSaving(false);
      }
    }
  }

  async function handleStatusChange(device: Device) {
    if (role !== "admin") return;
    mutationController.current?.abort();
    const controller = new AbortController();
    mutationController.current = controller;
    setStatusSaving(device.device_id);
    setFormError(null);
    setSuccessMessage(null);
    try {
      const nextStatus: DeviceStatus = device.status === "online" ? "offline" : "online";
      const updated = await updateDeviceStatus(device.device_id, nextStatus, controller.signal);
      setSuccessMessage(`${updated.name} is now ${updated.status}.`);
      setRefreshKey((current) => current + 1);
    } catch (cause) {
      if (cause instanceof DOMException && cause.name === "AbortError") return;
      setFormError(cause instanceof Error ? cause.message : "Unable to update device status.");
    } finally {
      if (mutationController.current === controller) {
        mutationController.current = null;
        setStatusSaving(null);
      }
    }
  }

  function openDialog() {
    setSuccessMessage(null);
    setFormError(null);
    setDialogOpen(true);
  }

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Main navigation">
        <a className="brand" href="#top" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
          <span>netpulse</span>
        </a>
        <p className="nav-label">MONITORING</p>
        <a className="nav-item active" href="#inventory" aria-current="page">
          <span className="nav-icon" aria-hidden="true">▦</span>Device inventory
        </a>
        <div className="sidebar-footer">
          <span className={`connection-dot${hasError ? " disconnected" : ""}`} aria-hidden="true" />
          <span>API connection</span><strong>{hasError ? "Issue" : "Live"}</strong>
        </div>
      </aside>

      <main id="top" className="main-content">
        <header className="topbar">
          <div className="breadcrumb">NetPulse <span>/</span> Monitoring</div>
          <div className="profile" aria-label={`${role} profile`}>
            <span className="profile-avatar" aria-hidden="true">{username.slice(0, 1).toUpperCase()}</span>
            <span className="profile-name">{username}</span>
            <span className="role-badge">{role}</span>
            <button className="logout-button" type="button" onClick={onLogout}>Log out</button>
          </div>
        </header>

        <section id="inventory" className="page-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">NETWORK OVERVIEW</p>
              <h1>Device inventory</h1>
              <p className="subtitle">Monitor and review devices across your network.</p>
            </div>
            <div className="heading-actions">
              <div className="updated-badge">
                <span className={`connection-dot${hasError ? " disconnected" : ""}`} aria-hidden="true" />
                {hasError ? "API connection issue" : "Live inventory"}
              </div>
              {role === "admin" && (
                <button className="button primary-button add-device-button" type="button" onClick={openDialog}>
                  <span aria-hidden="true">＋</span> Add device
                </button>
              )}
            </div>
          </div>

          {successMessage && (
            <div className="success-banner" role="status"><span aria-hidden="true">✓</span>{successMessage}</div>
          )}
          {(inventoryError || devicesError) && (
            <div className="state-message error-message" role="alert">
              <strong>Couldn’t load the device inventory.</strong>
              <span>{inventoryError || devicesError}</span>
            </div>
          )}

          <section className="summary-grid" aria-label="Device summary">
            <SummaryCard label="Total devices" value={inventoryLoading || inventoryError ? "—" : inventory.length} tone="blue" icon="▤" />
            <SummaryCard label="Online devices" value={inventoryLoading || inventoryError ? "—" : onlineCount} tone="green" icon="⌁" />
            <SummaryCard label="Offline devices" value={inventoryLoading || inventoryError ? "—" : offlineCount} tone="red" icon="⌁" />
          </section>

          <section className="analytics-grid" aria-label="Device and alert analytics">
            <DeviceAnalyticsPanel data={analytics} loading={analyticsLoading} error={analyticsError} />
            <AlertAnalyticsPanel data={analytics} loading={analyticsLoading} error={analyticsError} />
          </section>

          <section className="inventory-panel" aria-labelledby="inventory-title">
            <div className="panel-heading">
              <div>
                <h2 id="inventory-title">All devices</h2>
                <p>Current device status and network details</p>
              </div>
              {!devicesLoading && !devicesError && <span className="record-count">{devices.length} records</span>}
            </div>

            <div className="filter-bar" aria-label="Device search and filters">
              <label className="search-field" htmlFor="device-search">
                <span aria-hidden="true">⌕</span>
                <input
                  id="device-search"
                  type="search"
                  value={filters.search || ""}
                  onChange={(event) => updateFilter("search", event.target.value)}
                  placeholder="Search by device, name, or IP"
                />
              </label>
              <label className="filter-select-label" htmlFor="status-filter">
                <span>Status</span>
                <select
                  id="status-filter"
                  value={filters.status || ""}
                  onChange={(event) => updateFilter("status", event.target.value as DeviceStatus | "")}
                >
                  <option value="">All statuses</option>
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </label>
              <label className="filter-select-label" htmlFor="type-filter">
                <span>Device type</span>
                <select
                  id="type-filter"
                  value={filters.device_type || ""}
                  onChange={(event) => updateFilter("device_type", event.target.value as DeviceType | "")}
                >
                  <option value="">All types</option>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              {hasFilters && (
                <button className="clear-filters" type="button" onClick={() => setFilters({ search: "", status: "", device_type: "" })}>
                  Clear filters
                </button>
              )}
            </div>

            {devicesLoading ? (
              <div className="state-message" role="status">Loading device inventory…</div>
            ) : devicesError ? null : devices.length === 0 ? (
              <div className="state-message empty-message" role="status">
                <span className="empty-icon" aria-hidden="true">▤</span>
                <strong>{hasFilters ? "No devices match these filters" : "No devices registered yet"}</strong>
                <span>{hasFilters ? "Try a different search or clear the filters." : "Devices will appear here when they are added to NetPulse."}</span>
                {hasFilters && <button className="clear-filters" type="button" onClick={() => setFilters({ search: "", status: "", device_type: "" })}>Clear filters</button>}
              </div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead><tr>
                    <th scope="col">Device ID</th><th scope="col">Name</th><th scope="col">Type</th>
                    <th scope="col">IP address</th><th scope="col">Status</th>
                    {role === "admin" && <th scope="col">Actions</th>}
                  </tr></thead>
                  <tbody>{devices.map((device) => (
                    <tr key={device.device_id}>
                      <td className="device-id">{device.device_id}</td>
                      <td className="device-name">{device.name}</td>
                      <td><span className="type-label">{device.device_type}</span></td>
                      <td className="ip-address">{device.ip_address}</td>
                      <td><span className={`status-pill ${device.status}`}><span aria-hidden="true" />{device.status}</span></td>
                      {role === "admin" && (
                        <td><button
                          className="status-action"
                          type="button"
                          disabled={statusSaving === device.device_id}
                          onClick={() => handleStatusChange(device)}
                          aria-label={`Set ${device.name} ${device.status === "online" ? "offline" : "online"}`}
                        >{statusSaving === device.device_id ? "Saving…" : device.status === "online" ? "Set offline" : "Set online"}</button></td>
                      )}
                    </tr>
                  ))}</tbody>
                </table>
              </div>
            )}
          </section>
          <footer className="page-footer">NetPulse Network Monitoring <span>•</span> Inventory syncs from the API</footer>
        </section>
      </main>

      {dialogOpen && (
        <DeviceDialog
          saving={saving}
          error={formError}
          onClose={() => setDialogOpen(false)}
          onSubmit={handleRegister}
        />
      )}
    </div>
  );
}

interface SummaryCardProps { label: string; value: number | string; tone: "blue" | "green" | "red"; icon: string; }

function SummaryCard({ label, value, tone, icon }: SummaryCardProps) {
  return <article className="summary-card">
    <div className={`summary-icon ${tone}`} aria-hidden="true">{icon}</div>
    <p>{label}</p><strong>{value}</strong><span className="card-footnote">Full inventory</span>
  </article>;
}

interface AnalyticsPanelProps {
  data: DeviceAnalytics | null;
  loading: boolean;
  error: string | null;
}

function DeviceAnalyticsPanel({ data, loading, error }: AnalyticsPanelProps) {
  return (
    <section className="analytics-panel" aria-labelledby="device-analytics-title">
      <div className="analytics-panel-heading">
        <div><p className="eyebrow">FLEET HEALTH</p><h2 id="device-analytics-title">Device analytics</h2></div>
        {data && !loading && <span className="record-count">{data.total_devices} devices</span>}
      </div>
      {loading ? <div className="analytics-state" role="status">Loading device analytics…</div> : error ? (
        <div className="analytics-state analytics-error" role="alert">{error}</div>
      ) : !data || data.devices_by_type.length === 0 ? (
        <div className="analytics-state">No device analytics available yet.</div>
      ) : (
        <div className="device-chart" aria-label="Device status by type">
          <div className="chart-legend"><span><i className="legend-online" />Online</span><span><i className="legend-offline" />Offline</span></div>
          {data.devices_by_type.map((row) => {
            const total = row.total_devices || 1;
            const onlineWidth = (row.online_devices / total) * 100;
            const offlineWidth = (row.offline_devices / total) * 100;
            return (
              <div className="device-chart-row" key={row.device_type}>
                <div className="device-chart-label"><span>{row.device_type}</span><strong>{row.total_devices}</strong></div>
                <div className="stacked-bar" role="img" aria-label={`${row.device_type}: ${row.online_devices} online, ${row.offline_devices} offline`}>
                  <span className="bar-online" style={{ width: `${onlineWidth}%` }} />
                  <span className="bar-offline" style={{ width: `${offlineWidth}%` }} />
                </div>
                <div className="chart-counts"><span>{row.online_devices} online</span><span>{row.offline_devices} offline</span></div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

function AlertAnalyticsPanel({ data, loading, error }: AnalyticsPanelProps) {
  return (
    <section className="analytics-panel alert-analytics-panel" aria-labelledby="alert-analytics-title">
      <div className="analytics-panel-heading">
        <div><p className="eyebrow">EVENT INSIGHTS</p><h2 id="alert-analytics-title">Alert analytics</h2></div>
        {data && !loading && <span className="record-count">{data.total_alerts} alerts</span>}
      </div>
      {loading ? <div className="analytics-state" role="status">Loading alert analytics…</div> : error ? (
        <div className="analytics-state analytics-error" role="alert">{error}</div>
      ) : !data ? <div className="analytics-state">No alert analytics available.</div> : (
        <>
          <div className="alert-stat-row">
            <div className="alert-stat"><span>Total alerts</span><strong>{data.total_alerts}</strong></div>
            <div className="alert-stat"><span>Repeated alert devices</span><strong>{data.repeated_alert_devices.length}</strong></div>
          </div>
          {data.repeated_alert_devices.length > 0 ? (
            <div className="repeated-alerts">
              <h3>Repeat alert devices</h3>
              <div className="repeated-alert-list">
                {data.repeated_alert_devices.map((row) => (
                  <div className="repeated-alert-row" key={row.device_id}>
                    <span><strong>{row.device_name}</strong><small>{row.device_id}</small></span>
                    <b>{row.alert_count} alerts</b>
                  </div>
                ))}
              </div>
            </div>
          ) : <p className="analytics-empty-note">No devices have repeated alerts.</p>}
          <div className="latest-alerts">
            <h3>Latest alerts</h3>
            {data.latest_alerts.length === 0 ? <p className="analytics-empty-note">No alerts recorded yet.</p> : (
              <div className="latest-alert-list">
                {data.latest_alerts.map((alert) => (
                  <article className="latest-alert-card" key={alert.id}>
                    <div><strong>{alert.device_name || alert.device_id}</strong><time dateTime={alert.timestamp}>{new Date(alert.timestamp).toLocaleString()}</time></div>
                    <p>{alert.message}</p>
                  </article>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </section>
  );
}

export default function App() {
  const { user, signIn, signOut } = useAuth();
  if (!user) return <LoginPage onLogin={signIn} />;
  return <Dashboard username={user.username} role={user.role} onLogout={signOut} />;
}
