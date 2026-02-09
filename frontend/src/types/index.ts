// Enums
export type EmployeeRole =
  | 'intern'
  | 'software_engineer'
  | 'senior_engineer'
  | 'manager'
  | 'senior_manager'
  | 'director'
  | 'vp'
  | 'c_suite';

export type FlightClass = 'economy' | 'premium_economy' | 'business' | 'first';

export type ViolationSeverity = 'hard' | 'soft';

// === Auth Types ===
export interface User {
  username: string;
  full_name: string;
  email: string;
  role: EmployeeRole;
  company_id: string;
  company_name: string;
  is_admin: boolean;
  policy_up_to_date: boolean;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

// === API Types ===
export interface HealthStatus {
  status: string;
  version: string;
  llm_provider: string;
  flight_provider: string;
}

export interface FlightPolicy {
  flight_classes: FlightClass[];
  max_budget_per_flight: number;
  advance_booking_days: number;
  max_trip_duration_days: number;
  preferred_airlines: string[];
  requires_approval_above: number;
  notes: string;
}

export interface PolicyRule {
  role: EmployeeRole;
  domestic_flights: FlightPolicy;
  international_flights: FlightPolicy;
  international_allowed: boolean;
}

export interface PolicyUploadResponse {
  company_id: string;
  company_name: string;
  version: number;
  rules: PolicyRule[];
  raw_text_preview: string;
  employees_invalidated: number;
}

export interface PolicyCurrentResponse {
  company_id: string;
  company_name: string;
  version: number;
  rules: PolicyRule[];
  raw_text_preview: string;
  created_at: string;
}

export interface Flight {
  id: string;
  airline: string;
  airline_code: string;
  flight_number: string;
  origin: string;
  origin_city: string;
  destination: string;
  destination_city: string;
  departure_time: string;
  arrival_time: string;
  duration_minutes: number;
  flight_class: FlightClass;
  price: number;
  currency: string;
  stops: number;
}

export interface Violation {
  rule: string;
  message: string;
  severity: ViolationSeverity;
}

export interface FlightResult {
  flight: Flight;
  is_compliant: boolean;
  violations: Violation[];
  compliance_score: number;
}

export interface FlightSearchRequest {
  origin: string;
  destination: string;
  departure_date: string;
  return_date: string;
  passengers: number;
}

export interface FlightSearchResponse {
  flights: FlightResult[];
  applied_rules: PolicyRule | null;
  policy_version: number;
  policy_up_to_date: boolean;
  total_found: number;
  compliant_count: number;
  search_metadata: {
    provider: string;
    company_id: string;
    employee_role: string;
  };
}

// === Airport Types ===
export interface AirportResult {
  iata: string;
  name: string;
  city: string;
  country: string;
}

export interface AirportSearchResponse {
  results: AirportResult[];
}

// UI Types
export interface Airport {
  code: string;
  city: string;
}

export const AIRPORTS: Airport[] = [
  { code: 'JFK', city: 'New York (JFK)' },
  { code: 'LAX', city: 'Los Angeles' },
  { code: 'ORD', city: 'Chicago O\'Hare' },
  { code: 'SFO', city: 'San Francisco' },
  { code: 'ATL', city: 'Atlanta' },
  { code: 'DFW', city: 'Dallas/Fort Worth' },
  { code: 'SEA', city: 'Seattle' },
  { code: 'BOS', city: 'Boston' },
  { code: 'MIA', city: 'Miami' },
  { code: 'DEN', city: 'Denver' },
  { code: 'LHR', city: 'London Heathrow' },
  { code: 'CDG', city: 'Paris Charles de Gaulle' },
  { code: 'NRT', city: 'Tokyo Narita' },
  { code: 'SIN', city: 'Singapore Changi' },
  { code: 'DXB', city: 'Dubai' },
];

export const EMPLOYEE_ROLES: { value: EmployeeRole; label: string }[] = [
  { value: 'intern', label: 'Intern' },
  { value: 'software_engineer', label: 'Software Engineer' },
  { value: 'senior_engineer', label: 'Senior Engineer' },
  { value: 'manager', label: 'Manager' },
  { value: 'senior_manager', label: 'Senior Manager' },
  { value: 'director', label: 'Director' },
  { value: 'vp', label: 'VP' },
  { value: 'c_suite', label: 'C-Suite' },
];

export const FLIGHT_CLASS_LABELS: Record<FlightClass, string> = {
  economy: 'Economy',
  premium_economy: 'Premium Economy',
  business: 'Business',
  first: 'First',
};

export const ROLE_LABELS: Record<EmployeeRole, string> = {
  intern: 'Intern',
  software_engineer: 'Software Engineer',
  senior_engineer: 'Senior Engineer',
  manager: 'Manager',
  senior_manager: 'Senior Manager',
  director: 'Director',
  vp: 'VP',
  c_suite: 'C-Suite',
};
