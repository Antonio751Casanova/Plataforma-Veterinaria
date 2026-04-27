from fastapi import FastAPI, Depends, HTTPException, status, Header
from typing import List, Optional
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import uuid

from .database import engine, get_db, Base
from .models import Veterinaria, Usuario, Cliente, Mascota, Bitacora, Cita, ListaEspera, Notificacion
from .schemas import (
    VeterinariaCreate, VeterinariaLogin, VeterinariaResponse, LoginResponse,
    ClienteCreate, ClienteUpdate, ClienteResponse, MessageResponse,
    MascotaCreate, MascotaUpdate, MascotaResponse, MascotaConDuenoResponse,
    BitacoraCreate, BitacoraResponse,
    CitaCreate, CitaUpdate, CitaResponse, CitaConDetallesResponse,
    CitaConfirmacionPublicResponse,
    NotificacionCreate, NotificacionResponse,
    UsuarioCreate, UsuarioResponse,
    ListaEsperaCreate, ListaEsperaUpdate, ListaEsperaResponse
)
from .security import hash_password, verify_password, create_token, verify_token
from datetime import datetime, timedelta

# Create database tables
Base.metadata.create_all(bind=engine)


def _ensure_migrations():
    """Guard de startup: verifica que las migraciones necesarias existen."""
    import sqlite3
    import os
    db_path = os.path.join(os.path.dirname(__file__), "..", "auth.db")
    conn = sqlite3.connect(db_path)
    cita_cols = [r[1] for r in conn.execute("PRAGMA table_info(citas)").fetchall()]
    notif_cols = [r[1] for r in conn.execute("PRAGMA table_info(notificaciones)").fetchall()]
    lista_exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='lista_espera'"
    ).fetchone() is not None
    lista_cols = [r[1] for r in conn.execute("PRAGMA table_info(lista_espera)").fetchall()] if lista_exists else []
    if cita_cols and "duracion_minutos" not in cita_cols:
        conn.execute("ALTER TABLE citas ADD COLUMN duracion_minutos INTEGER NOT NULL DEFAULT 60")
        conn.commit()
    if notif_cols and "destinatario_usuario_id" not in notif_cols:
        conn.execute("ALTER TABLE notificaciones ADD COLUMN destinatario_usuario_id INTEGER")
        conn.commit()
    if lista_cols and "hora_inicio_preferida" not in lista_cols:
        conn.execute("ALTER TABLE lista_espera ADD COLUMN hora_inicio_preferida INTEGER")
        conn.commit()
    if lista_cols and "hora_fin_preferida" not in lista_cols:
        conn.execute("ALTER TABLE lista_espera ADD COLUMN hora_fin_preferida INTEGER")
        conn.commit()
    conn.close()
    if cita_cols and "confirmation_token" not in cita_cols:
        raise RuntimeError(
            "Migración requerida. Ejecuta: python migrate_confirmation_token.py"
        )

_ensure_migrations()

app = FastAPI(
    title="Sistema de Veterinarias API",
    description="API para gestión de veterinarias, clientes y mascotas",
    version="3.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4321",
        "http://localhost:3000",
        "http://127.0.0.1:4321",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Auth Dependencies ====================

class CurrentUser:
    """Contenedor con datos del usuario autenticado"""
    def __init__(self, usuario: Usuario, veterinaria: Veterinaria):
        self.usuario = usuario
        self.veterinaria = veterinaria
        self.veterinaria_id = veterinaria.id
        self.rol = usuario.rol
        self.usuario_id = usuario.id


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> CurrentUser:
    """Obtener usuario actual desde el token JWT"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token no proporcionado"
        )

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )

    usuario = db.query(Usuario).filter(
        Usuario.id == payload["usuario_id"],
        Usuario.activo == 1
    ).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo"
        )

    veterinaria = db.query(Veterinaria).filter(
        Veterinaria.id == payload["veterinaria_id"]
    ).first()
    if not veterinaria:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Veterinaria no encontrada"
        )

    return CurrentUser(usuario=usuario, veterinaria=veterinaria)


def require_role(*roles: str):
    """Factory de dependencia que verifica el rol del usuario"""
    def _checker(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado. Se requiere rol: {', '.join(roles)}"
            )
        return current
    return _checker


# ==================== Root ====================

@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Sistema de Veterinarias API v3.0 - Bienvenido!"}


# ==================== Veterinaria / Auth Endpoints ====================

@app.post("/veterinarias/registro", response_model=VeterinariaResponse, tags=["Auth"])
def registrar_veterinaria(data: VeterinariaCreate, db: Session = Depends(get_db)):
    """Registrar una nueva veterinaria y su primer usuario (secretaria)"""
    existing = db.query(Veterinaria).filter(Veterinaria.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado"
        )

    hashed_pwd = hash_password(data.password)
    nueva_veterinaria = Veterinaria(
        nombre=data.nombre,
        telefono=data.telefono,
        direccion=data.direccion,
        email=data.email,
        hashed_password=hashed_pwd
    )
    db.add(nueva_veterinaria)
    db.flush()  # Obtener ID sin commit

    # Crear usuario inicial con rol secretaria usando las mismas credenciales
    primer_usuario = Usuario(
        nombre=data.nombre,
        email=data.email,
        hashed_password=hashed_pwd,
        rol="secretaria",
        activo=1,
        veterinaria_id=nueva_veterinaria.id
    )
    db.add(primer_usuario)
    db.commit()
    db.refresh(nueva_veterinaria)

    return nueva_veterinaria


@app.post("/veterinarias/login", response_model=LoginResponse, tags=["Auth"])
def login_veterinaria(credentials: VeterinariaLogin, db: Session = Depends(get_db)):
    """Login unificado: busca primero en usuarios, si no en veterinarias (compatibilidad)"""
    # Buscar en tabla usuarios
    usuario = db.query(Usuario).filter(
        Usuario.email == credentials.email,
        Usuario.activo == 1
    ).first()

    if usuario and verify_password(credentials.password, usuario.hashed_password):
        veterinaria = db.query(Veterinaria).filter(
            Veterinaria.id == usuario.veterinaria_id
        ).first()
        token = create_token(usuario.id, veterinaria.id, usuario.rol)
        return LoginResponse(
            success=True,
            message="Login exitoso",
            token=token,
            veterinaria=VeterinariaResponse.model_validate(veterinaria),
            usuario=UsuarioResponse.model_validate(usuario)
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Email o contraseña incorrectos"
    )


@app.get("/veterinarias/me", response_model=VeterinariaResponse, tags=["Auth"])
def obtener_veterinaria_actual(current: CurrentUser = Depends(get_current_user)):
    return current.veterinaria


# ==================== Usuarios Endpoints ====================

@app.get("/usuarios", response_model=List[UsuarioResponse], tags=["Usuarios"])
def listar_usuarios(current: CurrentUser = Depends(require_role("secretaria")),
                    db: Session = Depends(get_db)):
    """Listar todos los usuarios de la veterinaria (solo secretaria)"""
    return db.query(Usuario).filter(
        Usuario.veterinaria_id == current.veterinaria_id
    ).order_by(Usuario.id.asc()).all()


@app.post("/usuarios", response_model=UsuarioResponse, tags=["Usuarios"])
def crear_usuario(data: UsuarioCreate,
                  current: CurrentUser = Depends(require_role("secretaria")),
                  db: Session = Depends(get_db)):
    """Crear nuevo usuario bajo la veterinaria (solo secretaria)"""
    if data.rol not in ("veterinario", "secretaria"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rol inválido. Debe ser 'veterinario' o 'secretaria'"
        )

    existing = db.query(Usuario).filter(Usuario.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está en uso"
        )

    nuevo = Usuario(
        nombre=data.nombre,
        email=data.email,
        hashed_password=hash_password(data.password),
        rol=data.rol,
        activo=1,
        veterinaria_id=current.veterinaria_id
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


@app.put("/usuarios/{usuario_id}", response_model=UsuarioResponse, tags=["Usuarios"])
def actualizar_usuario(usuario_id: int, data: UsuarioCreate,
                       current: CurrentUser = Depends(require_role("secretaria")),
                       db: Session = Depends(get_db)):
    """Actualizar usuario (solo secretaria)"""
    usuario = db.query(Usuario).filter(
        Usuario.id == usuario_id,
        Usuario.veterinaria_id == current.veterinaria_id
    ).first()
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")

    usuario.nombre = data.nombre
    usuario.email = data.email
    usuario.rol = data.rol
    if data.password:
        usuario.hashed_password = hash_password(data.password)
    db.commit()
    db.refresh(usuario)
    return usuario


@app.delete("/usuarios/{usuario_id}", response_model=MessageResponse, tags=["Usuarios"])
def eliminar_usuario(usuario_id: int,
                     current: CurrentUser = Depends(require_role("secretaria")),
                     db: Session = Depends(get_db)):
    """Eliminar/desactivar usuario (solo secretaria, no puede eliminarse a sí mismo)"""
    if usuario_id == current.usuario_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes eliminar tu propio usuario"
        )
    usuario = db.query(Usuario).filter(
        Usuario.id == usuario_id,
        Usuario.veterinaria_id == current.veterinaria_id
    ).first()
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")

    usuario.activo = 0
    db.commit()
    return MessageResponse(success=True, message="Usuario desactivado exitosamente")


# ==================== Cliente Endpoints (CRUD) ====================

@app.post("/clientes", response_model=ClienteResponse, tags=["Clientes"])
def crear_cliente(
    cliente: ClienteCreate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    nuevo_cliente = Cliente(**cliente.model_dump(), veterinaria_id=current.veterinaria_id)
    db.add(nuevo_cliente)
    db.commit()
    db.refresh(nuevo_cliente)
    return nuevo_cliente


@app.get("/clientes", response_model=List[ClienteResponse], tags=["Clientes"])
def listar_clientes(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    clientes = db.query(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    ).order_by(Cliente.id.desc()).all()

    result = []
    for cliente in clientes:
        pet_count = db.query(Mascota).filter(Mascota.cliente_id == cliente.id).count()
        result.append({
            "id": cliente.id,
            "nombre": cliente.nombre,
            "telefono": cliente.telefono,
            "email": cliente.email,
            "direccion": cliente.direccion,
            "fecha_creacion": cliente.fecha_creacion,
            "veterinaria_id": cliente.veterinaria_id,
            "total_mascotas": pet_count
        })
    return result


@app.get("/clientes/{cliente_id}", response_model=ClienteResponse, tags=["Clientes"])
def obtener_cliente(
    cliente_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cliente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    pet_count = db.query(Mascota).filter(Mascota.cliente_id == cliente.id).count()
    return {
        "id": cliente.id, "nombre": cliente.nombre, "telefono": cliente.telefono,
        "email": cliente.email, "direccion": cliente.direccion,
        "fecha_creacion": cliente.fecha_creacion,
        "veterinaria_id": cliente.veterinaria_id, "total_mascotas": pet_count
    }


@app.put("/clientes/{cliente_id}", response_model=ClienteResponse, tags=["Clientes"])
def actualizar_cliente(
    cliente_id: int,
    datos: ClienteUpdate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cliente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    for field, value in datos.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(cliente, field, value)
    db.commit()
    db.refresh(cliente)
    return cliente


@app.delete("/clientes/{cliente_id}", response_model=MessageResponse, tags=["Clientes"])
def eliminar_cliente(
    cliente_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cliente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    db.delete(cliente)
    db.commit()
    return MessageResponse(success=True, message="Cliente eliminado exitosamente")


# ==================== Mascota Endpoints (CRUD) ====================

@app.post("/clientes/{cliente_id}/mascotas", response_model=MascotaResponse, tags=["Mascotas"])
def crear_mascota(
    cliente_id: int,
    mascota: MascotaCreate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cliente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    nueva_mascota = Mascota(**mascota.model_dump(), cliente_id=cliente_id)
    db.add(nueva_mascota)
    db.commit()
    db.refresh(nueva_mascota)
    return nueva_mascota


@app.get("/clientes/{cliente_id}/mascotas", response_model=List[MascotaResponse], tags=["Mascotas"])
def listar_mascotas_cliente(
    cliente_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cliente = db.query(Cliente).filter(
        Cliente.id == cliente_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cliente:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    return db.query(Mascota).filter(Mascota.cliente_id == cliente_id).order_by(Mascota.id.desc()).all()


@app.get("/mascotas", response_model=List[MascotaConDuenoResponse], tags=["Mascotas"])
def listar_todas_mascotas(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascotas = db.query(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    ).order_by(Mascota.id.desc()).all()

    return [
        MascotaConDuenoResponse(
            id=m.id, nombre=m.nombre, especie=m.especie, raza=m.raza,
            edad=m.edad, peso=m.peso, notas=m.notas,
            fecha_creacion=m.fecha_creacion, cliente_id=m.cliente_id,
            nombre_dueno=m.cliente.nombre, telefono_dueno=m.cliente.telefono
        ) for m in mascotas
    ]


@app.get("/mascotas/{mascota_id}", response_model=MascotaConDuenoResponse, tags=["Mascotas"])
def obtener_mascota(
    mascota_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    return MascotaConDuenoResponse(
        id=mascota.id, nombre=mascota.nombre, especie=mascota.especie, raza=mascota.raza,
        edad=mascota.edad, peso=mascota.peso, notas=mascota.notas,
        fecha_creacion=mascota.fecha_creacion, cliente_id=mascota.cliente_id,
        nombre_dueno=mascota.cliente.nombre, telefono_dueno=mascota.cliente.telefono
    )


@app.put("/mascotas/{mascota_id}", response_model=MascotaResponse, tags=["Mascotas"])
def actualizar_mascota(
    mascota_id: int,
    datos: MascotaUpdate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    for field, value in datos.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(mascota, field, value)
    db.commit()
    db.refresh(mascota)
    return mascota


@app.delete("/mascotas/{mascota_id}", response_model=MessageResponse, tags=["Mascotas"])
def eliminar_mascota(
    mascota_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    db.delete(mascota)
    db.commit()
    return MessageResponse(success=True, message="Mascota eliminada exitosamente")


# ==================== Bitacora Endpoints ====================

@app.post("/mascotas/{mascota_id}/bitacora", response_model=BitacoraResponse, tags=["Bitácora"])
def crear_entrada_bitacora(
    mascota_id: int,
    entrada: BitacoraCreate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    nueva_entrada = Bitacora(**entrada.model_dump(), mascota_id=mascota_id)
    db.add(nueva_entrada)
    db.commit()
    db.refresh(nueva_entrada)
    return nueva_entrada


@app.get("/mascotas/{mascota_id}/bitacora", response_model=List[BitacoraResponse], tags=["Bitácora"])
def listar_bitacora(
    mascota_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    return db.query(Bitacora).filter(
        Bitacora.mascota_id == mascota_id
    ).order_by(Bitacora.fecha.desc()).all()


@app.delete("/mascotas/{mascota_id}/bitacora/{entrada_id}", response_model=MessageResponse, tags=["Bitácora"])
def eliminar_entrada_bitacora(
    mascota_id: int,
    entrada_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    entrada = db.query(Bitacora).filter(
        Bitacora.id == entrada_id,
        Bitacora.mascota_id == mascota_id
    ).first()
    if not entrada:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entrada de bitácora no encontrada")

    db.delete(entrada)
    db.commit()
    return MessageResponse(success=True, message="Entrada de bitácora eliminada exitosamente")


# ==================== Citas Endpoints ====================

def _build_cita_response(cita: Cita) -> CitaConDetallesResponse:
    mascota = cita.mascota
    cliente = mascota.cliente
    vet_nombre = cita.veterinario_asignado.nombre if cita.veterinario_asignado else None
    return CitaConDetallesResponse(
        id=cita.id,
        fecha_hora=cita.fecha_hora,
        duracion_minutos=cita.duracion_minutos,
        tipo_atencion=cita.tipo_atencion,
        descripcion=cita.descripcion,
        tratamiento=cita.tratamiento,
        medicamento=cita.medicamento,
        costo=cita.costo,
        estado=cita.estado,
        mascota_id=cita.mascota_id,
        recordatorio_whatsapp_enviado=cita.recordatorio_whatsapp_enviado,
        recordatorio_email_enviado=cita.recordatorio_email_enviado,
        fecha_creacion=cita.fecha_creacion,
        nombre_mascota=mascota.nombre,
        especie_mascota=mascota.especie,
        nombre_cliente=cliente.nombre,
        telefono_cliente=cliente.telefono,
        email_cliente=cliente.email,
        confirmation_token=cita.confirmation_token,
        veterinario_asignado_id=cita.veterinario_asignado_id,
        nombre_veterinario_asignado=vet_nombre
    )


def _build_lista_espera_response(item: ListaEspera) -> ListaEsperaResponse:
    mascota = item.mascota
    cliente = mascota.cliente
    vet_nombre = item.preferencia_veterinario.nombre if item.preferencia_veterinario else None
    return ListaEsperaResponse(
        id=item.id,
        tipo_atencion=item.tipo_atencion,
        duracion_minutos=item.duracion_minutos,
        prioridad=item.prioridad,
        hora_inicio_preferida=item.hora_inicio_preferida,
        hora_fin_preferida=item.hora_fin_preferida,
        notas=item.notas,
        preferencia_veterinario_id=item.preferencia_veterinario_id,
        mascota_id=item.mascota_id,
        veterinaria_id=item.veterinaria_id,
        estado=item.estado,
        fecha_creacion=item.fecha_creacion,
        nombre_mascota=mascota.nombre,
        especie_mascota=mascota.especie,
        nombre_cliente=cliente.nombre,
        telefono_cliente=cliente.telefono,
        preferencia_veterinario_nombre=vet_nombre
    )


def _score_waitlist_candidate(db: Session, item: ListaEspera, cita: Cita) -> int:
    """Puntaje simple para sugerencias automáticas cuando se libera un hueco."""
    score = 0

    if item.tipo_atencion.strip().lower() == cita.tipo_atencion.strip().lower():
        score += 40

    duracion_item = item.duracion_minutos or 60
    duracion_cita = cita.duracion_minutos or 60
    if duracion_item <= duracion_cita:
        score += 25
    else:
        score -= min(20, duracion_item - duracion_cita)

    if item.preferencia_veterinario_id and item.preferencia_veterinario_id == cita.veterinario_asignado_id:
        score += 20

    if item.hora_inicio_preferida is not None and item.hora_fin_preferida is not None:
        cita_hour = cita.fecha_hora.hour
        if item.hora_inicio_preferida <= cita_hour <= item.hora_fin_preferida:
            score += 15
        else:
            score -= 8

    score += max(-20, min(20, int(item.prioridad or 0) * 4))

    edad_horas = (datetime.utcnow() - item.fecha_creacion).total_seconds() / 3600
    score += min(20, int(edad_horas // 24))

    no_show_count = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == item.veterinaria_id,
        Cita.mascota_id == item.mascota_id,
        Cita.estado == "rechazado",
        Cita.fecha_hora <= datetime.utcnow(),
        Cita.fecha_hora >= (datetime.utcnow() - timedelta(days=90))
    ).count()
    score -= min(15, no_show_count * 5)

    return score


def _generar_sugerencias_lista_espera(
    db: Session,
    veterinaria_id: int,
    cita_cancelada: Cita,
    max_sugerencias: int = 3
):
    candidatos = db.query(ListaEspera).join(Mascota).join(Cliente).filter(
        ListaEspera.veterinaria_id == veterinaria_id,
        ListaEspera.estado == "activa",
        Cliente.veterinaria_id == veterinaria_id
    ).all()

    if not candidatos:
        return

    ranking = sorted(
        ((item, _score_waitlist_candidate(db, item, cita_cancelada)) for item in candidatos),
        key=lambda tup: tup[1],
        reverse=True
    )
    top = ranking[:max_sugerencias]
    if not top:
        return

    resumen = " | ".join([
        f"LE#{item.id} {item.mascota.nombre} ({item.mascota.cliente.nombre}) p={score}"
        for item, score in top
    ])
    mensaje = (
        f"Se liberó un hueco por cancelación el {cita_cancelada.fecha_hora.strftime('%d/%m/%Y %H:%M')} "
        f"({cita_cancelada.tipo_atencion}). Sugerencias lista de espera: {resumen}"
    )
    notificacion = Notificacion(
        tipo="lista_espera_sugerencia",
        mensaje=mensaje,
        cita_id=cita_cancelada.id,
        veterinaria_id=veterinaria_id
    )
    db.add(notificacion)


def _has_pet_datetime_conflict(
    db: Session,
    veterinaria_id: int,
    mascota_id: int,
    fecha_hora: datetime,
    duracion_minutos: int,
    exclude_cita_id: Optional[int] = None
) -> bool:
    start = fecha_hora
    end = fecha_hora + timedelta(minutes=duracion_minutos)

    query = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == veterinaria_id,
        Cita.mascota_id == mascota_id,
        Cita.estado.notin_(["rechazado", "completado"])
    )
    if exclude_cita_id:
        query = query.filter(Cita.id != exclude_cita_id)
    for c in query.all():
        c_start = c.fecha_hora
        c_end = c_start + timedelta(minutes=(c.duracion_minutos or 60))
        if start < c_end and end > c_start:
            return True
    return False


@app.post("/citas", response_model=CitaResponse, tags=["Citas"])
def crear_cita(
    data: CitaCreate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Crear una nueva cita. Secretaria debe especificar veterinario_asignado_id."""
    if current.rol == "secretaria" and not data.veterinario_asignado_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La secretaria debe seleccionar un veterinario al crear una cita"
        )

    duracion = int(data.duracion_minutos or 60)
    if duracion < 15 or duracion > 480:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La duración de la cita debe estar entre 15 y 480 minutos"
        )

    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == data.mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    if _has_pet_datetime_conflict(
        db=db,
        veterinaria_id=current.veterinaria_id,
        mascota_id=data.mascota_id,
        fecha_hora=data.fecha_hora,
        duracion_minutos=duracion
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La mascota ya tiene una cita activa que se empalma con ese horario"
        )

    # Validar que el veterinario asignado pertenece a la misma veterinaria
    if data.veterinario_asignado_id:
        vet_asignado = db.query(Usuario).filter(
            Usuario.id == data.veterinario_asignado_id,
            Usuario.veterinaria_id == current.veterinaria_id,
            Usuario.rol == "veterinario"
        ).first()
        if not vet_asignado:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Veterinario asignado no válido"
            )

    nueva_cita = Cita(
        fecha_hora=data.fecha_hora,
        tipo_atencion=data.tipo_atencion,
        descripcion=data.descripcion,
        tratamiento=data.tratamiento,
        medicamento=data.medicamento,
        costo=data.costo,
        duracion_minutos=duracion,
        estado=data.estado or "pendiente",
        mascota_id=data.mascota_id,
        veterinario_asignado_id=data.veterinario_asignado_id,
        confirmation_token=str(uuid.uuid4())
    )
    db.add(nueva_cita)
    db.commit()
    db.refresh(nueva_cita)

    # Notificación de recordatorio
    fecha_recordatorio = data.fecha_hora - timedelta(days=1)
    if fecha_recordatorio > datetime.now():
        notificacion = Notificacion(
            tipo="recordatorio_cita",
            mensaje=f"Recordar enviar recordatorio de cita para {mascota.nombre} programada para {data.fecha_hora.strftime('%d/%m/%Y %H:%M')}",
            cita_id=nueva_cita.id,
            veterinaria_id=current.veterinaria_id
        )
        db.add(notificacion)

    # Notificación de asignación al veterinario
    if nueva_cita.veterinario_asignado_id:
        vet = db.query(Usuario).filter(Usuario.id == nueva_cita.veterinario_asignado_id).first()
        if vet:
            asignacion = Notificacion(
                tipo="cita_asignada",
                mensaje=(
                    f"Nueva cita asignada: {mascota.nombre} ({mascota.cliente.nombre}) - "
                    f"{data.fecha_hora.strftime('%d/%m/%Y %H:%M')} · {data.tipo_atencion}"
                ),
                cita_id=nueva_cita.id,
                veterinaria_id=current.veterinaria_id,
                destinatario_usuario_id=vet.id
            )
            db.add(asignacion)

    db.commit()

    return nueva_cita


@app.get("/citas", response_model=List[CitaConDetallesResponse], tags=["Citas"])
def listar_citas(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Secretaria: ve todas las citas de la veterinaria.
    Veterinario: solo sus citas futuras asignadas.
    """
    query = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    )

    if current.rol == "veterinario":
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(
            Cita.veterinario_asignado_id == current.usuario_id,
            Cita.fecha_hora >= today_start
        )

    citas = query.order_by(Cita.fecha_hora.asc()).all()
    return [_build_cita_response(c) for c in citas]


@app.get("/citas/confirmar", response_model=CitaConfirmacionPublicResponse, tags=["Citas Públicas"])
def confirmar_cita_publica(token: str, db: Session = Depends(get_db)):
    """Confirmar una cita mediante token público."""
    cita = db.query(Cita).filter(Cita.confirmation_token == token).first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enlace de confirmación inválido o expirado")

    if cita.fecha_hora < datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Esta cita ya pasó y no puede ser modificada")

    mascota = cita.mascota
    cliente = mascota.cliente

    for estado_actual, msg in [
        ("completado", "Esta cita ya fue completada y no puede ser modificada"),
        ("confirmado", "Esta cita ya fue confirmada previamente"),
        ("rechazado", "Esta cita ya fue rechazada previamente"),
    ]:
        if cita.estado == estado_actual:
            return CitaConfirmacionPublicResponse(
                id=cita.id, estado=cita.estado, fecha_hora=cita.fecha_hora,
                tipo_atencion=cita.tipo_atencion, nombre_mascota=mascota.nombre,
                nombre_cliente=cliente.nombre, message=msg
            )

    cita.estado = "confirmado"
    db.commit()
    return CitaConfirmacionPublicResponse(
        id=cita.id, estado=cita.estado, fecha_hora=cita.fecha_hora,
        tipo_atencion=cita.tipo_atencion, nombre_mascota=mascota.nombre,
        nombre_cliente=cliente.nombre, message="¡Cita confirmada exitosamente! Te esperamos."
    )


@app.get("/citas/rechazar", response_model=CitaConfirmacionPublicResponse, tags=["Citas Públicas"])
def rechazar_cita_publica(token: str, db: Session = Depends(get_db)):
    """Rechazar/cancelar una cita mediante token público."""
    cita = db.query(Cita).filter(Cita.confirmation_token == token).first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enlace de cancelación inválido o expirado")

    if cita.fecha_hora < datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Esta cita ya pasó y no puede ser modificada")

    mascota = cita.mascota
    cliente = mascota.cliente

    if cita.estado in ("rechazado", "completado"):
        return CitaConfirmacionPublicResponse(
            id=cita.id, estado=cita.estado, fecha_hora=cita.fecha_hora,
            tipo_atencion=cita.tipo_atencion, nombre_mascota=mascota.nombre,
            nombre_cliente=cliente.nombre, message="Esta cita ya fue procesada previamente"
        )
    if cita.estado == "confirmado":
        return CitaConfirmacionPublicResponse(
            id=cita.id, estado=cita.estado, fecha_hora=cita.fecha_hora,
            tipo_atencion=cita.tipo_atencion, nombre_mascota=mascota.nombre,
            nombre_cliente=cliente.nombre,
            message="Esta cita ya fue confirmada. Contacta a la veterinaria si deseas cancelarla."
        )

    cita.estado = "rechazado"
    db.commit()
    return CitaConfirmacionPublicResponse(
        id=cita.id, estado=cita.estado, fecha_hora=cita.fecha_hora,
        tipo_atencion=cita.tipo_atencion, nombre_mascota=mascota.nombre,
        nombre_cliente=cliente.nombre,
        message="Cita cancelada. Lamentamos no poder atenderte en esa fecha."
    )


@app.get("/citas/{cita_id}", response_model=CitaConDetallesResponse, tags=["Citas"])
def obtener_cita(
    cita_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cita.id == cita_id,
        Cliente.veterinaria_id == current.veterinaria_id
    )
    if current.rol == "veterinario":
        query = query.filter(Cita.veterinario_asignado_id == current.usuario_id)

    cita = query.first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita no encontrada")

    return _build_cita_response(cita)


@app.put("/citas/{cita_id}", response_model=CitaResponse, tags=["Citas"])
def actualizar_cita(
    cita_id: int,
    data: CitaUpdate,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Secretaria: puede actualizar cualquier campo.
    Veterinario: solo puede cancelar (estado=rechazado) sus propias citas.
    """
    query = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cita.id == cita_id,
        Cliente.veterinaria_id == current.veterinaria_id
    )
    if current.rol == "veterinario":
        query = query.filter(Cita.veterinario_asignado_id == current.usuario_id)

    cita = query.first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita no encontrada")

    estado_anterior = cita.estado

    # Veterinario solo puede cambiar estado
    if current.rol == "veterinario":
        if data.estado not in (None, "rechazado", "completado"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El veterinario solo puede cancelar o completar sus citas"
            )
        if data.estado:
            cita.estado = data.estado
    else:
        old_vet_id = cita.veterinario_asignado_id
        updates = data.model_dump(exclude_unset=True)
        for key, value in updates.items():
            setattr(cita, key, value)

        duracion = int(cita.duracion_minutos or 60)
        if duracion < 15 or duracion > 480:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La duración de la cita debe estar entre 15 y 480 minutos"
            )

        if _has_pet_datetime_conflict(
            db=db,
            veterinaria_id=current.veterinaria_id,
            mascota_id=cita.mascota_id,
            fecha_hora=cita.fecha_hora,
            duracion_minutos=duracion,
            exclude_cita_id=cita.id
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La mascota ya tiene una cita activa que se empalma con ese horario"
            )

        # Notificar al veterinario cuando se asigna o reasigna una cita
        new_vet_id = cita.veterinario_asignado_id
        if new_vet_id and new_vet_id != old_vet_id:
            asignacion = Notificacion(
                tipo="cita_asignada",
                mensaje=(
                    f"Se te asignó una cita: {cita.mascota.nombre} ({cita.mascota.cliente.nombre}) - "
                    f"{cita.fecha_hora.strftime('%d/%m/%Y %H:%M')} · {cita.tipo_atencion}"
                ),
                cita_id=cita.id,
                veterinaria_id=current.veterinaria_id,
                destinatario_usuario_id=new_vet_id
            )
            db.add(asignacion)

    db.commit()

    if estado_anterior != "rechazado" and cita.estado == "rechazado":
        _generar_sugerencias_lista_espera(
            db=db,
            veterinaria_id=current.veterinaria_id,
            cita_cancelada=cita
        )
        db.commit()

    db.refresh(cita)
    return cita


@app.delete("/citas/{cita_id}", response_model=MessageResponse, tags=["Citas"])
def eliminar_cita(
    cita_id: int,
    current: CurrentUser = Depends(require_role("secretaria")),
    db: Session = Depends(get_db)
):
    """Solo secretaria puede eliminar citas definitivamente."""
    cita = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cita.id == cita_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita no encontrada")

    db.query(Notificacion).filter(Notificacion.cita_id == cita_id).delete()
    db.delete(cita)
    db.commit()
    return MessageResponse(success=True, message="Cita eliminada exitosamente")


@app.put("/citas/{cita_id}/recordatorio-whatsapp", response_model=CitaResponse, tags=["Citas"])
def marcar_recordatorio_whatsapp(
    cita_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cita = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cita.id == cita_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita no encontrada")

    cita.recordatorio_whatsapp_enviado = 1
    db.commit()
    db.refresh(cita)
    return cita


@app.put("/citas/{cita_id}/recordatorio-email", response_model=CitaResponse, tags=["Citas"])
def marcar_recordatorio_email(
    cita_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cita = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cita.id == cita_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not cita:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita no encontrada")

    cita.recordatorio_email_enviado = 1
    db.commit()
    db.refresh(cita)
    return cita


# ==================== Notificaciones Endpoints ====================

@app.get("/notificaciones", response_model=List[NotificacionResponse], tags=["Notificaciones"])
def listar_notificaciones(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Notificacion).filter(
        Notificacion.veterinaria_id == current.veterinaria_id
    )
    if current.rol == "veterinario":
        query = query.filter(
            Notificacion.destinatario_usuario_id == current.usuario_id
        )
    return query.order_by(Notificacion.fecha_creacion.desc()).all()


@app.get("/notificaciones/no-leidas", response_model=List[NotificacionResponse], tags=["Notificaciones"])
def listar_notificaciones_no_leidas(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Notificacion).filter(
        Notificacion.veterinaria_id == current.veterinaria_id,
        Notificacion.leida == 0
    )
    if current.rol == "veterinario":
        query = query.filter(
            Notificacion.destinatario_usuario_id == current.usuario_id
        )
    return query.order_by(Notificacion.fecha_creacion.desc()).all()


@app.put("/notificaciones/{notificacion_id}/leer", response_model=NotificacionResponse, tags=["Notificaciones"])
def marcar_notificacion_leida(
    notificacion_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notificacion = db.query(Notificacion).filter(
        Notificacion.id == notificacion_id,
        Notificacion.veterinaria_id == current.veterinaria_id
    ).first()
    if not notificacion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificación no encontrada")

    notificacion.leida = 1
    db.commit()
    db.refresh(notificacion)
    return notificacion


@app.delete("/notificaciones/{notificacion_id}", response_model=MessageResponse, tags=["Notificaciones"])
def eliminar_notificacion(
    notificacion_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    notificacion = db.query(Notificacion).filter(
        Notificacion.id == notificacion_id,
        Notificacion.veterinaria_id == current.veterinaria_id
    ).first()
    if not notificacion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notificación no encontrada")

    db.delete(notificacion)
    db.commit()
    return MessageResponse(success=True, message="Notificación eliminada exitosamente")


# ==================== Lista de Espera Endpoints ====================

@app.post("/lista-espera", response_model=ListaEsperaResponse, tags=["Lista de Espera"])
def crear_item_lista_espera(
    data: ListaEsperaCreate,
    current: CurrentUser = Depends(require_role("secretaria")),
    db: Session = Depends(get_db)
):
    mascota = db.query(Mascota).join(Cliente).filter(
        Mascota.id == data.mascota_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not mascota:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mascota no encontrada")

    duracion = int(data.duracion_minutos or 60)
    if duracion < 15 or duracion > 480:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La duración debe estar entre 15 y 480 minutos"
        )

    if data.hora_inicio_preferida is not None and (data.hora_inicio_preferida < 0 or data.hora_inicio_preferida > 23):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La hora de inicio preferida debe estar entre 0 y 23")
    if data.hora_fin_preferida is not None and (data.hora_fin_preferida < 0 or data.hora_fin_preferida > 23):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La hora de fin preferida debe estar entre 0 y 23")
    if data.hora_inicio_preferida is not None and data.hora_fin_preferida is not None and data.hora_inicio_preferida > data.hora_fin_preferida:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La hora de inicio preferida no puede ser mayor que la hora de fin")

    preferencia_vet = None
    if data.preferencia_veterinario_id:
        preferencia_vet = db.query(Usuario).filter(
            Usuario.id == data.preferencia_veterinario_id,
            Usuario.veterinaria_id == current.veterinaria_id,
            Usuario.rol == "veterinario",
            Usuario.activo == 1
        ).first()
        if not preferencia_vet:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El veterinario de preferencia no es válido"
            )

    item = ListaEspera(
        tipo_atencion=data.tipo_atencion,
        duracion_minutos=duracion,
        prioridad=int(data.prioridad or 0),
        hora_inicio_preferida=data.hora_inicio_preferida,
        hora_fin_preferida=data.hora_fin_preferida,
        notas=data.notas,
        mascota_id=data.mascota_id,
        veterinaria_id=current.veterinaria_id,
        preferencia_veterinario_id=preferencia_vet.id if preferencia_vet else None,
        estado="activa"
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _build_lista_espera_response(item)


@app.get("/lista-espera", response_model=List[ListaEsperaResponse], tags=["Lista de Espera"])
def listar_lista_espera(
    estado: Optional[str] = None,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(ListaEspera).join(Mascota).join(Cliente).filter(
        ListaEspera.veterinaria_id == current.veterinaria_id,
        Cliente.veterinaria_id == current.veterinaria_id
    )
    if estado:
        query = query.filter(ListaEspera.estado == estado)

    items = query.order_by(ListaEspera.prioridad.desc(), ListaEspera.fecha_creacion.asc()).all()
    return [_build_lista_espera_response(item) for item in items]


@app.get("/lista-espera/{item_id}", response_model=ListaEsperaResponse, tags=["Lista de Espera"])
def obtener_item_lista_espera(
    item_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(ListaEspera).join(Mascota).join(Cliente).filter(
        ListaEspera.id == item_id,
        ListaEspera.veterinaria_id == current.veterinaria_id,
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elemento no encontrado")
    return _build_lista_espera_response(item)


@app.put("/lista-espera/{item_id}", response_model=ListaEsperaResponse, tags=["Lista de Espera"])
def actualizar_item_lista_espera(
    item_id: int,
    data: ListaEsperaUpdate,
    current: CurrentUser = Depends(require_role("secretaria")),
    db: Session = Depends(get_db)
):
    item = db.query(ListaEspera).filter(
        ListaEspera.id == item_id,
        ListaEspera.veterinaria_id == current.veterinaria_id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elemento no encontrado")

    updates = data.model_dump(exclude_unset=True)

    if "duracion_minutos" in updates:
        duracion = int(updates["duracion_minutos"] or 60)
        if duracion < 15 or duracion > 480:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La duración debe estar entre 15 y 480 minutos"
            )
        item.duracion_minutos = duracion
        updates.pop("duracion_minutos")

    if "preferencia_veterinario_id" in updates and updates["preferencia_veterinario_id"]:
        preferencia_vet = db.query(Usuario).filter(
            Usuario.id == updates["preferencia_veterinario_id"],
            Usuario.veterinaria_id == current.veterinaria_id,
            Usuario.rol == "veterinario",
            Usuario.activo == 1
        ).first()
        if not preferencia_vet:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El veterinario de preferencia no es válido"
            )

    for field_name in ("hora_inicio_preferida", "hora_fin_preferida"):
        if field_name in updates and updates[field_name] is not None:
            hour_val = int(updates[field_name])
            if hour_val < 0 or hour_val > 23:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Las horas preferidas deben estar entre 0 y 23"
                )
            updates[field_name] = hour_val

    hora_inicio_final = updates.get("hora_inicio_preferida", item.hora_inicio_preferida)
    hora_fin_final = updates.get("hora_fin_preferida", item.hora_fin_preferida)
    if hora_inicio_final is not None and hora_fin_final is not None and hora_inicio_final > hora_fin_final:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La hora de inicio preferida no puede ser mayor que la hora de fin"
        )

    for key, value in updates.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return _build_lista_espera_response(item)


@app.delete("/lista-espera/{item_id}", response_model=MessageResponse, tags=["Lista de Espera"])
def eliminar_item_lista_espera(
    item_id: int,
    current: CurrentUser = Depends(require_role("secretaria")),
    db: Session = Depends(get_db)
):
    item = db.query(ListaEspera).filter(
        ListaEspera.id == item_id,
        ListaEspera.veterinaria_id == current.veterinaria_id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elemento no encontrado")

    db.delete(item)
    db.commit()
    return MessageResponse(success=True, message="Elemento de lista de espera eliminado")


@app.post("/lista-espera/{item_id}/convertir", response_model=CitaResponse, tags=["Lista de Espera"])
def convertir_item_lista_espera_a_cita(
    item_id: int,
    cita_referencia_id: Optional[int] = None,
    fecha_hora: Optional[datetime] = None,
    veterinario_asignado_id: Optional[int] = None,
    current: CurrentUser = Depends(require_role("secretaria")),
    db: Session = Depends(get_db)
):
    item = db.query(ListaEspera).join(Mascota).join(Cliente).filter(
        ListaEspera.id == item_id,
        ListaEspera.veterinaria_id == current.veterinaria_id,
        ListaEspera.estado == "activa",
        Cliente.veterinaria_id == current.veterinaria_id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elemento de lista de espera no encontrado o no activo")

    cita_ref = None
    if cita_referencia_id:
        cita_ref = db.query(Cita).join(Mascota).join(Cliente).filter(
            Cita.id == cita_referencia_id,
            Cliente.veterinaria_id == current.veterinaria_id
        ).first()
        if not cita_ref:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cita de referencia no encontrada")

    fecha_objetivo = fecha_hora or (cita_ref.fecha_hora if cita_ref else None)
    if not fecha_objetivo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes proporcionar fecha_hora o cita_referencia_id"
        )

    vet_id = veterinario_asignado_id or (cita_ref.veterinario_asignado_id if cita_ref else item.preferencia_veterinario_id)
    if not vet_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes seleccionar un veterinario para convertir la sugerencia"
        )

    vet = db.query(Usuario).filter(
        Usuario.id == vet_id,
        Usuario.veterinaria_id == current.veterinaria_id,
        Usuario.rol == "veterinario",
        Usuario.activo == 1
    ).first()
    if not vet:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Veterinario no válido")

    duracion = int(item.duracion_minutos or 60)
    if _has_pet_datetime_conflict(
        db=db,
        veterinaria_id=current.veterinaria_id,
        mascota_id=item.mascota_id,
        fecha_hora=fecha_objetivo,
        duracion_minutos=duracion
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La mascota ya tiene una cita activa que se empalma con ese horario"
        )

    nueva_cita = Cita(
        fecha_hora=fecha_objetivo,
        tipo_atencion=item.tipo_atencion,
        descripcion=item.notas,
        duracion_minutos=duracion,
        estado="pendiente",
        mascota_id=item.mascota_id,
        veterinario_asignado_id=vet.id,
        confirmation_token=str(uuid.uuid4())
    )
    db.add(nueva_cita)
    db.flush()

    item.estado = "convertida"

    db.add(Notificacion(
        tipo="cita_asignada",
        mensaje=(
            f"Se te asignó una cita desde lista de espera: {item.mascota.nombre} "
            f"({item.mascota.cliente.nombre}) - {fecha_objetivo.strftime('%d/%m/%Y %H:%M')} · {item.tipo_atencion}"
        ),
        cita_id=nueva_cita.id,
        veterinaria_id=current.veterinaria_id,
        destinatario_usuario_id=vet.id
    ))

    db.commit()
    db.refresh(nueva_cita)
    return nueva_cita


# ==================== Estadísticas Endpoints ====================

@app.get("/estadisticas", tags=["Estadísticas"])
def obtener_estadisticas(
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    veterinario_id: Optional[int] = None
):
    """
    Secretaria: puede filtrar por veterinario_id (opcional).
    Veterinario: solo ve estadísticas de sus propias citas.
    """
    from sqlalchemy import func
    from datetime import date

    today = date.today()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    vet_filter_id = None
    if current.rol == "veterinario":
        vet_filter_id = current.usuario_id
    elif veterinario_id:
        vet_filter_id = veterinario_id

    total_clientes = db.query(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    ).count()
    clientes_hoy = db.query(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id,
        func.date(Cliente.fecha_creacion) == today
    ).count()
    clientes_semana = db.query(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id,
        func.date(Cliente.fecha_creacion) >= week_ago
    ).count()
    clientes_mes = db.query(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id,
        func.date(Cliente.fecha_creacion) >= month_ago
    ).count()

    total_mascotas = db.query(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    ).count()
    especies = db.query(
        Mascota.especie, func.count(Mascota.id).label('cantidad')
    ).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    ).group_by(Mascota.especie).all()

    cita_query = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id
    )
    if vet_filter_id:
        cita_query = cita_query.filter(Cita.veterinario_asignado_id == vet_filter_id)

    total_citas = cita_query.count()
    citas_pendientes = cita_query.filter(Cita.estado == "pendiente").count()
    citas_hoy = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id,
        func.date(Cita.fecha_hora) == today,
        *([Cita.veterinario_asignado_id == vet_filter_id] if vet_filter_id else [])
    ).count()
    citas_semana = db.query(Cita).join(Mascota).join(Cliente).filter(
        Cliente.veterinaria_id == current.veterinaria_id,
        func.date(Cita.fecha_hora) >= today,
        func.date(Cita.fecha_hora) <= today + timedelta(days=7),
        *([Cita.veterinario_asignado_id == vet_filter_id] if vet_filter_id else [])
    ).count()

    return {
        "clientes": {
            "total": total_clientes, "hoy": clientes_hoy,
            "semana": clientes_semana, "mes": clientes_mes
        },
        "mascotas": {
            "total": total_mascotas,
            "por_especie": [{"especie": e[0], "cantidad": e[1]} for e in especies]
        },
        "citas": {
            "total": total_citas, "pendientes": citas_pendientes,
            "hoy": citas_hoy, "semana": citas_semana
        }
    }
