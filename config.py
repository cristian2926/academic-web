import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'tu-clave-secreta-muy-segura'
    
    # Configuración de MySQL
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = ''  # Cambiar por tu contraseña
    MYSQL_DB = 'sistema_educativo_web'
    MYSQL_CURSORCLASS = 'DictCursor'
    
    # Configuración de sesión
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)