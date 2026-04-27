# Sistema de Gestión de Veterinarias

Sistema completo para gestión de veterinarias con autenticación JWT y CRUD de clientes. Desarrollado con **FastAPI** (Backend) y **Astro + Tailwind CSS** (Frontend).

## 📁 Estructura del Proyecto

```
auth-system/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # Endpoints de la API
│   │   ├── database.py      # Configuración SQLite/SQLAlchemy
│   │   ├── models.py        # Modelos: Veterinaria, Cliente
│   │   ├── schemas.py       # Schemas Pydantic
│   │   └── security.py      # JWT y hashing de contraseñas
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── config/
    │   │   └── api.ts           # Configuración de la API
    │   ├── services/
    │   │   ├── authService.ts   # Servicio de autenticación
    │   │   └── clienteService.ts # CRUD de clientes
    │   ├── layouts/
    │   │   └── Layout.astro
    │   └── pages/
    │       ├── index.astro      # Página de Login
    │       ├── registro.astro   # Registro de Veterinaria
    │       └── dashboard.astro  # Panel de gestión de clientes
    └── package.json
```

## 📊 Modelos de Datos

### Veterinaria
| Campo | Tipo | Descripción |
|-------|------|-------------|
| nombre | string | Nombre de la veterinaria |
| telefono | string | Teléfono de contacto |
| direccion | string | Dirección física |
| email | string | Email (único, usado para login) |
| password | string | Contraseña hasheada |

### Cliente
| Campo | Tipo | Descripción |
|-------|------|-------------|
| **Dueño** | | |
| nombre_dueno | string | Nombre del dueño |
| telefono_dueno | string | Teléfono del dueño |
| email_dueno | string | Email del dueño (opcional) |
| direccion_dueno | string | Dirección del dueño (opcional) |
| **Mascota** | | |
| nombre_mascota | string | Nombre de la mascota |
| especie | string | Perro, Gato, Ave, etc. |
| raza | string | Raza (opcional) |
| edad | string | Edad (opcional) |
| peso | string | Peso (opcional) |
| notas | text | Notas adicionales (opcional) |

## 🚀 Instalación y Ejecución

### Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

El backend estará disponible en: `http://localhost:8000`

Documentación de la API: `http://localhost:8000/docs`

### Frontend (Astro)

```bash
cd frontend
npm install
npm run dev
```

El frontend estará disponible en: `http://localhost:4321`

## 📡 API Endpoints

### Veterinarias (Autenticación)
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| POST | `/veterinarias/registro` | Registrar nueva veterinaria |
| POST | `/veterinarias/login` | Login (retorna JWT) |
| GET | `/veterinarias/me` | Obtener veterinaria actual |

### Clientes (Requieren autenticación Bearer)
| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/clientes` | Listar todos los clientes |
| POST | `/clientes` | Crear nuevo cliente |
| GET | `/clientes/{id}` | Obtener cliente por ID |
| PUT | `/clientes/{id}` | Actualizar cliente |
| DELETE | `/clientes/{id}` | Eliminar cliente |

### Ejemplo de uso con cURL

```bash
# Registrar veterinaria
curl -X POST "http://localhost:8000/veterinarias/registro" \
  -H "Content-Type: application/json" \
  -d '{"nombre": "Vet El Amigo", "telefono": "555-1234", "direccion": "Av. Principal 123", "email": "vet@ejemplo.com", "password": "123456"}'

# Login
curl -X POST "http://localhost:8000/veterinarias/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "vet@ejemplo.com", "password": "123456"}'

# Crear cliente (usar token del login)
curl -X POST "http://localhost:8000/clientes" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"nombre_dueno": "Juan", "telefono_dueno": "555-0000", "nombre_mascota": "Firulais", "especie": "Perro"}'
```

## 🛠️ Tecnologías

### Backend
- **FastAPI** - Framework web moderno
- **SQLAlchemy** - ORM para Python
- **SQLite** - Base de datos
- **PyJWT** - Tokens JWT
- **Passlib** - Hashing de contraseñas

### Frontend
- **Astro** - Framework web
- **Tailwind CSS** - Estilos
- **TypeScript** - Tipado estático

## 🔒 Seguridad

- Contraseñas hasheadas con SHA256
- Autenticación mediante JWT (24h de expiración)
- CORS configurado para orígenes permitidos
- Cada veterinaria solo accede a sus propios clientes
