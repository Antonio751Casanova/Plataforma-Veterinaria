# 📚 Documentación del Sistema de Autenticación

## 📋 Índice

1. [Descripción General](#descripción-general)
2. [Arquitectura del Proyecto](#arquitectura-del-proyecto)
3. [Estructura de Archivos](#estructura-de-archivos)
4. [Herramientas y Tecnologías](#herramientas-y-tecnologías)
5. [Backend - Detalle Técnico](#backend---detalle-técnico)
6. [Frontend - Detalle Técnico](#frontend---detalle-técnico)
7. [Flujo de Autenticación](#flujo-de-autenticación)
8. [Guía de Instalación](#guía-de-instalación)

---

## Descripción General

Este proyecto es un **sistema de autenticación completo** (Full Stack) que permite a los usuarios registrarse, iniciar sesión y acceder a páginas protegidas. Está diseñado con una arquitectura moderna separando el backend (API) del frontend (interfaz de usuario).

### Características Principales:
- ✅ Registro y autenticación de usuarios
- ✅ Hashing seguro de contraseñas
- ✅ Generación de tokens de sesión
- ✅ Interfaz moderna y responsiva
- ✅ Protección de rutas en el frontend
- ✅ API RESTful documentada

---

## Arquitectura del Proyecto

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENTE (Navegador)                       │
└─────────────────────────┬───────────────────────────────────────┘
                          │ HTTP Requests
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (Astro + Tailwind)                   │
│                      http://localhost:4321                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Login Page  │  │Welcome Page │  │    Auth Service (TS)    │  │
│  │ (index)     │  │ (protected) │  │  - login()              │  │
│  │             │  │             │  │  - setToken()           │  │
│  └─────────────┘  └─────────────┘  │  - isAuthenticated()    │  │
│                                     └─────────────────────────┘  │
└─────────────────────────┬───────────────────────────────────────┘
                          │ fetch() API calls
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI + Python)                    │
│                      http://localhost:8000                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  Endpoints  │  │  Security   │  │      SQLAlchemy ORM     │  │
│  │ /login      │  │ - hash_pwd  │  │  ┌───────────────────┐  │  │
│  │ /seed       │  │ - verify    │  │  │   User Model      │  │  │
│  │ /register   │  │ - token     │  │  │ - id              │  │  │
│  └─────────────┘  └─────────────┘  │  │ - username        │  │  │
│                                     │  │ - hashed_password │  │  │
│                                     │  └───────────────────┘  │  │
│                                     └───────────┬─────────────┘  │
└─────────────────────────────────────────────────┼────────────────┘
                                                  │
                                                  ▼
                                    ┌─────────────────────────┐
                                    │     SQLite Database     │
                                    │       (auth.db)         │
                                    └─────────────────────────┘
```

---

## Estructura de Archivos

```
C:\auth-system\
│
├── 📄 README.md                    # Documentación principal
├── 📄 DOCUMENTACION_PROYECTO.md    # Este archivo
│
├── 📁 backend/                     # Servidor API (FastAPI)
│   ├── 📄 requirements.txt         # Dependencias de Python
│   └── 📁 app/
│       ├── 📄 __init__.py          # Inicializador del paquete
│       ├── 📄 main.py              # Aplicación principal y endpoints
│       ├── 📄 database.py          # Configuración de base de datos
│       ├── 📄 models.py            # Modelos de SQLAlchemy (User)
│       ├── 📄 schemas.py           # Esquemas Pydantic (validación)
│       └── 📄 security.py          # Funciones de seguridad (hash)
│
└── 📁 frontend/                    # Interfaz de Usuario (Astro)
    ├── 📄 package.json             # Dependencias de Node.js
    ├── 📄 astro.config.mjs         # Configuración de Astro
    ├── 📄 tailwind.config.mjs      # Configuración de Tailwind CSS
    ├── 📄 tsconfig.json            # Configuración de TypeScript
    │
    ├── 📁 public/
    │   └── 📄 favicon.svg          # Icono del sitio
    │
    └── 📁 src/
        ├── 📁 config/
        │   └── 📄 api.ts           # URLs de la API
        │
        ├── 📁 services/
        │   └── 📄 authService.ts   # Servicio de autenticación
        │
        ├── 📁 layouts/
        │   └── 📄 Layout.astro     # Plantilla base HTML
        │
        └── 📁 pages/
            ├── 📄 index.astro      # Página de Login
            └── 📄 welcome.astro    # Página de Bienvenida
```

---

## Herramientas y Tecnologías

### 🐍 BACKEND

#### 1. **FastAPI**
- **¿Qué es?** Un framework web moderno y de alto rendimiento para construir APIs con Python.
- **¿Por qué se usó?** Es rápido, fácil de usar, genera documentación automática (Swagger) y tiene validación de datos integrada.
- **Cómo funciona en el proyecto:**
  - Define los endpoints de la API (`/login`, `/seed`, `/register`)
  - Maneja las peticiones HTTP del frontend
  - Valida automáticamente los datos de entrada
  - Configura CORS para permitir peticiones del frontend

```python
# Ejemplo de endpoint en main.py
@app.post("/login", response_model=LoginResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    # Lógica de autenticación
```

#### 2. **SQLAlchemy**
- **¿Qué es?** Un ORM (Object-Relational Mapper) que permite interactuar con bases de datos usando objetos Python.
- **¿Por qué se usó?** Simplifica las operaciones de base de datos sin escribir SQL directamente.
- **Cómo funciona en el proyecto:**
  - Define el modelo `User` como una clase Python
  - Crea y gestiona la tabla `users` automáticamente
  - Permite hacer queries como `db.query(User).filter(...)`

```python
# Ejemplo de modelo en models.py
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True)
    hashed_password = Column(String(255))
```

#### 3. **SQLite**
- **¿Qué es?** Una base de datos relacional ligera que guarda los datos en un solo archivo.
- **¿Por qué se usó?** No requiere instalación de servidor, ideal para desarrollo y proyectos pequeños.
- **Cómo funciona en el proyecto:**
  - Se crea automáticamente el archivo `auth.db`
  - Almacena la tabla `users` con los datos de los usuarios

#### 4. **Pydantic**
- **¿Qué es?** Una librería de validación de datos usando type hints de Python.
- **¿Por qué se usó?** FastAPI lo usa internamente para validar requests y responses.
- **Cómo funciona en el proyecto:**
  - Define esquemas como `UserLogin`, `LoginResponse`
  - Valida automáticamente que los datos recibidos sean correctos
  - Serializa las respuestas a JSON

```python
# Ejemplo de schema en schemas.py
class UserLogin(BaseModel):
    username: str
    password: str
```

#### 5. **Passlib (con sha256_crypt)**
- **¿Qué es?** Una librería para hashing seguro de contraseñas.
- **¿Por qué se usó?** Las contraseñas nunca deben guardarse en texto plano.
- **Cómo funciona en el proyecto:**
  - `hash_password()`: Convierte "admin123" → "$5$rounds=535000$..."
  - `verify_password()`: Compara la contraseña ingresada con el hash guardado

```python
# Ejemplo en security.py
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)
```

#### 6. **Uvicorn**
- **¿Qué es?** Un servidor ASGI de alto rendimiento para ejecutar aplicaciones FastAPI.
- **¿Por qué se usó?** Es el servidor recomendado para FastAPI, soporta recarga automática.
- **Cómo funciona en el proyecto:**
  - Comando: `python -m uvicorn app.main:app --reload --port 8000`
  - `--reload`: Reinicia automáticamente al detectar cambios en el código

---

### 🎨 FRONTEND

#### 1. **Astro**
- **¿Qué es?** Un framework web moderno para construir sitios rápidos con menos JavaScript.
- **¿Por qué se usó?** Genera HTML estático, es rápido y soporta múltiples frameworks.
- **Cómo funciona en el proyecto:**
  - Los archivos `.astro` combinan HTML, CSS y JavaScript
  - Genera páginas estáticas optimizadas
  - El script de autenticación se ejecuta en el cliente

```astro
<!-- Ejemplo de página Astro -->
---
import Layout from '../layouts/Layout.astro';
---
<Layout title="Login">
  <form id="loginForm">
    <!-- Contenido -->
  </form>
</Layout>

<script>
  // JavaScript del cliente
</script>
```

#### 2. **Tailwind CSS**
- **¿Qué es?** Un framework CSS de utilidades que permite diseñar directamente en el HTML.
- **¿Por qué se usó?** Desarrollo rápido, diseño responsivo, sin escribir CSS personalizado.
- **Cómo funciona en el proyecto:**
  - Clases como `bg-blue-500`, `rounded-xl`, `hover:scale-105`
  - Diseño responsivo con `md:`, `lg:`
  - Animaciones con `animate-bounce`, `transition-all`

```html
<!-- Ejemplo de uso de Tailwind -->
<button class="w-full py-3 px-4 bg-gradient-to-r from-blue-500 to-purple-600 
               text-white font-semibold rounded-xl hover:from-blue-600 
               transform hover:scale-[1.02] transition-all duration-200">
  Iniciar Sesión
</button>
```

#### 3. **TypeScript**
- **¿Qué es?** Un superset de JavaScript que añade tipos estáticos.
- **¿Por qué se usó?** Detecta errores antes de ejecutar, mejor autocompletado en el editor.
- **Cómo funciona en el proyecto:**
  - Define interfaces como `LoginCredentials`, `LoginResponse`
  - Tipado en funciones del servicio de autenticación

```typescript
// Ejemplo en authService.ts
export interface LoginCredentials {
  username: string;
  password: string;
}

export async function login(credentials: LoginCredentials): Promise<LoginResponse> {
  // ...
}
```

#### 4. **Fetch API**
- **¿Qué es?** API nativa del navegador para hacer peticiones HTTP.
- **¿Por qué se usó?** Es estándar, no requiere librerías externas, soporta Promises.
- **Cómo funciona en el proyecto:**
  - Hace peticiones POST al backend (`/login`, `/seed`)
  - Envía y recibe datos en formato JSON

```typescript
// Ejemplo de fetch en authService.ts
const response = await fetch('http://localhost:8000/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(credentials),
});
```

#### 5. **LocalStorage**
- **¿Qué es?** Almacenamiento web del navegador para guardar datos persistentes.
- **¿Por qué se usó?** Mantener la sesión del usuario entre recargas de página.
- **Cómo funciona en el proyecto:**
  - Guarda el token de autenticación y el username
  - Permite verificar si el usuario está autenticado

```typescript
// Ejemplo de uso
localStorage.setItem('authToken', token);
localStorage.getItem('authToken');
localStorage.removeItem('authToken');
```

---

## Backend - Detalle Técnico

### Archivo: `database.py`
Configura la conexión a SQLite usando SQLAlchemy.

```python
SQLALCHEMY_DATABASE_URL = "sqlite:///./auth.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()
```

### Archivo: `models.py`
Define la estructura de la tabla `users`.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | Integer | Clave primaria autoincremental |
| username | String(50) | Nombre de usuario único |
| hashed_password | String(255) | Contraseña hasheada |

### Archivo: `schemas.py`
Define los esquemas de validación:

| Schema | Uso |
|--------|-----|
| UserCreate | Crear nuevo usuario |
| UserLogin | Datos de login |
| UserResponse | Respuesta sin password |
| LoginResponse | Respuesta del login |
| MessageResponse | Mensajes genéricos |

### Archivo: `security.py`
Funciones de seguridad:

| Función | Descripción |
|---------|-------------|
| `hash_password(password)` | Hashea una contraseña |
| `verify_password(plain, hashed)` | Verifica contraseña |
| `generate_token()` | Genera token aleatorio |

### Archivo: `main.py`
Endpoints de la API:

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/` | Mensaje de bienvenida |
| POST | `/seed` | Crear usuario demo |
| POST | `/register` | Registrar usuario |
| POST | `/login` | Autenticar usuario |
| GET | `/users` | Listar usuarios |

---

## Frontend - Detalle Técnico

### Archivo: `api.ts`
Configuración centralizada de URLs.

```typescript
export const API_BASE_URL = 'http://localhost:8000';
export const AUTH_ENDPOINTS = {
  login: `${API_BASE_URL}/login`,
  seed: `${API_BASE_URL}/seed`,
};
```

### Archivo: `authService.ts`
Servicio que maneja toda la lógica de autenticación:

| Función | Descripción |
|---------|-------------|
| `login(credentials)` | Envía credenciales al backend |
| `seedUser()` | Crea usuario demo |
| `setAuthToken(token)` | Guarda token en localStorage |
| `getAuthToken()` | Obtiene token guardado |
| `isAuthenticated()` | Verifica si hay sesión activa |
| `logout()` | Cierra sesión |

### Archivo: `index.astro` (Login)
- Formulario con campos usuario y contraseña
- Botón para crear usuario demo
- Validación de errores
- Redirección a `/welcome` al autenticarse

### Archivo: `welcome.astro` (Bienvenida)
- Página protegida (requiere autenticación)
- Muestra nombre de usuario
- Muestra token de sesión
- Botón para cerrar sesión

---

## Flujo de Autenticación

```
1. Usuario abre http://localhost:4321
           │
           ▼
2. ¿Existe usuario demo? ──NO──► Clic "Crear Usuario Demo"
           │                            │
           │                            ▼
           │                     POST /seed
           │                            │
           │                            ▼
           │                     Usuario creado en DB
           │                            │
           ▼                            │
3. Ingresa credenciales ◄───────────────┘
           │
           ▼
4. Clic "Iniciar Sesión"
           │
           ▼
5. POST /login con {username, password}
           │
           ▼
6. Backend verifica contraseña
           │
     ┌─────┴─────┐
     │           │
   ERROR      ÉXITO
     │           │
     ▼           ▼
7. Muestra    Genera token
   error      Guarda en localStorage
              Redirige a /welcome
                   │
                   ▼
8. Página welcome verifica isAuthenticated()
           │
     ┌─────┴─────┐
     │           │
   FALSE      TRUE
     │           │
     ▼           ▼
  Redirige    Muestra página
  a login     de bienvenida
```

---

## Guía de Instalación

### Requisitos Previos
- Python 3.8 o superior
- Node.js 18 o superior
- npm

### Paso 1: Clonar/Descargar el proyecto
```powershell
cd C:\auth-system
```

### Paso 2: Configurar Backend
```powershell
cd backend
pip install -r requirements.txt
```

### Paso 3: Iniciar Backend
```powershell
python -m uvicorn app.main:app --reload --port 8000
```

### Paso 4: Configurar Frontend (nueva terminal)
```powershell
cd C:\auth-system\frontend
npm install
```

### Paso 5: Iniciar Frontend
```powershell
npm run dev
```

### Paso 6: Usar la aplicación
1. Abrir `http://localhost:4321`
2. Clic en "Crear Usuario Demo"
3. Iniciar sesión con `admin` / `admin123`

---

## 📖 Recursos Adicionales

- [Documentación FastAPI](https://fastapi.tiangolo.com/)
- [Documentación SQLAlchemy](https://docs.sqlalchemy.org/)
- [Documentación Astro](https://docs.astro.build/)
- [Documentación Tailwind CSS](https://tailwindcss.com/docs)
- [API Swagger del proyecto](http://localhost:8000/docs)

---

*Documentación creada para el proyecto de Sistema de Autenticación - 2026*
