import { AUTH_ENDPOINTS } from '../config/api';

// ==================== Interfaces ====================

export interface VeterinariaRegistro {
  nombre: string;
  telefono: string;
  direccion: string;
  email: string;
  password: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface Veterinaria {
  id: number;
  nombre: string;
  telefono: string;
  direccion: string;
  email: string;
}

export interface Usuario {
  id: number;
  nombre: string;
  email: string;
  rol: 'veterinario' | 'secretaria';
  activo: number;
}

export interface LoginResponse {
  success: boolean;
  message: string;
  token?: string;
  veterinaria?: Veterinaria;
  usuario?: Usuario;
}

export interface ApiError {
  detail: string;
}

// ==================== Auth Functions ====================

export async function registrarVeterinaria(data: VeterinariaRegistro): Promise<Veterinaria> {
  const response = await fetch(AUTH_ENDPOINTS.registro, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const error: ApiError = await response.json();
    throw new Error(error.detail || 'Error al registrar');
  }

  return response.json();
}

export async function login(credentials: LoginCredentials): Promise<LoginResponse> {
  const response = await fetch(AUTH_ENDPOINTS.login, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(credentials),
  });

  if (!response.ok) {
    const error: ApiError = await response.json();
    throw new Error(error.detail || 'Login fallido');
  }

  return response.json();
}

export async function getVeterinariaActual(): Promise<Veterinaria> {
  const token = localStorage.getItem('token');

  const response = await fetch(AUTH_ENDPOINTS.me, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) throw new Error('No autorizado');
  return response.json();
}

// ==================== Session Helpers ====================

export function saveSession(token: string, veterinaria: Veterinaria, usuario?: Usuario): void {
  localStorage.setItem('token', token);
  localStorage.setItem('veterinaria', JSON.stringify(veterinaria));
  if (usuario) {
    localStorage.setItem('usuario', JSON.stringify(usuario));
  }
}

export function getToken(): string | null {
  return localStorage.getItem('token');
}

export function getVeterinaria(): Veterinaria | null {
  const data = localStorage.getItem('veterinaria');
  return data ? JSON.parse(data) : null;
}

export function getUsuario(): Usuario | null {
  const data = localStorage.getItem('usuario');
  return data ? JSON.parse(data) : null;
}

export function getUserRole(): 'veterinario' | 'secretaria' | null {
  return getUsuario()?.rol ?? null;
}

export function isSecretaria(): boolean {
  return getUserRole() === 'secretaria';
}

export function isVeterinario(): boolean {
  return getUserRole() === 'veterinario';
}

export function clearSession(): void {
  localStorage.removeItem('token');
  localStorage.removeItem('veterinaria');
  localStorage.removeItem('usuario');
}

export function isAuthenticated(): boolean {
  return !!getToken();
}

export function getVetName(): string | null {
  const vet = getVeterinaria();
  return vet?.nombre || null;
}

export function logout(): void {
  clearSession();
}
