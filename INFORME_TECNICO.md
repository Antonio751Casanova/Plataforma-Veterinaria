# 📋 Informe Técnico - Sistema de Gestión de Veterinarias

**Fecha:** Febrero 2026  
**Proyecto:** Sistema de Gestión de Veterinarias  
**Versión:** 1.0.0

---

## 1. Resumen Ejecutivo

Se transformó un sistema de autenticación básico en un **Sistema de Gestión de Veterinarias** completo con autenticación JWT, modelos relacionales y CRUD de clientes.

---

## 2. Stack Tecnológico

### Backend
| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| **FastAPI** | 0.109.0 | Framework web asíncrono |
| **SQLAlchemy** | 2.0.25 | ORM para base de datos |
| **SQLite** | - | Base de datos embebida |
| **Pydantic** | 2.5.3 | Validación de datos y schemas |
| **PyJWT** | 2.8.0 | Generación/verificación de tokens JWT |
| **Passlib** | 1.7.4 | Hashing seguro de contraseñas |
| **Uvicorn** | 0.27.0 | Servidor ASGI |

### Frontend
| Tecnología | Propósito |
|------------|-----------|
| **Astro** | Framework web con hidratación parcial |
| **TypeScript** | Tipado estático para JavaScript |
| **Tailwind CSS** | Framework de utilidades CSS |

---

## 3. Arquitectura del Sistema

```
┌─────────────────┐     HTTP/JSON      ┌─────────────────┐
│                 │◄──────────────────►│                 │
│    Frontend     │   JWT Bearer Auth  │     Backend     │
│   (Astro)       │                    │   (FastAPI)     │
│   Port: 4321    │                    │   Port: 8000    │
│                 │                    │                 │
└─────────────────┘                    └────────┬────────┘
                                                │
                                                ▼
                                       ┌─────────────────┐
                                       │     SQLite      │
                                       │   (auth.db)     │
                                       └─────────────────┘
```

### Flujo de Comunicación

1. El usuario interactúa con el Frontend (Astro) en el puerto 4321
2. El Frontend envía peticiones HTTP/JSON al Backend (FastAPI) en el puerto 8000
3. Las peticiones autenticadas incluyen el token JWT en el header `Authorization: Bearer <token>`
4. El Backend procesa las peticiones y consulta/modifica la base de datos SQLite
5. Las respuestas se envían de vuelta al Frontend en formato JSON

---

## 4. Modelos de Base de Datos

### 4.1 Modelo Veterinaria

```python
class Veterinaria(Base):
    __tablename__ = "veterinarias"
    
    id = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False)
    telefono = Column(String(20), nullable=False)
    direccion = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    
    # Relación 1:N con clientes
    clientes = relationship("Cliente", back_populates="veterinaria")
```

**Campos:**
- `id`: Identificador único autoincremental
- `nombre`: Nombre comercial de la veterinaria
- `telefono`: Número de contacto
- `direccion`: Ubicación física
- `email`: Correo electrónico (usado para login, debe ser único)
- `hashed_password`: Contraseña encriptada con SHA256

### 4.2 Modelo Cliente

```python
class Cliente(Base):
    __tablename__ = "clientes"
    
    id = Column(Integer, primary_key=True)
    
    # Datos del dueño
    nombre_dueno = Column(String(100), nullable=False)
    telefono_dueno = Column(String(20), nullable=False)
    email_dueno = Column(String(100), nullable=True)
    direccion_dueno = Column(String(255), nullable=True)
    
    # Datos de la mascota
    nombre_mascota = Column(String(100), nullable=False)
    especie = Column(String(50), nullable=False)
    raza = Column(String(100), nullable=True)
    edad = Column(String(20), nullable=True)
    peso = Column(String(20), nullable=True)
    notas = Column(Text, nullable=True)
    
    # Foreign Key
    veterinaria_id = Column(Integer, ForeignKey("veterinarias.id"))
```

**Campos del Dueño:**
- `nombre_dueno`: Nombre completo del propietario
- `telefono_dueno`: Teléfono de contacto
- `email_dueno`: Correo electrónico (opcional)
- `direccion_dueno`: Dirección del propietario (opcional)

**Campos de la Mascota:**
- `nombre_mascota`: Nombre de la mascota
- `especie`: Tipo de animal (Perro, Gato, Ave, Roedor, Reptil, Otro)
- `raza`: Raza específica (opcional)
- `edad`: Edad aproximada (opcional)
- `peso`: Peso actual (opcional)
- `notas`: Observaciones adicionales (opcional)

### 4.3 Diagrama Entidad-Relación

```
┌──────────────────┐         ┌──────────────────┐
│   VETERINARIA    │         │     CLIENTE      │
├──────────────────┤         ├──────────────────┤
│ id (PK)          │────┐    │ id (PK)          │
│ nombre           │    │    │ nombre_dueno     │
│ telefono         │    │    │ telefono_dueno   │
│ direccion        │    │    │ email_dueno      │
│ email (UNIQUE)   │    │    │ direccion_dueno  │
│ hashed_password  │    │    │ nombre_mascota   │
└──────────────────┘    │    │ especie          │
                        │    │ raza             │
                        │    │ edad             │
                        │    │ peso             │
                        │    │ notas            │
                        └───►│ veterinaria_id(FK)│
                             └──────────────────┘
                             
                        Relación: 1 Veterinaria → N Clientes
```

---

## 5. Sistema de Autenticación

### 5.1 Flujo de Autenticación JWT

```
┌─────────────────────────────────────────────────────────────────┐
│                        1. REGISTRO                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Cliente ──POST /veterinarias/registro──► Backend               │
│                                              │                   │
│                                              ▼                   │
│                                         Hash Password            │
│                                         Guardar en DB            │
│                                              │                   │
│                                              ▼                   │
│  Cliente ◄──────── VeterinariaResponse ─────┘                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                          2. LOGIN                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Cliente ──POST /veterinarias/login──► Backend                  │
│                                              │                   │
│                                              ▼                   │
│                                         Verificar credenciales   │
│                                         Generar JWT (24h)        │
│                                              │                   │
│                                              ▼                   │
│  Cliente ◄──── { token, veterinaria } ──────┘                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                 3. PETICIONES AUTENTICADAS                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Cliente ──GET /clientes──► Backend                             │
│              │                    │                              │
│              │ Header:            ▼                              │
│              │ Authorization:   Decodificar JWT                  │
│              │ Bearer <token>   Extraer veterinaria_id           │
│              │                  Validar expiración               │
│              │                       │                           │
│              ▼                       ▼                           │
│  Cliente ◄──────── [clientes] ──────┘                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 Estructura del Token JWT

```json
{
  "sub": "1",           // veterinaria_id (string)
  "exp": 1738531200     // Unix timestamp (24 horas desde creación)
}
```

**Decodificación del token:**
- El campo `sub` (subject) contiene el ID de la veterinaria
- El campo `exp` (expiration) indica cuándo expira el token
- Si el token está expirado o es inválido, se retorna error 401

### 5.3 Configuración de Seguridad

```python
# Configuración en security.py
SECRET_KEY = "veterinaria-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24
```

**Notas de seguridad:**
- La `SECRET_KEY` debe cambiarse en producción
- Se usa el algoritmo HS256 (HMAC con SHA-256)
- Los tokens expiran automáticamente después de 24 horas

---

## 6. API REST - Endpoints

### 6.1 Endpoints de Autenticación (Públicos)

| Método | Endpoint | Body | Response | Descripción |
|--------|----------|------|----------|-------------|
| `POST` | `/veterinarias/registro` | `VeterinariaCreate` | `VeterinariaResponse` | Registrar nueva veterinaria |
| `POST` | `/veterinarias/login` | `VeterinariaLogin` | `LoginResponse` | Login, retorna JWT |

**Ejemplo de Registro:**
```bash
curl -X POST "http://localhost:8000/veterinarias/registro" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre": "Veterinaria El Amigo Fiel",
    "telefono": "555-1234",
    "direccion": "Av. Principal 123",
    "email": "contacto@veterinaria.com",
    "password": "123456"
  }'
```

**Ejemplo de Login:**
```bash
curl -X POST "http://localhost:8000/veterinarias/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "contacto@veterinaria.com",
    "password": "123456"
  }'
```

### 6.2 Endpoints de Veterinaria (Protegidos)

| Método | Endpoint | Auth | Response | Descripción |
|--------|----------|------|----------|-------------|
| `GET` | `/veterinarias/me` | Bearer Token | `VeterinariaResponse` | Datos de la veterinaria actual |

### 6.3 Endpoints CRUD de Clientes (Protegidos)

| Método | Endpoint | Descripción | Response |
|--------|----------|-------------|----------|
| `GET` | `/clientes` | Listar todos los clientes | `List[ClienteResponse]` |
| `POST` | `/clientes` | Crear nuevo cliente | `ClienteResponse` |
| `GET` | `/clientes/{id}` | Obtener cliente por ID | `ClienteResponse` |
| `PUT` | `/clientes/{id}` | Actualizar cliente | `ClienteResponse` |
| `DELETE` | `/clientes/{id}` | Eliminar cliente | `MessageResponse` |

**Ejemplo de Crear Cliente:**
```bash
curl -X POST "http://localhost:8000/clientes" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{
    "nombre_dueno": "Juan Pérez",
    "telefono_dueno": "555-0000",
    "nombre_mascota": "Firulais",
    "especie": "Perro",
    "raza": "Labrador",
    "edad": "3 años"
  }'
```

---

## 7. Frontend - Componentes y Páginas

### 7.1 Estructura de Páginas

| Página | Ruta | Descripción | Protegida |
|--------|------|-------------|-----------|
| `index.astro` | `/` | Login de veterinaria | No |
| `registro.astro` | `/registro` | Registro de nueva veterinaria | No |
| `dashboard.astro` | `/dashboard` | Panel de gestión de clientes | Sí |

### 7.2 Servicios TypeScript

#### authService.ts - Funciones de autenticación

```typescript
// Registro de nueva veterinaria
registrarVeterinaria(data: VeterinariaRegistro): Promise<Veterinaria>

// Login con email y password
login(credentials: LoginCredentials): Promise<LoginResponse>

// Guardar token y datos en localStorage
saveSession(token: string, veterinaria: Veterinaria): void

// Obtener token almacenado
getToken(): string | null

// Obtener datos de veterinaria almacenados
getVeterinaria(): Veterinaria | null

// Limpiar sesión (logout)
clearSession(): void

// Verificar si está autenticado
isAuthenticated(): boolean
```

#### clienteService.ts - CRUD de clientes

```typescript
// Crear nuevo cliente
crearCliente(data: ClienteCreate): Promise<Cliente>

// Obtener todos los clientes
listarClientes(): Promise<Cliente[]>

// Obtener cliente por ID
obtenerCliente(id: number): Promise<Cliente>

// Actualizar cliente existente
actualizarCliente(id: number, data: ClienteUpdate): Promise<Cliente>

// Eliminar cliente
eliminarCliente(id: number): Promise<void>
```

### 7.3 Técnicas de UI/UX Implementadas

| Técnica | Clase CSS / Implementación | Descripción |
|---------|---------------------------|-------------|
| **Glass Morphism** | `bg-white/10 backdrop-blur-lg` | Efecto de vidrio esmerilado |
| **Gradientes** | `bg-gradient-to-r from-emerald-500 to-teal-600` | Transiciones de color suaves |
| **Animaciones** | `@keyframes slideUp`, `animate-spin` | Movimiento y feedback visual |
| **Estados de carga** | Spinners SVG animados | Indica procesamiento |
| **Feedback visual** | Mensajes con colores (verde/rojo) | Éxito o error |
| **Modales** | Overlays con formularios | Crear/editar/eliminar |
| **Responsive** | Grid de Tailwind (`grid-cols-1 md:grid-cols-3`) | Adaptable a pantallas |
| **Estados vacíos** | Placeholder ilustrado | Cuando no hay datos |

### 7.4 Paleta de Colores

| Elemento | Color | Clase Tailwind |
|----------|-------|----------------|
| Primario | Emerald/Teal | `from-emerald-500 to-teal-600` |
| Fondo | Slate oscuro | `from-slate-900 via-purple-900 to-slate-900` |
| Texto principal | Blanco | `text-white` |
| Texto secundario | Gris | `text-gray-300`, `text-gray-400` |
| Error | Rojo | `bg-red-500/20 text-red-300` |
| Éxito | Verde | `bg-green-500/20 text-green-300` |
| Bordes | Blanco translúcido | `border-white/10`, `border-white/20` |

---

## 8. Patrones y Técnicas de Desarrollo

### 8.1 Patrones Backend

| Patrón | Implementación | Beneficio |
|--------|----------------|-----------|
| **Dependency Injection** | `Depends(get_db)`, `Depends(get_current_veterinaria)` | Código desacoplado y testeable |
| **Repository Pattern** | Queries SQLAlchemy encapsuladas en endpoints | Separación de responsabilidades |
| **DTO Pattern** | Schemas Pydantic para entrada/salida | Validación automática |
| **Middleware** | CORS configurado | Seguridad en comunicación |

### 8.2 Patrones Frontend

| Patrón | Implementación | Beneficio |
|--------|----------------|-----------|
| **Service Layer** | `authService.ts`, `clienteService.ts` | Lógica de API centralizada |
| **Session Management** | localStorage para token/datos | Persistencia de sesión |
| **Protected Routes** | Verificación en dashboard | Seguridad de acceso |
| **Event Delegation** | `onclick` en botones dinámicos | Manejo eficiente de eventos |

---

## 9. Archivos del Proyecto

### 9.1 Archivos Modificados

| Archivo | Acción | Descripción de Cambios |
|---------|--------|------------------------|
| `backend/app/models.py` | Reescrito | Nuevos modelos Veterinaria y Cliente con relación |
| `backend/app/schemas.py` | Reescrito | 9 schemas Pydantic para validación |
| `backend/app/main.py` | Reescrito | 8 endpoints con autenticación JWT |
| `backend/app/security.py` | Modificado | Añadidas funciones JWT (create_token, verify_token) |
| `backend/requirements.txt` | Modificado | Añadida dependencia PyJWT |
| `frontend/src/config/api.ts` | Modificado | Nuevos endpoints de API |
| `frontend/src/services/authService.ts` | Reescrito | Sistema de autenticación completo |

### 9.2 Archivos Nuevos

| Archivo | Descripción |
|---------|-------------|
| `frontend/src/services/clienteService.ts` | Servicio CRUD para clientes |
| `frontend/src/pages/registro.astro` | Página de registro de veterinarias |
| `frontend/src/pages/dashboard.astro` | Panel de gestión con tabla y modales |

---

## 10. Métricas del Proyecto

| Métrica | Valor |
|---------|-------|
| **Archivos creados** | 3 |
| **Archivos modificados** | 9 |
| **Endpoints API** | 8 |
| **Páginas frontend** | 3 |
| **Modelos de BD** | 2 |
| **Schemas Pydantic** | 9 |
| **Funciones TypeScript** | 11 |
| **Líneas de código estimadas** | ~1,500 |

---

## 11. Instrucciones de Ejecución

### 11.1 Requisitos Previos

- Python 3.8+
- Node.js 18+
- npm o pnpm

### 11.2 Backend

```bash
# Navegar al directorio
cd backend

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar servidor (desarrollo)
uvicorn app.main:app --reload --port 8000
```

**URLs disponibles:**
- API: http://localhost:8000
- Documentación Swagger: http://localhost:8000/docs
- Documentación ReDoc: http://localhost:8000/redoc

### 11.3 Frontend

```bash
# Navegar al directorio
cd frontend

# Instalar dependencias
npm install

# Ejecutar servidor (desarrollo)
npm run dev
```

**URL disponible:**
- Aplicación: http://localhost:4321

---

## 12. Recomendaciones para Producción

### 12.1 Seguridad

1. **Cambiar SECRET_KEY**: Usar una clave segura y única
2. **Variables de entorno**: No hardcodear credenciales
3. **HTTPS**: Configurar certificados SSL
4. **Rate limiting**: Implementar límites de peticiones

### 12.2 Base de Datos

1. **Migrar a PostgreSQL**: Para mejor rendimiento y escalabilidad
2. **Backups automáticos**: Configurar respaldos periódicos
3. **Índices**: Optimizar consultas frecuentes

### 12.3 Funcionalidades Futuras

1. **Historial médico**: Registro de consultas y tratamientos
2. **Sistema de citas**: Agenda y recordatorios
3. **Vacunación**: Control de vacunas y desparasitaciones
4. **Reportes**: Estadísticas y exportación de datos
5. **Notificaciones**: Email/SMS para recordatorios

---

## 13. Conclusiones

Se implementó exitosamente un sistema de gestión de veterinarias completo que incluye:

✅ Autenticación segura con JWT  
✅ Modelos relacionales (Veterinaria → Clientes)  
✅ API REST con CRUD completo  
✅ Frontend moderno y responsive  
✅ Separación de concerns (servicios, componentes)  
✅ Validación de datos en ambos lados  
✅ Experiencia de usuario fluida  

El sistema está listo para uso en desarrollo y puede ser extendido fácilmente para incluir más funcionalidades según las necesidades del negocio.

---

*Documento generado el 3 de Febrero de 2026*
