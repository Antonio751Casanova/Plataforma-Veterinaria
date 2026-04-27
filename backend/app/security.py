from passlib.context import CryptContext
import secrets
import jwt
from datetime import datetime, timedelta
from typing import Optional

# Configuración
SECRET_KEY = "veterinaria-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# Password hashing
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hashear contraseña"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verificar contraseña"""
    return pwd_context.verify(plain_password, hashed_password)


def generate_token() -> str:
    """Generar token aleatorio"""
    return secrets.token_hex(32)


def create_token(usuario_id: int, veterinaria_id: int, rol: str) -> str:
    """Crear JWT token para usuario"""
    expire = datetime.utcnow() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": str(usuario_id),
        "vet": str(veterinaria_id),
        "rol": rol,
        "exp": expire
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    """Verificar JWT token y retornar datos del usuario"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {
            "usuario_id": int(payload.get("sub")),
            "veterinaria_id": int(payload.get("vet")),
            "rol": payload.get("rol")
        }
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, ValueError):
        return None
