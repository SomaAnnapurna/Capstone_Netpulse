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

export interface DeviceTypeAnalytics {
  device_type: DeviceType;
  total_devices: number;
  online_devices: number;
  offline_devices: number;
}

export interface DeviceAlertCount {
  device_id: string;
  device_name: string;
  alert_count: number;
}

export interface LatestAlert {
  id: number;
  device_id: string;
  device_name: string | null;
  message: string;
  timestamp: string;
}

export interface DeviceAnalytics {
  total_devices: number;
  online_devices: number;
  offline_devices: number;
  devices_by_type: DeviceTypeAnalytics[];
  total_alerts: number;
  alerts_by_device: DeviceAlertCount[];
  repeated_alert_devices: DeviceAlertCount[];
  latest_alerts: LatestAlert[];
}

export interface AuthUser {
  id: number;
  username: string;
  role: "admin" | "viewer";
  is_active: boolean;
  created_at: string;
}

interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
}

let accessToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function setUnauthorizedHandler(handler: (() => void) | null) {
  unauthorizedHandler = handler;
}

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  return fetch(path, { ...init, headers });
}

async function checkedJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    if (response.status === 401) unauthorizedHandler?.();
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
    throw new ApiError(message, response.status);
  }
  return response.json() as Promise<T>;
}

export async function loginUser(username: string, password: string): Promise<TokenResponse> {
  return checkedJson<TokenResponse>(await apiFetch("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  }));
}

export async function getCurrentUser(signal?: AbortSignal): Promise<AuthUser> {
  return checkedJson<AuthUser>(await apiFetch("/auth/me", { signal }));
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
  return checkedJson<Device[]>(await apiFetch(`/devices${suffix}`, { signal }));
}

export async function registerDevice(payload: DeviceCreate, signal?: AbortSignal): Promise<Device> {
  return checkedJson<Device>(
    await apiFetch("/devices", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    }),
  );
}

export async function updateDeviceStatus(
  deviceId: string,
  status: DeviceStatus,
  signal?: AbortSignal,
): Promise<Device> {
  return checkedJson<Device>(await apiFetch(`/devices/${encodeURIComponent(deviceId)}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
    signal,
  }));
}

export async function getDeviceAnalytics(signal?: AbortSignal): Promise<DeviceAnalytics> {
  return checkedJson<DeviceAnalytics>(await apiFetch("/analytics/devices", { signal }));
}
