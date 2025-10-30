# create_database.py
import mysql.connector
from mysql.connector import Error
import hashlib

def create_database():
    """Crear la base de datos y tablas si no existen"""
    try:
        # Conectar sin especificar base de datos
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password=''
        )
        
        cursor = connection.cursor()
        
        # Crear base de datos si no existe
        cursor.execute("CREATE DATABASE IF NOT EXISTS sistema_educativo_web")
        cursor.execute("USE sistema_educativo_web")
        
        # Tabla de usuarios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                tipo ENUM('estudiante', 'docente') NOT NULL,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Tabla de cursos
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cursos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(100) NOT NULL,
                descripcion TEXT,
                docente_id INT,
                FOREIGN KEY (docente_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
        """)
        
        # Tabla de inscripciones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inscripciones (
                id INT AUTO_INCREMENT PRIMARY KEY,
                estudiante_id INT,
                curso_id INT,
                fecha_inscripcion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (estudiante_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE,
                UNIQUE KEY unique_inscripcion (estudiante_id, curso_id)
            )
        """)
        
        # Tabla de notas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                estudiante_id INT,
                curso_id INT,
                nota DECIMAL(4,2) CHECK (nota >= 0 AND nota <= 20),
                fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (estudiante_id) REFERENCES usuarios(id) ON DELETE CASCADE,
                FOREIGN KEY (curso_id) REFERENCES cursos(id) ON DELETE CASCADE,
                UNIQUE KEY unique_nota (estudiante_id, curso_id)
            )
        """)
        
        # Insertar datos de ejemplo
        def hash_password(password):
            return hashlib.sha256(password.encode()).hexdigest()
        
        # Usuarios de ejemplo
        usuarios = [
            ('Profesor Juan Pérez', 'juan@docente.com', hash_password('password123'), 'docente'),
            ('Profesora María García', 'maria@docente.com', hash_password('password123'), 'docente'),
            ('Estudiante Carlos López', 'carlos@estudiante.com', hash_password('password123'), 'estudiante'),
            ('Estudiante Ana Martínez', 'ana@estudiante.com', hash_password('password123'), 'estudiante')
        ]
        
        for usuario in usuarios:
            cursor.execute("""
                INSERT IGNORE INTO usuarios (nombre, email, password, tipo) 
                VALUES (%s, %s, %s, %s)
            """, usuario)
        
        # Cursos de ejemplo
        cursos = [
            ('Matemáticas Avanzadas', 'Curso de cálculo diferencial e integral', 1),
            ('Programación Python', 'Desarrollo web con Flask y Django', 2),
            ('Base de Datos MySQL', 'Diseño y administración de bases de datos', 1),
            ('Frontend Development', 'HTML, CSS y JavaScript moderno', 2)
        ]
        
        for curso in cursos:
            cursor.execute("""
                INSERT IGNORE INTO cursos (nombre, descripcion, docente_id) 
                VALUES (%s, %s, %s)
            """, curso)
        
        # Inscripciones de ejemplo
        inscripciones = [
            (3, 1), (3, 2), (4, 1), (4, 3), (4, 4)
        ]
        
        for inscripcion in inscripciones:
            cursor.execute("""
                INSERT IGNORE INTO inscripciones (estudiante_id, curso_id) 
                VALUES (%s, %s)
            """, inscripcion)
        
        # Notas de ejemplo
        notas = [
            (3, 1, 16.5), (3, 2, 18.0), (4, 1, 17.5), (4, 3, 16.0)
        ]
        
        for nota in notas:
            cursor.execute("""
                INSERT IGNORE INTO notas (estudiante_id, curso_id, nota) 
                VALUES (%s, %s, %s)
            """, nota)
        
        connection.commit()
        print("✅ Base de datos y tablas creadas exitosamente")
        print("✅ Datos de ejemplo insertados")
        
    except Error as e:
        print(f"❌ Error: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    create_database()