import { useState, type FormEvent } from "react";
import type { DeviceCreate, DeviceType } from "./api";

interface DeviceDialogProps {
  saving: boolean;
  error: string | null;
  onClose: () => void;
  onSubmit: (device: DeviceCreate) => Promise<void>;
}

const initialDevice: DeviceCreate = {
  device_id: "",
  name: "",
  device_type: "router",
  ip_address: "",
};

function isValidIpv4(value: string): boolean {
  const parts = value.split(".");
  return parts.length === 4 && parts.every((part) => {
    if (!/^\d{1,3}$/.test(part)) return false;
    const octet = Number(part);
    return octet >= 0 && octet <= 255;
  });
}

function DeviceDialog({ saving, error, onClose, onSubmit }: DeviceDialogProps) {
  const [device, setDevice] = useState<DeviceCreate>(initialDevice);
  const [validationError, setValidationError] = useState<string | null>(null);

  function updateField<Key extends keyof DeviceCreate>(key: Key, value: DeviceCreate[Key]) {
    setDevice((current) => ({ ...current, [key]: value }));
    setValidationError(null);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalized = {
      ...device,
      device_id: device.device_id.trim(),
      name: device.name.trim(),
      ip_address: device.ip_address.trim(),
    };
    if (!normalized.device_id || !normalized.name || !normalized.ip_address) {
      setValidationError("Complete all required fields.");
      return;
    }
    if (!isValidIpv4(normalized.ip_address)) {
      setValidationError("Enter a valid IPv4 address, for example 192.168.1.10.");
      return;
    }
    await onSubmit(normalized);
  }

  return (
    <div className="dialog-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !saving) onClose();
    }}>
      <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title">
        <div className="dialog-heading">
          <div>
            <p className="eyebrow">DEVICE REGISTRATION</p>
            <h2 id="dialog-title">Add a device</h2>
            <p>Enter the device details to add it to your inventory.</p>
          </div>
          <button className="icon-button" type="button" aria-label="Close form" onClick={onClose} disabled={saving}>×</button>
        </div>
        <form onSubmit={handleSubmit} noValidate>
          <label htmlFor="device-id">Device ID <span>Required</span></label>
          <input
            id="device-id"
            name="device_id"
            value={device.device_id}
            onChange={(event) => updateField("device_id", event.target.value)}
            placeholder="RTR-606"
            maxLength={100}
            required
            autoFocus
          />

          <label htmlFor="device-name">Device name <span>Required</span></label>
          <input
            id="device-name"
            name="name"
            value={device.name}
            onChange={(event) => updateField("name", event.target.value)}
            placeholder="Chennai-Edge-Router"
            maxLength={100}
            required
          />

          <label htmlFor="device-type">Device type <span>Required</span></label>
          <select
            id="device-type"
            name="device_type"
            value={device.device_type}
            onChange={(event) => updateField("device_type", event.target.value as DeviceType)}
            required
          >
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>

          <label htmlFor="device-ip">IP address <span>Required</span></label>
          <input
            id="device-ip"
            name="ip_address"
            value={device.ip_address}
            onChange={(event) => updateField("ip_address", event.target.value)}
            placeholder="192.168.80.10"
            inputMode="decimal"
            required
          />

          {(validationError || error) && <p className="form-error" role="alert">{validationError || error}</p>}
          <p className="form-note">New devices start with an online status.</p>
          <div className="dialog-actions">
            <button className="button secondary-button" type="button" onClick={onClose} disabled={saving}>Cancel</button>
            <button className="button primary-button" type="submit" disabled={saving}>
              {saving ? <><span className="button-spinner" aria-hidden="true" />Adding…</> : "Add device"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

export default DeviceDialog;
