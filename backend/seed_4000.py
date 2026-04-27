"""
Script para insertar 4000 clientes de prueba con mascotas variables.
Ejecutar desde el directorio backend: python seed_4000.py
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
nombres_pila = [
    "Juan", "María", "Pedro", "Ana", "Roberto", "Carmen", "Ricardo", "Lucía", 
    "Diego", "Patricia", "Miguel", "Gabriela", "Fernando", "Claudia", "Antonio",
    "Verónica", "Javier", "Mónica", "Alejandro", "Sandra", "Carlos", "Elena",
    "José", "Rosa", "Luis", "Sofía", "Alberto", "Fernanda", "Eduardo", "Marcela",
    "Manuel", "Isabel", "David", "Andrea", "Ángel", "Luz", "Francisco", "Diana",
    "Jorge", "Laura", "Sergio", "Paola", "Arturo", "Beatriz", "Raúl", "Cecilia",
    "Oscar", "Daniela", "Adrián", "Karla", "Enrique", "Valeria", "Gerardo", "Mariana",
    "Víctor", "Paulina", "Iván", "Natalia", "Martín", "Alejandra"
]

segundos_nombres = ["Carlos", "Elena", "Luis", "Sofía", "Alberto", "Fernanda", "", "", "", ""]

apellidos = [
    "García", "Martínez", "López", "González", "Rodríguez", "Hernández", "Pérez", 
    "Sánchez", "Ramírez", "Torres", "Flores", "Rivera", "Gómez", "Díaz", "Reyes",
    "Morales", "Cruz", "Ortiz", "Gutiérrez", "Chávez", "Mendoza", "Ruiz", "Vargas",
    "Castro", "Romero", "Moreno", "Jiménez", "Herrera", "Medina", "Aguilar"
]

calles = [
    "Av. Principal", "Calle Reforma", "Blvd. Libertad", "Calle 5 de Mayo", "Av. Juárez", 
    "Calle Hidalgo", "Av. Constitución", "Calle Morelos", "Blvd. Las Américas", "Av. Universidad",
    "Calle Madero", "Av. Insurgentes", "Calle Victoria", "Blvd. Fundadores", "Av. Tecnológico",
    "Calle Cuauhtémoc", "Av. Revolución", "Calle Allende", "Blvd. Díaz Ordaz", "Av. Lincoln"
]

colonias = [
    "Centro", "La Paz", "Las Flores", "Del Valle", "Roma Norte", "Condesa", "Polanco", 
    "Santa Fe", "Coyoacán", "Tlalpan", "Mitras Centro", "Vista Hermosa", "Los Pinos",
    "San Jerónimo", "Contry", "Cumbres", "Valle Oriente", "San Agustín", "Anáhuac", "Obispado"
]

# Datos para generar mascotas
nombres_perros = [
    "Max", "Buddy", "Rocky", "Duke", "Thor", "Rex", "Bruno", "Toby", "Lucas", "Zeus", 
    "Kira", "Luna", "Bella", "Maya", "Lola", "Coco", "Milo", "Simba", "Lucky", "Oreo",
    "Firulais", "Canela", "Chocolate", "Manchas", "Pelusa", "Negrito", "Blanquito", "Chispa"
]
nombres_gatos = [
    "Michi", "Whiskers", "Shadow", "Simba", "Oliver", "Milo", "Leo", "Felix", "Garfield", 
    "Tom", "Kitty", "Nala", "Cleo", "Luna", "Mia", "Bigotes", "Pelusa", "Minino", "Gatito"
]
nombres_otros = [
    "Tweety", "Rio", "Coco", "Piolín", "Amadeus", "Mozart", "Nemo", "Flipper", "Bugs", 
    "Thumper", "Bolita", "Pepito", "Piolin", "Loro", "Hammy", "Bola de Nieve"
]

razas_perro = [
    "Labrador", "Golden Retriever", "Pastor Alemán", "Bulldog", "Poodle", "Chihuahua", 
    "Husky", "Beagle", "Mestizo", "Yorkshire", "Rottweiler", "Boxer", "Dálmata", "Pug",
    "Pit Bull", "Schnauzer", "Cocker Spaniel", "Shih Tzu", "Doberman", "Border Collie"
]
razas_gato = [
    "Siamés", "Persa", "Maine Coon", "Bengalí", "Ragdoll", "Mestizo", "Británico", 
    "Abisinio", "Sphynx", "Scottish Fold", "Angora", "Birmano"
]
razas_ave = ["Periquito", "Canario", "Loro", "Cacatúa", "Agaporni", "Cotorra", "Guacamaya"]
razas_roedor = ["Hámster", "Cobaya", "Conejo", "Chinchilla", "Hurón", "Ratón"]
razas_reptil = ["Iguana", "Tortuga", "Gecko", "Serpiente", "Camaleón"]

def generar_telefono():
    prefijos = ["83", "81", "55", "33", "22", "44", "66", "77", "88", "99"]
    return f"{random.choice(prefijos)}{random.randint(10000000, 99999999)}"

def generar_email(nombre, num):
    nombre_limpio = nombre.lower().split()[0]
    for char in "áéíóúñ":
        rep = {"á":"a", "é":"e", "í":"i", "ó":"o", "ú":"u", "ñ":"n"}.get(char, char)
        nombre_limpio = nombre_limpio.replace(char, rep)
    dominios = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "icloud.com", "live.com"]
    return f"{nombre_limpio}{num}@{random.choice(dominios)}"

def generar_direccion():
    return f"{random.choice(calles)} #{random.randint(100, 9999)}, Col. {random.choice(colonias)}"

def generar_nombre_completo():
    nombre = random.choice(nombres_pila)
    segundo = random.choice(segundos_nombres)
    if segundo:
        nombre = f"{nombre} {segundo}"
    nombre = f"{nombre} {random.choice(apellidos)} {random.choice(apellidos)}"
    return nombre

def seed_4000():
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # Verificar/crear veterinaria
        vet = db.query(Veterinaria).first()
        if not vet:
            print("Creando veterinaria...")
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
        
        print(f"Usando veterinaria: {vet.nombre} (ID: {vet.id})")
        
        # Limpiar datos existentes
        print("\nLimpiando datos existentes...")
        db.query(Mascota).delete()
        db.query(Cliente).filter(Cliente.veterinaria_id == vet.id).delete()
        db.commit()
        print("Datos limpiados.")
        
        # Insertar 4000 clientes
        TOTAL_CLIENTES = 4000
        print(f"\nInsertando {TOTAL_CLIENTES} clientes...")
        
        clientes_creados = []
        batch_size = 100
        
        for i in range(TOTAL_CLIENTES):
            # Generar fecha de creación aleatoria (últimos 365 días)
            dias_atras = random.randint(0, 365)
            fecha_creacion = datetime.utcnow() - timedelta(days=dias_atras)
            
            nombre = generar_nombre_completo()
            
            cliente = Cliente(
                veterinaria_id=vet.id,
                nombre=nombre,
                telefono=generar_telefono(),
                email=generar_email(nombre, i+1),
                direccion=generar_direccion(),
                fecha_creacion=fecha_creacion
            )
            db.add(cliente)
            clientes_creados.append(cliente)
            
            # Commit en batches para mejor rendimiento
            if (i + 1) % batch_size == 0:
                db.commit()
                print(f"  Clientes: {i+1}/{TOTAL_CLIENTES} ({((i+1)/TOTAL_CLIENTES*100):.1f}%)")
        
        # Commit final
        db.commit()
        print(f"  Clientes: {TOTAL_CLIENTES}/{TOTAL_CLIENTES} (100%)")
        
        # Refrescar IDs
        for cliente in clientes_creados:
            db.refresh(cliente)
        
        # Insertar mascotas (variable 0-5 por cliente)
        print(f"\nInsertando mascotas (variable por cliente)...")
        
        total_mascotas = 0
        notas_opciones = [
            None, None, None,  # 60% sin notas
            "Sin alergias conocidas",
            "Alérgico a la penicilina",
            "Muy tranquilo durante las consultas",
            "Nervioso con otros animales",
            "Vacunas al día",
            "Requiere cuidado especial con la alimentación",
            "Recién adoptado",
            "Esterilizado/castrado",
            "Dieta especial",
        ]
        
        for i, cliente in enumerate(clientes_creados):
            # Variable número de mascotas por cliente (0-5, con más probabilidad de 1-2)
            num_mascotas = random.choices(
                [0, 1, 2, 3, 4, 5],
                weights=[10, 35, 30, 15, 7, 3]  # Distribución: mayoría tiene 1-2 mascotas
            )[0]
            
            for _ in range(num_mascotas):
                # Elegir especie aleatoria
                especie = random.choices(
                    ["Perro", "Gato", "Ave", "Roedor", "Reptil"],
                    weights=[50, 35, 8, 5, 2]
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
                elif especie == "Roedor":
                    nombre = random.choice(nombres_otros)
                    raza = random.choice(razas_roedor)
                else:
                    nombre = random.choice(nombres_otros)
                    raza = random.choice(razas_reptil)
                
                # Generar edad (ahora con años y meses)
                if random.random() < 0.7:  # 70% solo años
                    edad_anios = random.randint(1, 15)
                    edad = f"{edad_anios} año{'s' if edad_anios > 1 else ''}"
                elif random.random() < 0.5:  # 15% solo meses
                    edad_meses = random.randint(1, 11)
                    edad = f"{edad_meses} mes{'es' if edad_meses > 1 else ''}"
                else:  # 15% años y meses
                    edad_anios = random.randint(1, 10)
                    edad_meses = random.randint(1, 11)
                    edad = f"{edad_anios} año{'s' if edad_anios > 1 else ''} {edad_meses} mes{'es' if edad_meses > 1 else ''}"
                
                # Peso según especie
                if especie in ["Perro"]:
                    peso_valor = round(random.uniform(2.0, 45.0), 1)
                elif especie == "Gato":
                    peso_valor = round(random.uniform(2.0, 8.0), 1)
                else:
                    peso_valor = round(random.uniform(0.05, 3.0), 2)
                
                peso = f"{peso_valor} kg" if peso_valor >= 1 else f"{int(peso_valor*1000)} g"
                
                mascota = Mascota(
                    cliente_id=cliente.id,
                    nombre=nombre,
                    especie=especie,
                    raza=raza,
                    edad=edad,
                    peso=peso,
                    notas=random.choice(notas_opciones)
                )
                db.add(mascota)
                total_mascotas += 1
            
            # Commit en batches
            if (i + 1) % batch_size == 0:
                db.commit()
                print(f"  Procesando cliente {i+1}/{TOTAL_CLIENTES} - Mascotas creadas: {total_mascotas}")
        
        db.commit()
        
        # Estadísticas finales
        total_clientes_db = db.query(Cliente).filter(Cliente.veterinaria_id == vet.id).count()
        total_mascotas_db = db.query(Mascota).count()
        
        print("\n" + "="*50)
        print("¡SEEDING COMPLETADO!")
        print("="*50)
        print(f"Total clientes creados: {total_clientes_db}")
        print(f"Total mascotas creadas:  {total_mascotas_db}")
        print(f"Promedio mascotas/cliente: {total_mascotas_db/total_clientes_db:.2f}")
        print("="*50)
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed_4000()
