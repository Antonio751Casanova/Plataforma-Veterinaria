"""
Script para insertar datos de prueba en la base de datos.
Ejecutar desde el directorio backend: python seed_data.py
"""
import sys
import os

# Agregar el directorio padre al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models import Veterinaria, Cliente, Mascota
from app.security import hash_password
import random
from datetime import datetime, timedelta

# Datos para generar clientes
nombres = [
    "Juan Carlos", "María Elena", "Pedro Luis", "Ana Sofía", "Roberto Carlos",
    "Carmen Rosa", "Ricardo Alberto", "Lucía Fernanda", "Diego Alejandro", "Patricia María",
    "Miguel Ángel", "Gabriela Andrea", "Fernando José", "Claudia Marcela", "Antonio Manuel",
    "Verónica Isabel", "Javier Eduardo", "Mónica del Carmen", "Alejandro David", "Sandra Patricia"
]

apellidos = ["García", "Martínez", "López", "González", "Rodríguez", "Hernández", "Pérez", "Sánchez", "Ramírez", "Torres"]

calles = ["Av. Principal", "Calle Reforma", "Blvd. Libertad", "Calle 5 de Mayo", "Av. Juárez", "Calle Hidalgo", "Av. Constitución", "Calle Morelos", "Blvd. Las Américas", "Av. Universidad"]

colonias = ["Centro", "La Paz", "Las Flores", "Del Valle", "Roma Norte", "Condesa", "Polanco", "Santa Fe", "Coyoacán", "Tlalpan"]

# Datos para generar mascotas
nombres_perros = ["Max", "Buddy", "Rocky", "Duke", "Thor", "Rex", "Bruno", "Toby", "Lucas", "Zeus", "Kira", "Luna", "Bella", "Maya", "Lola"]
nombres_gatos = ["Michi", "Whiskers", "Shadow", "Simba", "Oliver", "Milo", "Leo", "Felix", "Garfield", "Tom", "Kitty", "Nala", "Cleo", "Luna", "Mia"]
nombres_otros = ["Tweety", "Rio", "Coco", "Piolín", "Amadeus", "Mozart", "Nemo", "Flipper", "Bugs", "Thumper"]

razas_perro = ["Labrador", "Golden Retriever", "Pastor Alemán", "Bulldog", "Poodle", "Chihuahua", "Husky", "Beagle", "Mestizo", "Yorkshire"]
razas_gato = ["Siamés", "Persa", "Maine Coon", "Bengalí", "Ragdoll", "Mestizo", "Británico", "Abisinio"]
razas_ave = ["Periquito", "Canario", "Loro", "Cacatúa", "Agaporni"]
razas_roedor = ["Hámster", "Cobaya", "Conejo", "Chinchilla"]

def generar_telefono():
    return f"83{random.randint(10000000, 99999999)}"

def generar_email(nombre):
    nombre_limpio = nombre.lower().replace(" ", ".").replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
    dominios = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com"]
    return f"{nombre_limpio}{random.randint(1,99)}@{random.choice(dominios)}"

def generar_direccion():
    return f"{random.choice(calles)} #{random.randint(100, 999)}, Col. {random.choice(colonias)}"

def seed_database():
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Verificar si ya existe una veterinaria
        vet = db.query(Veterinaria).first()
        if not vet:
            print("Creando veterinaria de prueba...")
            vet = Veterinaria(
                nombre="Veterinaria Pets",
                telefono="8331234567",
                direccion="Av. Principal #100, Centro",
                email="admin@vetpets.com",
                hashed_password=hash_password("123456")
            )
            db.add(vet)
            db.commit()
            db.refresh(vet)
            print(f"  Veterinaria creada: {vet.nombre} (ID: {vet.id})")
        else:
            print(f"Usando veterinaria existente: {vet.nombre} (ID: {vet.id})")
        
        # Limpiar datos existentes (opcional)
        existing_clientes = db.query(Cliente).filter(Cliente.veterinaria_id == vet.id).count()
        existing_mascotas = db.query(Mascota).count()
        print(f"Clientes existentes: {existing_clientes}, Mascotas existentes: {existing_mascotas}")
        
        # Si ya hay suficientes datos, no insertar más
        if existing_clientes >= 20 and existing_mascotas >= 20:
            print("Ya existen suficientes datos de prueba.")
            return
        
        print("\nInsertando 20 clientes...")
        clientes_creados = []
        
        for i, nombre in enumerate(nombres):
            # Generar fecha de creación aleatoria en los últimos 60 días
            dias_atras = random.randint(0, 60)
            fecha_creacion = datetime.utcnow() - timedelta(days=dias_atras)
            
            cliente = Cliente(
                veterinaria_id=vet.id,
                nombre=f"{nombre} {random.choice(apellidos)}",
                telefono=generar_telefono(),
                email=generar_email(nombre),
                direccion=generar_direccion(),
                fecha_creacion=fecha_creacion
            )
            db.add(cliente)
            db.commit()
            db.refresh(cliente)
            clientes_creados.append(cliente)
            print(f"  Cliente {i+1}/20: {cliente.nombre}")
        
        print("\nInsertando 20 mascotas...")
        
        for i in range(20):
            # Asignar a un cliente aleatorio
            cliente = random.choice(clientes_creados)
            
            # Elegir especie aleatoria
            especie = random.choices(
                ["Perro", "Gato", "Ave", "Roedor"],
                weights=[45, 35, 12, 8]
            )[0]
            
            if especie == "Perro":
                nombre = random.choice(nombres_perros)
                raza = random.choice(razas_perro)
            elif especie == "Gato":
                nombre = random.choice(nombres_gatos)
                raza = random.choice(razas_gato)
            elif especie == "Ave":
                nombre = random.choice(nombres_otros)
                raza = random.choice(razas_ave)
            else:
                nombre = random.choice(nombres_otros)
                raza = random.choice(razas_roedor)
            
            # Generar edad y peso
            if especie in ["Perro", "Gato"]:
                edad_valor = random.randint(1, 15)
                edad_unidad = "años" if random.random() > 0.2 else "meses"
                peso_valor = round(random.uniform(2.0, 35.0), 1)
            else:
                edad_valor = random.randint(1, 8)
                edad_unidad = "años" if random.random() > 0.3 else "meses"
                peso_valor = round(random.uniform(0.1, 5.0), 2)
            
            notas_opciones = [
                None,
                "Sin alergias conocidas",
                "Alérgico a la penicilina",
                "Muy tranquilo durante las consultas",
                "Nervioso con otros animales",
                "Vacunas al día",
                "Requiere cuidado especial con la alimentación",
            ]
            
            mascota = Mascota(
                cliente_id=cliente.id,
                nombre=nombre,
                especie=especie,
                raza=raza,
                edad=f"{edad_valor} {edad_unidad}",
                peso=f"{peso_valor} kg" if peso_valor >= 1 else f"{int(peso_valor*1000)} g",
                notas=random.choice(notas_opciones)
            )
            db.add(mascota)
            db.commit()
            print(f"  Mascota {i+1}/20: {nombre} ({especie}) - Dueño: {cliente.nombre.split()[0]}")
        
        print("\n¡Datos insertados correctamente!")
        print(f"Total clientes: {db.query(Cliente).filter(Cliente.veterinaria_id == vet.id).count()}")
        print(f"Total mascotas: {db.query(Mascota).count()}")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
