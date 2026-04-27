"""
migrate_confirmation_token.py

Script one-time para:
1. Agregar columna confirmation_token a la tabla citas (si no existe)
2. Backfill de todos los rows existentes con UUIDs únicos

Uso:
    cd c:/auth-system/backend
    python migrate_confirmation_token.py
"""
import sqlite3
import uuid

DB_PATH = "./auth.db"


def run_migration():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Verificar si la columna ya existe
    cursor.execute("PRAGMA table_info(citas)")
    columns = [row[1] for row in cursor.fetchall()]

    if "confirmation_token" not in columns:
        print("Agregando columna confirmation_token a la tabla citas...")
        # SQLite no permite ALTER TABLE ADD COLUMN UNIQUE directamente.
        # Agregamos la columna sin restricción y creamos el índice por separado.
        cursor.execute(
            "ALTER TABLE citas ADD COLUMN confirmation_token TEXT"
        )
        conn.commit()
        print("Columna agregada.")
    else:
        print("La columna confirmation_token ya existe. Saltando ALTER TABLE.")

    # Backfill de rows sin token
    cursor.execute("SELECT id FROM citas WHERE confirmation_token IS NULL")
    rows = cursor.fetchall()
    print(f"Encontrados {len(rows)} rows sin confirmation_token...")

    for (cita_id,) in rows:
        token = str(uuid.uuid4())
        cursor.execute(
            "UPDATE citas SET confirmation_token = ? WHERE id = ?",
            (token, cita_id)
        )

    conn.commit()

    # Crear índice único (parcial: excluye NULLs para evitar conflictos futuros)
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS ix_citas_confirmation_token
        ON citas(confirmation_token)
        WHERE confirmation_token IS NOT NULL
    """)
    conn.commit()
    conn.close()
    print(f"Migración completa — {len(rows)} rows actualizados.")


if __name__ == "__main__":
    run_migration()
