import { useEffect, useMemo, useState } from "react";

type DeviceStatus = "online" | "offline";
type DeviceType = "router" | "switch" | "server";

interface Device {
  device_id: string;
  name: string;
  device_type: DeviceType;
  ip_address: string;
  status: DeviceStatus;
}

function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadDevices() {
      try {
        const response = await fetch("/devices", { signal: controller.signal });
        if (!response.ok) {
          throw new Error(`Device API returned HTTP ${response.status}`);
        }
        const data: unknown = await response.json();
        if (!Array.isArray(data)) {
          throw new Error("Device API returned an unexpected response.");
        }
        setDevices(data as Device[]);
      } catch (cause) {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setError(cause instanceof Error ? cause.message : "Unable to load devices.");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    void loadDevices();
    return () => controller.abort();
  }, []);

  const onlineCount = useMemo(
    () => devices.filter((device) => device.status === "online").length,
    [devices],
  );
  const offlineCount = devices.length - onlineCount;

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Main navigation">
        <a className="brand" href="#top" aria-label="NetPulse home">
          <span className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </span>
          <span>netpulse</span>
        </a>
        <p className="nav-label">MONITORING</p>
        <a className="nav-item active" href="#inventory" aria-current="page">
          <span className="nav-icon" aria-hidden="true">▦</span>
          Device inventory
        </a>
        <div className="sidebar-footer">
          <span className="connection-dot" aria-hidden="true" />
          <span>API connection</span>
          <strong>{error ? "Issue" : "Live"}</strong>
        </div>
      </aside>

      <main id="top" className="main-content">
        <header className="topbar">
          <div className="breadcrumb">NetPulse <span>/</span> Monitoring</div>
          <div className="profile" aria-label="Administrator profile">
            <span className="profile-avatar" aria-hidden="true">A</span>
            <span>Administrator</span>
          </div>
        </header>

        <section id="inventory" className="page-content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">NETWORK OVERVIEW</p>
              <h1>Device inventory</h1>
              <p className="subtitle">Monitor and review devices across your network.</p>
            </div>
            <div className="updated-badge">
              <span className={`connection-dot${error ? " disconnected" : ""}`} aria-hidden="true" />
              {error ? "API connection issue" : "Live inventory"}
            </div>
          </div>

          {error && (
            <div className="state-message error-message" role="alert">
              <strong>Couldn’t load the device inventory.</strong>
              <span>{error}</span>
            </div>
          )}

          <section className="summary-grid" aria-label="Device summary">
            <SummaryCard label="Total devices" value={loading || error ? "—" : devices.length} tone="blue" icon="▤" />
            <SummaryCard label="Online devices" value={loading || error ? "—" : onlineCount} tone="green" icon="⌁" />
            <SummaryCard label="Offline devices" value={loading || error ? "—" : offlineCount} tone="red" icon="⌁" />
          </section>

          <section className="inventory-panel" aria-labelledby="inventory-title">
            <div className="panel-heading">
              <div>
                <h2 id="inventory-title">All devices</h2>
                <p>Current device status and network details</p>
              </div>
              {!loading && !error && <span className="record-count">{devices.length} records</span>}
            </div>

            {loading ? (
              <div className="state-message" role="status">Loading device inventory…</div>
            ) : error ? null : devices.length === 0 ? (
              <div className="state-message empty-message" role="status">
                <span className="empty-icon" aria-hidden="true">▤</span>
                <strong>No devices registered yet</strong>
                <span>Devices will appear here when they are added to NetPulse.</span>
              </div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Device ID</th>
                      <th scope="col">Name</th>
                      <th scope="col">Type</th>
                      <th scope="col">IP address</th>
                      <th scope="col">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {devices.map((device) => (
                      <tr key={device.device_id}>
                        <td className="device-id">{device.device_id}</td>
                        <td className="device-name">{device.name}</td>
                        <td><span className="type-label">{device.device_type}</span></td>
                        <td className="ip-address">{device.ip_address}</td>
                        <td>
                          <span className={`status-pill ${device.status}`}>
                            <span aria-hidden="true" />{device.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          <footer className="page-footer">NetPulse Network Monitoring <span>•</span> Inventory syncs from the API</footer>
        </section>
      </main>
    </div>
  );
}

interface SummaryCardProps {
  label: string;
  value: number | string;
  tone: "blue" | "green" | "red";
  icon: string;
}

function SummaryCard({ label, value, tone, icon }: SummaryCardProps) {
  return (
    <article className="summary-card">
      <div className={`summary-icon ${tone}`} aria-hidden="true">{icon}</div>
      <p>{label}</p>
      <strong>{value}</strong>
      <span className="card-footnote">From connected inventory</span>
    </article>
  );
}

export default App;
