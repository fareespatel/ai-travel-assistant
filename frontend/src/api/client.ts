import type {
  LoginRequest,
  LoginResponse,
  User,
  HealthStatus,
  PolicyUploadResponse,
  PolicyCurrentResponse,
  FlightSearchRequest,
  FlightSearchResponse,
  AirportSearchResponse,
} from '../types';

const API_BASE_URL = '/api';

// --- Token Management ---
let authToken: string | null = localStorage.getItem('auth_token');

export function setAuthToken(token: string | null) {
  authToken = token;
  if (token) {
    localStorage.setItem('auth_token', token);
  } else {
    localStorage.removeItem('auth_token');
  }
}

export function getAuthToken(): string | null {
  return authToken;
}

// --- Generic Fetch ---
async function fetchWithError<T>(url: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    ...(options?.headers as Record<string, string> || {}),
  };

  // Add auth header if token exists
  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  // Add content-type for non-FormData requests
  if (options?.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(url, { ...options, headers });

  if (!response.ok) {
    let errorMessage = `Request failed with status ${response.status}`;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch {
      // ignore parse error
    }
    throw new Error(errorMessage);
  }

  return response.json();
}

// --- Auth API ---
export async function login(request: LoginRequest): Promise<LoginResponse> {
  return fetchWithError<LoginResponse>(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    body: JSON.stringify(request),
  });
}

export async function fetchCurrentUser(): Promise<User> {
  return fetchWithError<User>(`${API_BASE_URL}/auth/me`);
}

// --- Health ---
export async function checkHealth(): Promise<HealthStatus> {
  return fetchWithError<HealthStatus>(`${API_BASE_URL}/health`);
}

// --- Policy ---
export async function uploadPolicy(file: File): Promise<PolicyUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  return fetchWithError<PolicyUploadResponse>(`${API_BASE_URL}/policies/upload`, {
    method: 'POST',
    body: formData,
  });
}

export async function fetchCurrentPolicy(): Promise<PolicyCurrentResponse> {
  return fetchWithError<PolicyCurrentResponse>(`${API_BASE_URL}/policies/current`);
}

// --- Flights ---
export async function searchFlights(request: FlightSearchRequest): Promise<FlightSearchResponse> {
  return fetchWithError<FlightSearchResponse>(`${API_BASE_URL}/flights/search`, {
    method: 'POST',
    body: JSON.stringify(request),
  });
}

// --- Airports ---
export async function searchAirports(query: string): Promise<AirportSearchResponse> {
  return fetchWithError<AirportSearchResponse>(
    `${API_BASE_URL}/airports/search?q=${encodeURIComponent(query)}`
  );
}
