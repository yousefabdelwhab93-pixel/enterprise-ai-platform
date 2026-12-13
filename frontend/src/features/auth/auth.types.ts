
export interface LoginRequest {
  tenant_id: string;
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
}

export interface User {
  id: string;
  tenant_id: string;
  full_name: string;
  email: string;
  role: "admin" | "manager" | "agent" | "user";
  is_active: boolean;
  created_at: string;
}
