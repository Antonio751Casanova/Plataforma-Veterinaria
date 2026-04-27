from typing import Optional, List
from pydantic import BaseModel, EmailStr
from datetime import datetime


# ==================== Veterinaria Schemas ====================

class VeterinariaCreate(BaseModel):
    """Schema para registrar una veterinaria"""
    nombre: str
    telefono: str
    direccion: str
    email: str
    password: str


class VeterinariaLogin(BaseModel):
    """Schema para login de veterinaria"""
    email: str
    password: str


class VeterinariaResponse(BaseModel):
    """Schema de respuesta de veterinaria"""
    id: int
    nombre: str
    telefono: str
    direccion: str
    email: str

    class Config:
        from_attributes = True


class LoginResponse(BaseModel):
    """Schema de respuesta de login"""
    success: bool
    message: str
    token: Optional[str] = None
    veterinaria: Optional[VeterinariaResponse] = None
    usuario: Optional['UsuarioResponse'] = None


# ==================== Usuario Schemas ====================

class UsuarioCreate(BaseModel):
    """Schema para crear un usuario"""
    nombre: str
    email: str
    password: str
    rol: str  # "veterinario" | "secretaria"


class UsuarioResponse(BaseModel):
    """Schema de respuesta de usuario"""
    id: int
    nombre: str
    email: str
    rol: str
    activo: int = 1

    class Config:
        from_attributes = True


# Resolve forward reference in LoginResponse
LoginResponse.model_rebuild()


# ==================== Cliente Schemas ====================

class ClienteBase(BaseModel):
    """Schema base de cliente (solo dueño)"""
    nombre: str
    telefono: str
    email: Optional[str] = None
    direccion: Optional[str] = None


class ClienteCreate(ClienteBase):
    """Schema para crear cliente"""
    pass


class ClienteUpdate(BaseModel):
    """Schema para actualizar cliente"""
    nombre: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None


class ClienteResponse(ClienteBase):
    """Schema de respuesta de cliente"""
    id: int
    veterinaria_id: int
    fecha_creacion: datetime
    total_mascotas: int = 0

    class Config:
        from_attributes = True


# ==================== Mascota Schemas ====================

class MascotaBase(BaseModel):
    """Schema base de mascota"""
    nombre: str
    especie: str
    raza: Optional[str] = None
    edad: Optional[str] = None
    peso: Optional[str] = None
    notas: Optional[str] = None


class MascotaCreate(MascotaBase):
    """Schema para crear mascota"""
    pass


class MascotaUpdate(BaseModel):
    """Schema para actualizar mascota"""
    nombre: Optional[str] = None
    especie: Optional[str] = None
    raza: Optional[str] = None
    edad: Optional[str] = None
    peso: Optional[str] = None
    notas: Optional[str] = None


class MascotaResponse(MascotaBase):
    """Schema de respuesta de mascota"""
    id: int
    cliente_id: int
    fecha_creacion: datetime

    class Config:
        from_attributes = True


class MascotaConDuenoResponse(MascotaBase):
    """Schema de respuesta de mascota con datos del dueño"""
    id: int
    cliente_id: int
    fecha_creacion: datetime
    nombre_dueno: str
    telefono_dueno: str

    class Config:
        from_attributes = True


# ==================== Bitacora Schemas ====================

class BitacoraBase(BaseModel):
    """Schema base de bitácora"""
    tipo: str
    descripcion: str
    tratamiento: Optional[str] = None
    medicamentos: Optional[str] = None
    costo: Optional[str] = None
    proxima_cita: Optional[datetime] = None


class BitacoraCreate(BitacoraBase):
    """Schema para crear entrada de bitácora"""
    pass


class BitacoraResponse(BitacoraBase):
    """Schema de respuesta de bitácora"""
    id: int
    fecha: datetime
    mascota_id: int

    class Config:
        from_attributes = True


# ==================== Generic Schemas ====================

class MessageResponse(BaseModel):
    """Schema para respuesta genérica"""
    success: bool
    message: str


# ==================== Cita Schemas ====================

class CitaBase(BaseModel):
    """Schema base de cita"""
    fecha_hora: datetime
    tipo_atencion: str
    descripcion: Optional[str] = None
    tratamiento: Optional[str] = None
    medicamento: Optional[str] = None
    costo: Optional[str] = None
    estado: Optional[str] = "pendiente"
    duracion_minutos: Optional[int] = 60


class CitaCreate(CitaBase):
    """Schema para crear cita"""
    mascota_id: int
    veterinario_asignado_id: Optional[int] = None


class CitaUpdate(BaseModel):
    """Schema para actualizar cita"""
    fecha_hora: Optional[datetime] = None
    tipo_atencion: Optional[str] = None
    descripcion: Optional[str] = None
    tratamiento: Optional[str] = None
    medicamento: Optional[str] = None
    costo: Optional[str] = None
    estado: Optional[str] = None
    veterinario_asignado_id: Optional[int] = None
    duracion_minutos: Optional[int] = None


class CitaResponse(CitaBase):
    """Schema de respuesta de cita"""
    id: int
    mascota_id: int
    recordatorio_whatsapp_enviado: int
    recordatorio_email_enviado: int
    fecha_creacion: datetime
    confirmation_token: Optional[str] = None

    class Config:
        from_attributes = True


class CitaConDetallesResponse(CitaBase):
    """Schema de respuesta de cita con datos de mascota y cliente"""
    id: int
    mascota_id: int
    recordatorio_whatsapp_enviado: int
    recordatorio_email_enviado: int
    fecha_creacion: datetime
    nombre_mascota: str
    especie_mascota: str
    nombre_cliente: str
    telefono_cliente: str
    email_cliente: Optional[str] = None
    confirmation_token: Optional[str] = None
    veterinario_asignado_id: Optional[int] = None
    nombre_veterinario_asignado: Optional[str] = None

    class Config:
        from_attributes = True


class CitaConfirmacionPublicResponse(BaseModel):
    """Schema público para confirmación/rechazo por el cliente (sin JWT)"""
    id: int
    estado: str
    fecha_hora: datetime
    tipo_atencion: str
    nombre_mascota: str
    nombre_cliente: str
    message: str

    class Config:
        from_attributes = True


# ==================== Lista de Espera Schemas ====================

class ListaEsperaBase(BaseModel):
    """Schema base de lista de espera"""
    tipo_atencion: str
    duracion_minutos: Optional[int] = 60
    prioridad: Optional[int] = 0
    hora_inicio_preferida: Optional[int] = None
    hora_fin_preferida: Optional[int] = None
    notas: Optional[str] = None
    preferencia_veterinario_id: Optional[int] = None


class ListaEsperaCreate(ListaEsperaBase):
    """Schema para crear una entrada de lista de espera"""
    mascota_id: int


class ListaEsperaUpdate(BaseModel):
    """Schema para actualizar una entrada de lista de espera"""
    tipo_atencion: Optional[str] = None
    duracion_minutos: Optional[int] = None
    prioridad: Optional[int] = None
    hora_inicio_preferida: Optional[int] = None
    hora_fin_preferida: Optional[int] = None
    notas: Optional[str] = None
    preferencia_veterinario_id: Optional[int] = None
    estado: Optional[str] = None


class ListaEsperaResponse(ListaEsperaBase):
    """Schema de respuesta de lista de espera"""
    id: int
    mascota_id: int
    veterinaria_id: int
    estado: str
    fecha_creacion: datetime
    nombre_mascota: str
    especie_mascota: str
    nombre_cliente: str
    telefono_cliente: str
    preferencia_veterinario_nombre: Optional[str] = None

    class Config:
        from_attributes = True


# ==================== Notificacion Schemas ====================

class NotificacionBase(BaseModel):
    """Schema base de notificación"""
    tipo: str
    mensaje: str


class NotificacionCreate(NotificacionBase):
    """Schema para crear notificación"""
    cita_id: Optional[int] = None
    destinatario_usuario_id: Optional[int] = None


class NotificacionResponse(NotificacionBase):
    """Schema de respuesta de notificación"""
    id: int
    leida: int
    fecha_creacion: datetime
    cita_id: Optional[int] = None
    destinatario_usuario_id: Optional[int] = None

    class Config:
        from_attributes = True
