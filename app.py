from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
import hashlib
import re
from functools import wraps  # ✅ IMPORTANTE: Añadir esta importación
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# En app.py, reemplazar la función get_db_connection:
def get_db_connection():
    """Establecer conexión a la base de datos"""
    try:
        connection = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB']
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error de conexión: {e}")
        # Intentar crear la base de datos si no existe
        if "Unknown database" in str(e):
            print("⚠️  La base de datos no existe. Ejecuta create_database.py primero.")
        return None

def hash_password(password):
    """Encriptar contraseña"""
    return hashlib.sha256(password.encode()).hexdigest()

def validar_email(email):
    """Validar formato de email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# ==================== MIDDLEWARE DE SEGURIDAD ====================

@app.before_request
def require_login():
    """Verificar que el usuario esté logueado para rutas protegidas"""
    allowed_routes = ['login', 'register', 'index', 'static', 'page_not_found']
    if request.endpoint and request.endpoint not in allowed_routes:
        if 'user_id' not in session:
            flash('Debes iniciar sesión para acceder a esta página', 'error')
            return redirect(url_for('login'))

def require_role(role):
    """Decorator para verificar el rol del usuario"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_tipo' not in session or session['user_tipo'] != role:
                flash('No tienes permisos para acceder a esta página', 'error')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# ==================== RUTAS PÚBLICAS ====================

@app.route('/')
def index():
    """Página de inicio"""
    if 'user_id' in session:
        if session['user_tipo'] == 'estudiante':
            return redirect(url_for('estudiante_dashboard'))
        else:
            return redirect(url_for('docente_dashboard'))
    return render_template('auth/login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Iniciar sesión"""
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        hashed_password = hash_password(password)
        connection = get_db_connection()
        
        if connection:
            try:
                cursor = connection.cursor(dictionary=True)
                query = "SELECT * FROM usuarios WHERE email = %s AND password = %s"
                cursor.execute(query, (email, hashed_password))
                usuario = cursor.fetchone()
                
                if usuario:
                    session.permanent = True
                    session['user_id'] = usuario['id']
                    session['user_nombre'] = usuario['nombre']
                    session['user_tipo'] = usuario['tipo']
                    session['user_email'] = usuario['email']
                    
                    flash(f'¡Bienvenido {usuario["nombre"]}!', 'success')
                    
                    if usuario['tipo'] == 'estudiante':
                        return redirect(url_for('estudiante_dashboard'))
                    else:
                        return redirect(url_for('docente_dashboard'))
                else:
                    flash('Credenciales incorrectas', 'error')
                    
            except Error as e:
                flash('Error al iniciar sesión', 'error')
            finally:
                connection.close()
        else:
            flash('Error de conexión con la base de datos', 'error')
    
    return render_template('auth/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registrar nuevo usuario"""
    if request.method == 'POST':
        nombre = request.form['nombre']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        tipo = request.form['tipo']
        
        # Validaciones
        if not validar_email(email):
            flash('Email inválido', 'error')
            return render_template('auth/register.html')
        
        if password != confirm_password:
            flash('Las contraseñas no coinciden', 'error')
            return render_template('auth/register.html')
        
        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres', 'error')
            return render_template('auth/register.html')
        
        if tipo not in ['estudiante', 'docente']:
            flash('Tipo de usuario inválido', 'error')
            return render_template('auth/register.html')
        
        connection = get_db_connection()
        if connection:
            try:
                cursor = connection.cursor()
                
                # Verificar si el email ya existe
                cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
                if cursor.fetchone():
                    flash('Este email ya está registrado', 'error')
                    return render_template('auth/register.html')
                
                # Registrar usuario
                hashed_password = hash_password(password)
                query = "INSERT INTO usuarios (nombre, email, password, tipo) VALUES (%s, %s, %s, %s)"
                cursor.execute(query, (nombre, email, hashed_password, tipo))
                connection.commit()
                
                flash('Usuario registrado exitosamente. Ahora puedes iniciar sesión.', 'success')
                return redirect(url_for('login'))
                
            except Error as e:
                flash(f'Error al registrar usuario: {e}', 'error')
            finally:
                connection.close()
        else:
            flash('Error de conexión con la base de datos', 'error')
    
    return render_template('auth/register.html')

@app.route('/logout')
def logout():
    """Cerrar sesión"""
    session.clear()
    flash('Sesión cerrada exitosamente', 'success')
    return redirect(url_for('index'))

# ==================== RUTAS PARA ESTUDIANTES ====================

@app.route('/estudiante/dashboard')
@require_role('estudiante')  # ✅ AHORA está definido antes de usarlo
def estudiante_dashboard():
    """Dashboard del estudiante"""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Obtener estadísticas
            cursor.execute("""
                SELECT COUNT(*) as total_cursos 
                FROM inscripciones 
                WHERE estudiante_id = %s
            """, (session['user_id'],))
            total_cursos = cursor.fetchone()['total_cursos']
            
            # Obtener cursos recientes
            cursor.execute("""
                SELECT c.nombre, c.descripcion, u.nombre as docente 
                FROM cursos c 
                JOIN inscripciones i ON c.id = i.curso_id 
                JOIN usuarios u ON c.docente_id = u.id 
                WHERE i.estudiante_id = %s 
                ORDER BY i.fecha_inscripcion DESC 
                LIMIT 3
            """, (session['user_id'],))
            cursos_recientes = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar el dashboard', 'error')
            total_cursos = 0
            cursos_recientes = []
        finally:
            connection.close()
    
    return render_template('estudiante/dashboard.html', 
                         total_cursos=total_cursos, 
                         cursos_recientes=cursos_recientes)

@app.route('/estudiante/cursos')
@require_role('estudiante')
def estudiante_cursos():
    """Cursos del estudiante"""
    connection = get_db_connection()
    cursos = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = """
                SELECT c.id, c.nombre, c.descripcion, u.nombre as docente,
                       i.fecha_inscripcion, n.nota
                FROM cursos c 
                JOIN inscripciones i ON c.id = i.curso_id 
                JOIN usuarios u ON c.docente_id = u.id
                LEFT JOIN notas n ON c.id = n.curso_id AND n.estudiante_id = %s
                WHERE i.estudiante_id = %s
                ORDER BY c.nombre
            """
            cursor.execute(query, (session['user_id'], session['user_id']))
            cursos = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar los cursos', 'error')
        finally:
            connection.close()
    
    return render_template('estudiante/cursos.html', cursos=cursos)

@app.route('/estudiante/notas')
@require_role('estudiante')
def estudiante_notas():
    """Notas del estudiante"""
    connection = get_db_connection()
    notas = []
    promedio = 0
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = """
                SELECT c.nombre as curso, n.nota, n.fecha_actualizacion,
                       u.nombre as docente
                FROM notas n
                JOIN cursos c ON n.curso_id = c.id
                JOIN usuarios u ON c.docente_id = u.id
                WHERE n.estudiante_id = %s
                ORDER BY c.nombre
            """
            cursor.execute(query, (session['user_id'],))
            notas = cursor.fetchall()
            
            # Calcular promedio
            if notas:
                total = sum(nota['nota'] for nota in notas)
                promedio = total / len(notas)
            
        except Error as e:
            flash('Error al cargar las notas', 'error')
        finally:
            connection.close()
    
    return render_template('estudiante/notas.html', notas=notas, promedio=promedio)

@app.route('/estudiante/inscribir_curso', methods=['GET', 'POST'])
@require_role('estudiante')
def inscribir_curso():
    """Inscribirse en un nuevo curso"""
    connection = get_db_connection()
    cursos_disponibles = []
    
    if request.method == 'POST':
        curso_id = request.form['curso_id']
        
        if connection:
            try:
                cursor = connection.cursor()
                
                # Verificar si ya está inscrito
                cursor.execute("""
                    SELECT id FROM inscripciones 
                    WHERE estudiante_id = %s AND curso_id = %s
                """, (session['user_id'], curso_id))
                
                if cursor.fetchone():
                    flash('Ya estás inscrito en este curso', 'error')
                else:
                    # Inscribir al curso
                    cursor.execute("""
                        INSERT INTO inscripciones (estudiante_id, curso_id) 
                        VALUES (%s, %s)
                    """, (session['user_id'], curso_id))
                    connection.commit()
                    flash('Inscripción realizada exitosamente', 'success')
                    return redirect(url_for('estudiante_cursos'))
                    
            except Error as e:
                flash('Error al inscribirse en el curso', 'error')
    
    # Obtener cursos disponibles
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = """
                SELECT c.id, c.nombre, c.descripcion, u.nombre as docente 
                FROM cursos c 
                JOIN usuarios u ON c.docente_id = u.id 
                WHERE c.id NOT IN (
                    SELECT curso_id FROM inscripciones WHERE estudiante_id = %s
                )
            """
            cursor.execute(query, (session['user_id'],))
            cursos_disponibles = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar cursos disponibles', 'error')
        finally:
            if connection:
                connection.close()
    
    return render_template('estudiante/inscribir_curso.html', cursos=cursos_disponibles)

# ==================== RUTAS PARA DOCENTES ====================

@app.route('/docente/dashboard')
@require_role('docente')
def docente_dashboard():
    """Dashboard del docente"""
    connection = get_db_connection()
    estadisticas = {'total_cursos': 0, 'total_estudiantes': 0}
    cursos_recientes = []
    
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Obtener estadísticas
            cursor.execute("""
                SELECT COUNT(*) as total_cursos 
                FROM cursos 
                WHERE docente_id = %s
            """, (session['user_id'],))
            estadisticas['total_cursos'] = cursor.fetchone()['total_cursos']
            
            cursor.execute("""
                SELECT COUNT(DISTINCT i.estudiante_id) as total_estudiantes
                FROM cursos c
                JOIN inscripciones i ON c.id = i.curso_id
                WHERE c.docente_id = %s
            """, (session['user_id'],))
            estadisticas['total_estudiantes'] = cursor.fetchone()['total_estudiantes']
            
            # Obtener cursos recientes
            cursor.execute("""
                SELECT c.*, COUNT(i.estudiante_id) as total_inscritos
                FROM cursos c 
                LEFT JOIN inscripciones i ON c.id = i.curso_id
                WHERE c.docente_id = %s 
                GROUP BY c.id
                ORDER BY c.id DESC 
                LIMIT 3
            """, (session['user_id'],))
            cursos_recientes = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar el dashboard', 'error')
        finally:
            connection.close()
    
    return render_template('docente/dashboard.html', 
                         estadisticas=estadisticas, 
                         cursos_recientes=cursos_recientes)

@app.route('/docente/cursos')
@require_role('docente')
def docente_cursos():
    """Gestión de cursos del docente"""
    connection = get_db_connection()
    cursos = []
    
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = """
                SELECT c.*, COUNT(i.estudiante_id) as total_estudiantes
                FROM cursos c 
                LEFT JOIN inscripciones i ON c.id = i.curso_id
                WHERE c.docente_id = %s 
                GROUP BY c.id
                ORDER BY c.nombre
            """
            cursor.execute(query, (session['user_id'],))
            cursos = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar los cursos', 'error')
        finally:
            connection.close()
    
    return render_template('docente/cursos.html', cursos=cursos)

@app.route('/docente/crear_curso', methods=['GET', 'POST'])
@require_role('docente')
def crear_curso():
    """Crear nuevo curso"""
    if request.method == 'POST':
        nombre = request.form['nombre']
        descripcion = request.form['descripcion']
        
        connection = get_db_connection()
        if connection:
            try:
                cursor = connection.cursor()
                query = "INSERT INTO cursos (nombre, descripcion, docente_id) VALUES (%s, %s, %s)"
                cursor.execute(query, (nombre, descripcion, session['user_id']))
                connection.commit()
                flash('Curso creado exitosamente', 'success')
                return redirect(url_for('docente_cursos'))
                
            except Error as e:
                flash('Error al crear el curso', 'error')
            finally:
                connection.close()
    
    return render_template('docente/crear_curso.html')

@app.route('/docente/gestionar_notas')
@require_role('docente')
def gestionar_notas():
    """Gestión de notas por curso"""
    connection = get_db_connection()
    cursos = []
    
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = """
                SELECT c.id, c.nombre, COUNT(i.estudiante_id) as total_estudiantes
                FROM cursos c 
                LEFT JOIN inscripciones i ON c.id = i.curso_id
                WHERE c.docente_id = %s 
                GROUP BY c.id
                HAVING total_estudiantes > 0
                ORDER BY c.nombre
            """
            cursor.execute(query, (session['user_id'],))
            cursos = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar los cursos', 'error')
        finally:
            connection.close()
    
    return render_template('docente/gestionar_notas.html', cursos=cursos)

@app.route('/docente/curso/<int:curso_id>/estudiantes')
@require_role('docente')
def ver_estudiantes_curso(curso_id):
    """Ver estudiantes de un curso específico"""
    connection = get_db_connection()
    estudiantes = []
    curso_info = None
    
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Verificar que el curso pertenece al docente
            cursor.execute("SELECT * FROM cursos WHERE id = %s AND docente_id = %s", 
                          (curso_id, session['user_id']))
            curso_info = cursor.fetchone()
            
            if not curso_info:
                flash('No tienes permisos para acceder a este curso', 'error')
                return redirect(url_for('gestionar_notas'))
            
            # Obtener estudiantes del curso
            query = """
                SELECT u.id, u.nombre, u.email, n.nota
                FROM usuarios u 
                JOIN inscripciones i ON u.id = i.estudiante_id 
                LEFT JOIN notas n ON u.id = n.estudiante_id AND n.curso_id = %s
                WHERE i.curso_id = %s
                ORDER BY u.nombre
            """
            cursor.execute(query, (curso_id, curso_id))
            estudiantes = cursor.fetchall()
            
        except Error as e:
            flash('Error al cargar los estudiantes', 'error')
        finally:
            connection.close()
    
    return render_template('docente/estudiantes_curso.html', 
                         curso=curso_info, 
                         estudiantes=estudiantes)

@app.route('/docente/actualizar_nota', methods=['POST'])
@require_role('docente')
def actualizar_nota():
    """Actualizar nota de un estudiante"""
    data = request.get_json()
    estudiante_id = data.get('estudiante_id')
    curso_id = data.get('curso_id')
    nota = data.get('nota')
    
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            # Verificar permisos
            cursor.execute("SELECT id FROM cursos WHERE id = %s AND docente_id = %s", 
                          (curso_id, session['user_id']))
            if not cursor.fetchone():
                return jsonify({'success': False, 'message': 'No tienes permisos'})
            
            # Insertar o actualizar nota
            query = """
                INSERT INTO notas (estudiante_id, curso_id, nota) 
                VALUES (%s, %s, %s) 
                ON DUPLICATE KEY UPDATE nota = %s, fecha_actualizacion = CURRENT_TIMESTAMP
            """
            cursor.execute(query, (estudiante_id, curso_id, nota, nota))
            connection.commit()
            
            return jsonify({'success': True, 'message': 'Nota actualizada exitosamente'})
            
        except Error as e:
            return jsonify({'success': False, 'message': f'Error: {e}'})
        finally:
            connection.close()
    
    return jsonify({'success': False, 'message': 'Error de conexión'})

# ==================== MANEJO DE ERRORES ====================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    flash('Error interno del servidor. Por favor, intenta más tarde.', 'error')
    return redirect(url_for('index'))

@app.errorhandler(403)
def forbidden(e):
    flash('No tienes permisos para acceder a esta página.', 'error')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)