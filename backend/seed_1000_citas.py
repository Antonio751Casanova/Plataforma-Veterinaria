"""
Seed script: Inserts 1000 citas into the database using existing mascotas.
Distributes appointments across the last 6 months with varied states, types, and costs.
"""
import sqlite3
import random
import uuid
from datetime import datetime, timedelta

# ─── Config ────────────────────────────────────────────────────────────────────
DB_PATH = "auth.db"
TOTAL_CITAS = 1000

TIPOS_ATENCION = [
    'Consulta General', 'Consulta de Emergencia', 'Consulta de Seguimiento',
    'Primera Consulta', 'Segunda Opinion',
    'Vacunacion', 'Vacunacion Cachorro', 'Vacunacion Adulto',
    'Vacunacion Antirabica', 'Refuerzo de Vacunas',
    'Desparasitacion Interna', 'Desparasitacion Externa',
    'Control de Pulgas y Garrapatas',
    'Cirugia General', 'Cirugia de Emergencia', 'Esterilizacion',
    'Castracion', 'Cirugia Ortopedica', 'Extraccion Dental', 'Cirugia de Tumor',
    'Limpieza Dental', 'Revision Dental', 'Extraccion de Diente',
    'Radiografia', 'Ecografia', 'Electrocardiograma',
    'Analisis de Sangre', 'Analisis de Orina', 'Analisis de Heces',
    'Citologia', 'Biopsia',
    'Grooming', 'Bano y Corte', 'Corte de Unas', 'Limpieza de Oidos',
    'Limpieza de Glandulas Anales',
    'Control de Peso', 'Revision Geriatrica', 'Chequeo Preventivo',
    'Control Prenatal', 'Control Postparto',
    'Revision Post-operatoria', 'Retiro de Puntos', 'Curacion de Heridas',
    'Hospitalizacion', 'Quimioterapia', 'Fisioterapia',
    'Aplicacion de Medicamentos', 'Nebulizacion',
    'Microchip', 'Certificado de Salud',
]

# Weighted states: more pendiente & confirmado, fewer rechazado
ESTADOS = ['pendiente', 'confirmado', 'rechazado']
ESTADO_WEIGHTS = [0.45, 0.40, 0.15]

# Cost ranges based on type
COST_RANGES = {
    'Consulta': (200, 600),
    'Vacunacion': (150, 500),
    'Desparasitacion': (100, 350),
    'Cirugia': (1500, 8000),
    'Limpieza': (300, 800),
    'Revision': (200, 500),
    'Radiografia': (400, 1200),
    'Ecografia': (500, 1500),
    'Electrocardiograma': (400, 1000),
    'Analisis': (200, 800),
    'Grooming': (150, 500),
    'Bano': (150, 400),
    'Corte': (80, 200),
    'Control': (200, 600),
    'Hospitalizacion': (1000, 5000),
    'Quimioterapia': (2000, 8000),
    'Fisioterapia': (300, 1000),
    'Aplicacion': (100, 400),
    'Nebulizacion': (200, 500),
    'Microchip': (300, 600),
    'Certificado': (150, 400),
    'Esterilizacion': (800, 3000),
    'Castracion': (800, 2500),
    'Biopsia': (500, 2000),
    'Citologia': (300, 1000),
    'Retiro': (200, 500),
    'Curacion': (200, 800),
    'default': (150, 1000),
}

DESCRIPCIONES = [
    'Paciente presenta buen estado general',
    'Se recomienda seguimiento en 2 semanas',
    'Aplicacion de tratamiento preventivo',
    'Control post-operatorio satisfactorio',
    'Revision de rutina sin novedades',
    'Se observa mejoria significativa',
    'Paciente con signos leves, se monitorea',
    'Tratamiento iniciado, evaluar en proxima cita',
    'Sin anomalias detectadas',
    'Se recomienda cambio de dieta',
    'Paciente deshidratado, se administro suero',
    'Vacunacion aplicada exitosamente',
    'Limpieza dental completa realizada',
    'Se realizo analisis de sangre completo',
    None, None, None,  # Some citas without description
]

TRATAMIENTOS = [
    'Antibiotico por 7 dias', 'Antiinflamatorio oral',
    'Aplicacion topica diaria', 'Reposo por 5 dias',
    'Dieta blanda por 3 dias', 'Hidratacion oral',
    'Vendaje, cambio en 3 dias', 'Collar isabelino por 10 dias',
    None, None, None, None,  # Many without treatment
]

MEDICAMENTOS = [
    'Amoxicilina 250mg', 'Meloxicam 1.5mg', 'Metronidazol 500mg',
    'Cefalexina 500mg', 'Prednisolona 5mg', 'Omeprazol 20mg',
    'Dipirona 500mg', 'Tramadol 50mg', 'Doxiciclina 100mg',
    None, None, None, None, None,  # Many without medication
]


def get_cost_for_tipo(tipo: str) -> str:
    for key, (lo, hi) in COST_RANGES.items():
        if key.lower() in tipo.lower():
            val = random.uniform(lo, hi)
            return f"{val:.2f}"
    lo, hi = COST_RANGES['default']
    val = random.uniform(lo, hi)
    return f"{val:.2f}"


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get all mascota IDs
    cursor.execute("SELECT id FROM mascotas")
    mascota_ids = [row[0] for row in cursor.fetchall()]

    if not mascota_ids:
        print("ERROR: No hay mascotas en la base de datos. Crea clientes y mascotas primero.")
        conn.close()
        return

    print(f"Encontradas {len(mascota_ids)} mascotas existentes.")
    print(f"Generando {TOTAL_CITAS} citas...")

    # Generate dates: last 6 months, with some in the future (next month)
    now = datetime.now()
    start_date = now - timedelta(days=180)
    end_date = now + timedelta(days=30)
    total_range_seconds = int((end_date - start_date).total_seconds())

    # Working hours: 8:00 - 18:00, Monday-Saturday
    rows = []
    for i in range(TOTAL_CITAS):
        # Random date within range
        random_seconds = random.randint(0, total_range_seconds)
        dt = start_date + timedelta(seconds=random_seconds)

        # Adjust to working hours (8-18) and Mon-Sat (0-5)
        hour = random.randint(8, 17)
        minute = random.choice([0, 15, 30, 45])
        dt = dt.replace(hour=hour, minute=minute, second=0, microsecond=0)

        # Skip Sundays
        while dt.weekday() == 6:
            dt += timedelta(days=1)

        tipo_atencion = random.choice(TIPOS_ATENCION)
        estado = random.choices(ESTADOS, weights=ESTADO_WEIGHTS, k=1)[0]

        # Future citas are more likely pendiente
        if dt > now:
            estado = random.choices(
                ['pendiente', 'confirmado', 'rechazado'],
                weights=[0.70, 0.25, 0.05],
                k=1
            )[0]

        mascota_id = random.choice(mascota_ids)
        descripcion = random.choice(DESCRIPCIONES)
        tratamiento = random.choice(TRATAMIENTOS)
        medicamento = random.choice(MEDICAMENTOS)

        # Some citas have cost, some don't (especially pendiente)
        if estado == 'pendiente' and random.random() < 0.5:
            costo = None
        else:
            costo = get_cost_for_tipo(tipo_atencion)

        confirmation_token = str(uuid.uuid4())
        fecha_creacion = dt - timedelta(days=random.randint(1, 14))

        rows.append((
            dt.strftime('%Y-%m-%d %H:%M:%S'),
            tipo_atencion,
            descripcion,
            tratamiento,
            medicamento,
            costo,
            estado,
            confirmation_token,
            0,  # recordatorio_whatsapp_enviado
            0,  # recordatorio_email_enviado
            fecha_creacion.strftime('%Y-%m-%d %H:%M:%S'),
            mascota_id,
        ))

    # Bulk insert
    cursor.executemany("""
        INSERT INTO citas (
            fecha_hora, tipo_atencion, descripcion, tratamiento, medicamento,
            costo, estado, confirmation_token,
            recordatorio_whatsapp_enviado, recordatorio_email_enviado,
            fecha_creacion, mascota_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, rows)

    conn.commit()

    # Stats
    cursor.execute("SELECT COUNT(*) FROM citas")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT estado, COUNT(*) FROM citas GROUP BY estado")
    estado_counts = dict(cursor.fetchall())

    print(f"\n{'='*50}")
    print(f"  ✅ {TOTAL_CITAS} citas insertadas exitosamente!")
    print(f"  📊 Total citas en BD: {total}")
    print(f"{'='*50}")
    for estado, count in estado_counts.items():
        print(f"  • {estado}: {count}")
    print(f"{'='*50}")

    conn.close()


if __name__ == "__main__":
    main()
