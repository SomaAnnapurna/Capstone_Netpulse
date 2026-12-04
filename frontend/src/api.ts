export type DeviceStatus = "online" | "offline";
export type DeviceType = "router" | "switch" | "server";

export interface Device {
  device_id: string;
  name: string;
  device_type: DeviceType;
  ip_address: string;
  status: DeviceStatus;
}

export interface DeviceCreate {
  device_id: string;
  name: string;
  device_type: DeviceType;
  ip_address: string;
}

export interface DeviceQuery {
  search?: string;
  status?: DeviceStatus | "";
  device_type?: DeviceType | "";
}

async function checkedJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Request failed with HTTP ${response.status}`;
    try {
      const body: unknown = await response.json();
      if (typeof body === "object" && body !== null && "detail" in body) {
        const detail = body.detail;
        message = typeof detail === "string"
          ? detail
          : Array.isArray(detail) && detail[0] && typeof detail[0].msg === "string"
            ? detail[0].msg
            : message;
      }
    } catch {
      // Keep the HTTP status message when the server does not return JSON.
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export async function getDevices(
  query: DeviceQuery = {},
  signal?: AbortSignal,
): Promise<Device[]> {
  const params = new URLSearchParams();
  if (query.search?.trim()) params.set("search", query.search.trim());
  if (query.status) params.set("status", query.status);
  if (query.device_type) params.set("device_type", query.device_type);
  const suffix = params.size ? `?${params.toString()}` : "";
  return checkedJson<Device[]>(await fetch(`/devices${suffix}`, { signal }));
}

export async function registerDevice(payload: DeviceCreate): Promise<Device> {
  return checkedJson<Device>(
    await fetch("/devices", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  );
}
