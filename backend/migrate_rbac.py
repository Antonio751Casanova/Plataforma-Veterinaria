"""
Script de migración para el sistema RBAC.
- Crea la tabla 'usuarios' si no existe.
- Agrega la columna 'veterinario_asignado_id' a la tabla 'citas' si no existe.
- Para cada veterinaria existente, crea un usuario con rol 'secretaria' usando los mismos
  datos de acceso (email, password).
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "auth.db")


def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Crear tabla usuarios si no existe
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre VARCHAR(100) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            hashed_password VARCHAR(255) NOT NULL,
            rol VARCHAR(20) NOT NULL,
            activo INTEGER DEFAULT 1,
            veterinaria_id INTEGER NOT NULL,
            FOREIGN KEY (veterinaria_id) REFERENCES veterinarias(id)
        )
    """)
    print("[OK] Tabla 'usuarios' verificada/creada.")

    # 2. Agregar columna veterinario_asignado_id a citas si no existe
    cursor.execute("PRAGMA table_info(citas)")
    columns = [col[1] for col in cursor.fetchall()]
    if "veterinario_asignado_id" not in columns:
        cursor.execute("ALTER TABLE citas ADD COLUMN veterinario_asignado_id INTEGER REFERENCES usuarios(id)")
        print("[OK] Columna 'veterinario_asignado_id' agregada a tabla 'citas'.")
    else:
        print("[--] Columna 'veterinario_asignado_id' ya existe en 'citas'.")

    # 3. Migrar veterinarias existentes como usuarios (rol=secretaria)
    cursor.execute("SELECT id, nombre, email, hashed_password FROM veterinarias")
    veterinarias = cursor.fetchall()

    migrated = 0
    for vet_id, nombre, email, hashed_password in veterinarias:
        # Verificar si ya existe un usuario con ese email
        cursor.execute("SELECT id FROM usuarios WHERE email = ?", (email,))
        existing = cursor.fetchone()
        if not existing:
            cursor.execute(
                "INSERT INTO usuarios (nombre, email, hashed_password, rol, activo, veterinaria_id) VALUES (?, ?, ?, ?, ?, ?)",
                (nombre, email, hashed_password, "secretaria", 1, vet_id)
            )
            migrated += 1

    print(f"[OK] {migrated} veterinaria(s) migrada(s) como usuario(s) con rol 'secretaria'.")
    if len(veterinarias) - migrated > 0:
        print(f"[--] {len(veterinarias) - migrated} ya tenían usuario creado.")

    conn.commit()
    conn.close()
    print("\nMigración completada exitosamente.")


if __name__ == "__main__":
    migrate()
