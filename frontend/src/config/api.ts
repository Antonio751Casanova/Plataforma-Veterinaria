// API Configuration
export const API_BASE_URL = 'http://localhost:8000';

// Auth / Veterinaria endpoints
export const AUTH_ENDPOINTS = {
  registro: `${API_BASE_URL}/veterinarias/registro`,
  login: `${API_BASE_URL}/veterinarias/login`,
  me: `${API_BASE_URL}/veterinarias/me`,
};

// Cliente endpoints
export const CLIENTE_ENDPOINTS = {
  base: `${API_BASE_URL}/clientes`,
  byId: (id: number) => `${API_BASE_URL}/clientes/${id}`,
  mascotas: (clienteId: number) => `${API_BASE_URL}/clientes/${clienteId}/mascotas`,
};

// Mascota endpoints
export const MASCOTA_ENDPOINTS = {
  base: `${API_BASE_URL}/mascotas`,
  byId: (id: number) => `${API_BASE_URL}/mascotas/${id}`,
  byCliente: (clienteId: number) => `${API_BASE_URL}/clientes/${clienteId}/mascotas`,
};

// Bitacora endpoints
export const BITACORA_ENDPOINTS = {
  byMascota: (mascotaId: number) => `${API_BASE_URL}/mascotas/${mascotaId}/bitacora`,
  delete: (mascotaId: number, entradaId: number) => `${API_BASE_URL}/mascotas/${mascotaId}/bitacora/${entradaId}`,
};

// Cita endpoints
export const CITA_ENDPOINTS = {
  base: `${API_BASE_URL}/citas`,
  byId: (id: number) => `${API_BASE_URL}/citas/${id}`,
  recordatorioWhatsapp: (id: number) => `${API_BASE_URL}/citas/${id}/recordatorio-whatsapp`,
  recordatorioEmail: (id: number) => `${API_BASE_URL}/citas/${id}/recordatorio-email`,
};

// Usuario endpoints (RBAC)
export const USUARIO_ENDPOINTS = {
  base: `${API_BASE_URL}/usuarios`,
  byId: (id: number) => `${API_BASE_URL}/usuarios/${id}`,
};
