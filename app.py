
from datetime import date
import os
import re

from flask import Flask, render_template_string, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy

from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)

from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Configuración de seguridad y sesiones
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "bimo-clave-desarrollo-cambiar-en-produccion"
)
# Configuración de la base de datos
os.makedirs(app.instance_path, exist_ok=True)

if os.environ.get("BIMO_TESTING") == "1":
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bimo.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
# Configuración del sistema de autenticación
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Debes iniciar sesión para acceder."

def correo_valido(correo):
    patron = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"

    if not re.fullmatch(patron, correo):
        return False

    if ".." in correo:
        return False

    return True

# Modelo de organizaciones
class Organizacion(db.Model):
    __tablename__ = "organizacion"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    activa = db.Column(db.Boolean, default=True, nullable=False)


# Modelo de usuarios
class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    contrasena_hash = db.Column(db.String(255), nullable=False)

    rol = db.Column(db.String(30), nullable=False)

    organizacion_id = db.Column(
        db.Integer,
        db.ForeignKey("organizacion.id"),
        nullable=True
    )

    activo = db.Column(db.Boolean, default=True, nullable=False)

    organizacion = db.relationship(
        "Organizacion",
        backref="usuarios"
    )
    # Recuperar usuario cuando existe una sesión activa
@login_manager.user_loader
def cargar_usuario(usuario_id):
    return db.session.get(Usuario, int(usuario_id))
# Modelo inicial de los registros de bienestar
class RegistroBienestar(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    fecha = db.Column(db.Date, nullable=False)
    puntuacion = db.Column(db.Integer, nullable=False)
    emocion = db.Column(db.String(30), nullable=False)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id"),
        nullable=False
    )

    usuario = db.relationship(
        "Usuario",
        backref=db.backref("registros_bienestar", lazy=True)
    )

    __table_args__ = (
        db.UniqueConstraint(
            "fecha",
            "usuario_id",
            name="uq_fecha_usuario"
        ),
    )


# Crear las tablas al ejecutar la aplicación normalmente.
# Durante las pruebas se utilizará una base de datos independiente.
if os.environ.get("BIMO_TESTING") != "1":
    with app.app_context():
        db.create_all()

LOGIN_PAGINA = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bimo | Iniciar sesión</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #eef5ff;
            color: #293653;
            text-align: center;
            padding: 50px 15px;
        }
        .tarjeta {
            background: white;
            max-width: 380px;
            margin: auto;
            padding: 30px;
            border-radius: 24px;
            box-shadow: 0 8px 25px #cbd7e8;
        }
        .mascota { font-size: 75px; }
        input {
            width: 85%;
            padding: 12px;
            margin: 10px;
            border: 1px solid #ccd5e5;
            border-radius: 10px;
        }
        button {
            background: #6387e8;
            color: white;
            border: none;
            border-radius: 12px;
            padding: 12px 25px;
            cursor: pointer;
        }
        .error { color: #c0392b; }
    </style>
</head>
<body>
    <div class="tarjeta">
<div class="mascota">
    <img src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
         alt="Bimo"
         style="width: 110px; height: 110px; object-fit: contain;">
</div>
        <h2>¡Bienvenido a Bimo!</h2>
        <p>Ingresa a tu espacio de bienestar emocional.</p>

        <form method="POST">
            <input type="email" name="correo"
                   placeholder="Correo electrónico" required>

            <input type="password" name="contrasena"
                   placeholder="Contraseña" required>

            <br>
            <button type="submit">Iniciar sesión</button>
        </form>

        {% if error %}
            <p class="error">{{ error }}</p>
        {% endif %}
    </div>
  
</body>
</html>
"""
PANEL_ADMIN = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bimo | Administración</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #eef5ff;
            color: #293653;
            padding: 30px 15px;
        }
        .contenedor {
            max-width: 750px;
            margin: auto;
        }
        .tarjeta {
            background: white;
            padding: 25px;
            margin: 20px 0;
            border-radius: 20px;
            box-shadow: 0 8px 25px #cbd7e8;
        }
        input {
            padding: 12px;
            width: 90%;
            border: 1px solid #ccd5e5;
            border-radius: 10px;
            margin: 10px 0;
        }
        button {
            background: #6387e8;
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 10px;
            cursor: pointer;
        }
        .organizacion {
            background: #f4f7ff;
            padding: 12px;
            margin: 10px 0;
            border-radius: 10px;
        }
        a { color: #4568c5; }
    </style>
</head>
<body>
<div class="contenedor">

<h1>
    <img src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
         alt="Bimo"
         style="width: 45px; vertical-align: middle;">
    Panel de administración Bimo
</h1>
    <p>Bienvenido/a, {{ usuario.nombre }}.</p>

    <div class="tarjeta">
        <h2>🏢 Crear organización</h2>

        <form method="POST">
            <label>Nombre de la organización:</label><br>
            <input
                type="text"
                name="nombre"
                placeholder="Ejemplo: Empresa Bimo"
                maxlength="120"
                required
            >
            <br>
            <button type="submit">Crear organización</button>
        </form>

        {% if mensaje %}
            <p><strong>{{ mensaje }}</strong></p>
        {% endif %}
    </div>

    <div class="tarjeta">
        <h2>Organizaciones registradas</h2>

        {% if organizaciones %}
            {% for organizacion in organizaciones %}
                <div class="organizacion">
                    <strong>{{ organizacion.nombre }}</strong>
                    <br>
                    Estado:
                    {{ "Activa" if organizacion.activa else "Inactiva" }}
                </div>
            {% endfor %}
        {% else %}
            <p>Aún no hay organizaciones registradas.</p>
        {% endif %}
    </div>

 
<div class="tarjeta">
    <h2>👥 Crear usuario</h2>

    <form method="POST">
        <input type="hidden" name="accion" value="crear_usuario">

        <label>Nombre completo:</label>
        <input type="text" name="nombre_usuario"
               placeholder="Nombre del trabajador" required>

        <label>Correo electrónico:</label>
        <input type="email" name="correo"
               placeholder="correo@empresa.cl" required>

        <label>Contraseña inicial:</label>
        <input type="password" name="contrasena"
               minlength="10" required>

        <label>Perfil del usuario:</label>
        <select name="rol" required>
            <option value="trabajador">Trabajador</option>
            <option value="organizacional">Organizacional</option>
        </select>

        <label>Organización:</label>
        <select name="organizacion_id" required>
            <option value="">Seleccionar organización</option>
            {% for organizacion in organizaciones %}
                {% if organizacion.activa %}
                <option value="{{ organizacion.id }}">
                    {{ organizacion.nombre }}
                </option>
                {% endif %}
            {% endfor %}
        </select>

        <button type="submit">Crear usuario</button>
    </form>
</div>

<div class="tarjeta">
    <h2>👥 Usuarios registrados</h2>

    {% if usuarios %}
        {% for usuario_registrado in usuarios %}
            <div class="organizacion">
                <strong>{{ usuario_registrado.nombre }}</strong><br>
                Correo: {{ usuario_registrado.correo }}<br>
                Perfil: {{ usuario_registrado.rol }}<br>
                Organización:
                {{ usuario_registrado.organizacion.nombre
                   if usuario_registrado.organizacion else "Sin organización" }}
            </div>
        {% endfor %}
    {% else %}
        <p>Aún no hay usuarios registrados.</p>
    {% endif %}
</div>

<p><a href="{{ url_for('logout') }}">Cerrar sesión</a></p>
</div>
</body>
</html>
"""

PAGINA = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Bimo | Mi espacio emocional</title>

    

    <style>
        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #eef5ff;
            color: #293653;
        }

        /* Menú lateral */
        .menu-lateral {
            position: fixed;
            top: 0;
            left: 0;
            width: 245px;
            height: 100vh;
            background: white;
            padding: 28px 18px;
            box-shadow: 4px 0 18px #cbd7e840;
            display: flex;
            flex-direction: column;
            z-index: 10;
        }

        .logo {
            text-align: center;
            margin-bottom: 35px;
        }

        .logo-mascota {
            font-size: 55px;
        }

        .logo h2 {
            margin: 5px 0;
            color: #5275d5;
        }

        .logo p {
            font-size: 13px;
            color: #7b879d;
            margin: 5px 0;
        }

        .nav-boton {
            width: 100%;
            padding: 14px;
            margin: 5px 0;
            border: none;
            border-radius: 12px;
            background: transparent;
            color: #53617a;
            text-align: left;
            font-size: 15px;
            cursor: pointer;
        }

        .nav-boton:hover {
            background: #f0f4ff;
        }

        .nav-boton.activo {
            background: #e7edff;
            color: #4568c5;
            font-weight: bold;
        }

        .cerrar-sesion {
            margin-top: auto;
            padding: 13px;
            text-align: center;
            color: #63759c;
            text-decoration: none;
            border-radius: 12px;
        }

        .cerrar-sesion:hover {
            background: #f4f6fb;
        }

        /* Contenido principal */
        .contenido {
            margin-left: 245px;
            padding: 35px;
            min-height: 100vh;
        }

        .encabezado {
            margin-bottom: 28px;
        }

        .encabezado h1 {
            margin: 0 0 8px;
            font-size: 28px;
        }

        .encabezado p {
            color: #71809a;
            margin: 0;
        }

        .seccion {
            display: none;
            animation: aparecer 0.25s ease;
        }

        .seccion.activa {
            display: block;
        }

        @keyframes aparecer {
            from {
                opacity: 0;
                transform: translateY(5px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .tarjeta {
            background: white;
            max-width: 850px;
            padding: 28px;
            margin-bottom: 24px;
            border-radius: 20px;
            box-shadow: 0 8px 25px #cbd7e840;
        }

        .bienvenida {
            text-align: center;
            max-width: 650px;
        }

        .mascota {
            font-size: 85px;
        }

        .bienvenida h2 {
            color: #5275d5;
        }

        .formulario {
            margin-top: 25px;
        }

        .formulario label {
            display: block;
            margin: 18px 0 8px;
            font-weight: bold;
        }

        .formulario select {
            width: 100%;
            max-width: 350px;
            padding: 12px;
            border: 1px solid #ccd5e5;
            border-radius: 10px;
            background: white;
            font-size: 15px;
        }

        .boton-principal {
            background: #6387e8;
            color: white;
            border: none;
            border-radius: 12px;
            padding: 13px 22px;
            margin-top: 22px;
            cursor: pointer;
            font-size: 15px;
        }

        .boton-principal:hover {
            background: #4568c5;
        }

        .mensaje {
            margin-top: 20px;
            padding: 14px;
            background: #edf5ff;
            border-radius: 12px;
            line-height: 1.5;
        }

        .grafico {
            display: flex;
            align-items: flex-end;
            gap: 12px;
            height: 220px;
            padding: 20px 5px;
            overflow-x: auto;
        }

        .barra-contenedor {
            flex: 1;
            min-width: 35px;
            text-align: center;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
        }

        .barra-espacio {
            height: 145px;
            display: flex;
            align-items: flex-end;
            justify-content: center;
        }

        .barra {
            width: 70%;
            min-width: 18px;
            background: #6485ee;
            border-radius: 7px 7px 0 0;
        }

        .nota {
            color: #65718a;
            font-size: 13px;
        }

        .registro {
            background: #f4f7ff;
            padding: 16px;
            border-radius: 12px;
            margin: 12px 0;
            line-height: 1.7;
        }

        .sin-registros {
            color: #71809a;
            padding: 20px 0;
        }

        @media (max-width: 700px) {
            .menu-lateral {
                width: 100%;
                height: auto;
                position: relative;
                padding: 15px;
            }

            .logo {
                margin-bottom: 12px;
            }

            .logo-mascota {
                font-size: 38px;
            }

            .logo h2 {
                display: inline-block;
                margin-left: 8px;
            }

            .logo p {
                display: none;
            }

            .nav-boton {
                width: auto;
                margin: 3px;
                padding: 10px;
                font-size: 13px;
                text-align: center;
            }

            .navegacion {
                display: flex;
                justify-content: center;
                flex-wrap: wrap;
            }

            .cerrar-sesion {
                margin-top: 10px;
            }

            .contenido {
                margin-left: 0;
                padding: 22px 15px;
            }

            .encabezado h1 {
                font-size: 23px;
            }

            .tarjeta {
                padding: 20px;
            }
        }
            /* Mascota virtual Bimo */
        .bimo-flotante {
            position: fixed;
            right: 25px;
            bottom: 20px;
            z-index: 1000;
            border: none;
            background: transparent;
            cursor: pointer;
            display: flex;
            flex-direction: column;
            align-items: center;
        }

        .bimo-flotante .bimo-personaje {
            font-size: 75px;
            display: inline-block;
            animation: respirar 2.5s ease-in-out infinite;
            filter: drop-shadow(0 5px 5px #00000020);
        }
        .bimo-flotante img.bimo-personaje {
    width: 110px;
    height: 110px;
    object-fit: contain;
}
        /* Reacciones y movimientos de Bimo */
#personajeBimo.bimo-feliz {
    animation: bimoFeliz 0.8s ease-in-out;
}

#personajeBimo.bimo-triste {
    animation: bimoTriste 1.2s ease-in-out;
}

#personajeBimo.bimo-estres {
    animation: bimoEstres 1s ease-in-out;
}

#personajeBimo.bimo-enojo {
    animation: bimoEnojo 0.8s ease-in-out;
}

@keyframes bimoFeliz {
    0%, 100% { transform: translateY(0) rotate(0); }
    30% { transform: translateY(-22px) rotate(-12deg); }
    60% { transform: translateY(-10px) rotate(12deg); }
}

@keyframes bimoTriste {
    0%, 100% { transform: rotate(0); }
    50% { transform: rotate(-12deg) translateY(8px); }
}

@keyframes bimoEstres {
    0%, 100% { transform: translateX(0); }
    25% { transform: translateX(-5px); }
    50% { transform: translateX(5px); }
    75% { transform: translateX(-3px); }
}

@keyframes bimoEnojo {
    0%, 100% { transform: rotate(0); }
    25% { transform: rotate(-15deg); }
    50% { transform: rotate(15deg); }
    75% { transform: rotate(-8deg); }
}
        .bimo-flotante:hover .bimo-personaje {
            animation: saltito 0.5s ease;
        }

        .bimo-etiqueta {
            background: white;
            color: #5275d5;
            padding: 7px 15px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 13px;
            box-shadow: 0 3px 12px #00000018;
        }

        @keyframes respirar {
            0%, 100% { transform: translateY(0) scale(1); }
            50% { transform: translateY(-6px) scale(1.04); }
        }

        @keyframes saltito {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-15px); }
        }

        /* Ventana de conversación */
        .ventana-bimo {
            position: fixed;
            right: 25px;
            bottom: 125px;
            width: 350px;
            max-width: calc(100vw - 30px);
            height: 480px;
            max-height: calc(100vh - 160px);
            background: white;
            border-radius: 20px;
            box-shadow: 0 8px 35px #29365335;
            z-index: 999;
            display: none;
            flex-direction: column;
            overflow: hidden;
        }

        .ventana-bimo.abierta {
            display: flex;
            animation: aparecerBimo 0.25s ease;
        }

        @keyframes aparecerBimo {
            from { opacity: 0; transform: translateY(15px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .cabecera-bimo {
            background: #6387e8;
            color: white;
            padding: 15px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .cabecera-bimo h3 {
            margin: 0;
        }

        .cabecera-bimo button {
            background: transparent;
            border: none;
            color: white;
            font-size: 23px;
            cursor: pointer;
        }

        .mensajes-bimo {
            flex: 1;
            padding: 15px;
            overflow-y: auto;
            background: #f5f7ff;
        }

        .mensaje-bimo {
            background: white;
            padding: 12px;
            border-radius: 14px;
            margin-bottom: 12px;
            max-width: 90%;
            line-height: 1.5;
            font-size: 14px;
            box-shadow: 0 2px 5px #00000008;
        }

        .mensaje-usuario {
            background: #e3ebff;
            margin-left: auto;
        }

        .opciones-bimo {
            display: flex;
            flex-direction: column;
            gap: 8px;
            margin-top: 12px;
        }

        .opcion-bimo {
            background: white;
            border: 1px solid #d7e1fa;
            color: #4568c5;
            border-radius: 12px;
            padding: 10px;
            text-align: left;
            cursor: pointer;
            font-size: 13px;
        }

        .opcion-bimo:hover {
            background: #eaf0ff;
        }

        .entrada-bimo {
            display: flex;
            gap: 8px;
            padding: 12px;
            border-top: 1px solid #e5eaf5;
        }

        .entrada-bimo input {
            flex: 1;
            min-width: 0;
            border: 1px solid #ccd5e5;
            border-radius: 20px;
            padding: 11px;
            outline: none;
        }

        .entrada-bimo button {
            background: #6387e8;
            color: white;
            border: none;
            border-radius: 50%;
            width: 42px;
            height: 42px;
            cursor: pointer;
            font-size: 17px;
        }

        @media (max-width: 450px) {
            .ventana-bimo {
                right: 15px;
                bottom: 110px;
                width: calc(100vw - 30px);
            }

            .bimo-flotante {
                right: 12px;
                bottom: 10px;
            }

            .bimo-flotante .bimo-personaje {
                font-size: 62px;
            }
        }

/* Ajustes para aprovechar mejor la pantalla de inicio */
#seccion-inicio .encabezado {
    margin-bottom: 16px;
}

#seccion-inicio .encabezado h1 {
    font-size: 26px;
}

#seccion-inicio .tarjeta.bienvenida {
    padding: 16px 24px;
    margin-bottom: 0;
}

#seccion-inicio .mascota {
    font-size: 68px;
    line-height: 1;
}

#seccion-inicio .bienvenida h2 {
    margin: 8px 0;
}

#seccion-inicio .bienvenida > p {
    margin: 8px 0;
}

#seccion-inicio .formulario {
    margin-top: 12px;
}

#seccion-inicio .formulario label {
    margin: 10px 0 5px;
}

#seccion-inicio .formulario select {
    padding: 9px;
}

#seccion-inicio .boton-principal {
    margin-top: 14px;
    padding: 11px 22px;
}
.logo-mascota img {
    width: 75px;
    height: 75px;
    object-fit: contain;
}

    </style>
</head>

<body>

    <!-- MENÚ LATERAL -->
    <aside class="menu-lateral">

        <div class="logo">
<div class="logo-mascota">
    <img src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
         alt="Bimo">
</div>
            <h2>Bimo</h2>
            <p>Tu espacio de bienestar</p>
        </div>

        <nav class="navegacion">
            <button class="nav-boton activo"
                    onclick="mostrarSeccion('inicio', this)">
                🏠 Inicio
            </button>

            <button class="nav-boton"
                    onclick="mostrarSeccion('evolucion', this)">
                📊 Mi evolución
            </button>

<button class="nav-boton"
        onclick="mostrarSeccion('historial', this)">
    📅 Mi historial
</button>

<a class="nav-boton"
   href="{{ url_for('cambiar_contrasena') }}"
   style="display: block; text-decoration: none;">
    🔐 Cambiar contraseña
</a>

</nav>

        <a class="cerrar-sesion"
           href="{{ url_for('logout') }}">
            ↪ Cerrar sesión
        </a>

    </aside>


    <!-- CONTENIDO PRINCIPAL -->
    <main class="contenido">

        <!-- SECCIÓN INICIO -->
        <section id="seccion-inicio" class="seccion activa">

            <div class="encabezado">
                <h1>Mi espacio emocional</h1>
                <p>Un espacio para reconocer y cuidar tu bienestar.</p>
            </div>

            <div class="tarjeta bienvenida">

<div class="mascota">
    <img id="bimoInicio"
         src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
         alt="Bimo"
         style="width: 150px; height: 150px; object-fit: contain;">
</div>

                <h2>¡Hola! Soy Bimo</h2>

                <p>Estoy aquí para acompañarte.</p>

                <p><strong>¿Cómo te sientes hoy?</strong></p>

                <form method="POST" class="formulario">

                    <label for="puntuacion">
                        Tu nivel de bienestar:
                    </label>

                    <select name="puntuacion"
                            id="puntuacion"
                            required>
                        <option value="">Elige del 1 al 5</option>
                        <option value="1">1 - Muy bajo</option>
                        <option value="2">2 - Bajo</option>
                        <option value="3">3 - Intermedio</option>
                        <option value="4">4 - Bueno</option>
                        <option value="5">5 - Muy bueno</option>
                    </select>

                    <label for="emocion">
                        Selecciona una emoción:
                    </label>

                    <select name="emocion"
                            id="emocion"
                            onchange="actualizarBimoRegistro(this.value)"
                            required>
                        <option value="">Elige una emoción</option>
                        <option value="alegria">😊 Alegría</option>
                        <option value="tristeza">😔 Tristeza</option>
                        <option value="estres">😣 Estrés</option>
                        <option value="enojo">😠 Enojo</option>
                        <option value="miedo">😨 Miedo</option>
                        <option value="calma">😌 Calma</option>
                        <option value="confusion">🤔 No sé qué siento</option>
                    </select>

                    <br>

                    <button type="submit" class="boton-principal">
                        Guardar mi registro
                    </button>

                </form>

                {% if mensaje %}
                    <div class="mensaje">
                        <strong>{{ mensaje }}</strong>
                        <p>{{ consejo }}</p>
                    </div>
                {% endif %}

                {% if alerta_preventiva %}
    <div class="mensaje" style="background: #eaf4ff; border-left: 5px solid #4388d6; padding: 18px; margin-top: 18px; border-radius: 12px;">
        <strong>💙 Bimo quiere acompañarte</strong>
        <p>He notado que tus últimos registros reflejan un nivel de bienestar bajo. Recuerda que no tienes que enfrentar los momentos difíciles a solas.</p>
        <p>Te invito a hacer una pausa, identificar qué necesitas y buscar apoyo en alguien de confianza si lo consideras necesario. 🌿</p>
        <small>Este mensaje es una orientación preventiva y no constituye un diagnóstico psicológico.</small>
    </div>
{% endif %}

            </div>

        </section>


        <!-- SECCIÓN EVOLUCIÓN -->
        <section id="seccion-evolucion" class="seccion">

            <div class="encabezado">
                <h1>Mi evolución</h1>
                <p>Observa cómo ha evolucionado tu bienestar.</p>
            </div>

            <div class="tarjeta">

                <h2>📊 Mi evolución de bienestar</h2>

                {% if registros %}

<div id="graficoBienestar" style="width: 100%; overflow-x: auto;">
    <svg id="graficoLineas"
         viewBox="0 0 700 300"
         style="width: 100%; min-width: 500px; display: block;">
    </svg>
</div>


                    <p class="nota">
                        Evolución de tus últimos registros de bienestar.
                    </p>

                {% else %}

                    <p class="sin-registros">
                        Aún no tienes registros para mostrar tu evolución.
                    </p>

                {% endif %}

            </div>

        </section>


        <!-- SECCIÓN HISTORIAL -->
        <section id="seccion-historial" class="seccion">

            <div class="encabezado">
                <h1>Mi historial</h1>
                <p>Revisa tus registros de bienestar anteriores.</p>
            </div>

            <div class="tarjeta">

                <h2>📅 Mis registros recientes</h2>


                {% if registros %}

                    {% for registro in registros %}

                        <div class="registro">

                            <strong>
                                {{ registro.fecha.strftime('%d-%m-%Y') }}
                            </strong>

                            <br>

                            Bienestar: {{ registro.puntuacion }}/5

                            <br>

                            Emoción: {{ registro.emocion }}

                        </div>

                    {% endfor %}

                {% else %}

                    <p class="sin-registros">
                        Aún no tienes registros guardados.
                    </p>

                {% endif %}

                <p class="nota">
                    Tus registros son privados y solo tú puedes consultarlos.
                </p>

            </div>

        </section>

    </main>


    
    <!-- MASCOTA VIRTUAL BIM0 -->
    <button class="bimo-flotante"
            type="button"
            onclick="alternarBimo()"
            aria-label="Abrir conversación con Bimo">

        <img
    class="bimo-personaje"
    id="personajeBimo"
    src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
    alt="Bimo, tu compañero de bienestar emocional">
        <span class="bimo-etiqueta">¡Hola! Soy Bimo</span>

    </button>

    <!-- VENTANA DE CONVERSACIÓN -->
    <div class="ventana-bimo" id="ventanaBimo">

        <div class="cabecera-bimo">
            <div>
<strong>
    <img id="bimoChat"
         src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
         alt="Bimo"
         style="width: 30px; height: 30px; object-fit: contain; vertical-align: middle;">
    Bimo
</strong>
                <div style="font-size:12px;">Tu compañero emocional</div>
            </div>

            <button type="button"
                    onclick="alternarBimo()"
                    aria-label="Cerrar conversación">
                ×
            </button>
        </div>

        <div class="mensajes-bimo" id="mensajesBimo">

            <div class="mensaje-bimo">
                ¡Hola! Soy Bimo. 💙

                Estoy aquí para acompañarte.
                ¿Cómo te gustaría que te ayude hoy?

                <div class="opciones-bimo">

                    <button class="opcion-bimo"
                            onclick="seleccionarOpcion('sentimientos')">
                        💙 Quiero hablar de cómo me siento
                    </button>

                    <button class="opcion-bimo"
                            onclick="seleccionarOpcion('relajacion')">
                        🌿 Necesito relajarme
                    </button>

                    <button class="opcion-bimo"
                            onclick="seleccionarOpcion('consejo')">
                        😊 Quiero recibir un consejo
                    </button>

                </div>
            </div>

        </div>

        <form class="entrada-bimo" onsubmit="enviarMensajeBimo(event)">
            <input type="text"
                   id="textoBimo"
                   placeholder="Escríbele a Bimo..."
                   maxlength="300"
                   autocomplete="off"
                   required>

            <button type="submit" aria-label="Enviar mensaje">
                ➤
            </button>
        </form>

    </div>

    <!-- NAVEGACIÓN ENTRE SECCIONES -->
    <script>

        function mostrarSeccion(nombre, boton) {

            const secciones = document.querySelectorAll(".seccion");
            const botones = document.querySelectorAll(".nav-boton");

            secciones.forEach(function(seccion) {
                seccion.classList.remove("activa");
            });

            botones.forEach(function(elemento) {
                elemento.classList.remove("activo");
            });

            document.getElementById("seccion-" + nombre)
                    .classList.add("activa");

            boton.classList.add("activo");
        }

        
        // Abrir y cerrar la ventana de Bimo
function cambiarExpresionBimo(imagen) {
    const ruta = "/static/img/bimo/" + imagen;

    document.querySelectorAll(
        "#bimoInicio, #personajeBimo, #bimoChat"
    ).forEach(function(personaje) {
        if (personaje) {
            personaje.src = ruta;
        }
    });
}

function actualizarBimoRegistro(emocion) {
    const expresiones = {
        alegria: "bimo_alegria.png",
        tristeza: "bimo_tristeza.png",
        estres: "bimo_ansiedad.png",
        enojo: "bimo_enojo.png",
        miedo: "bimo_miedo.png",
        calma: "bimo_calma.png",
        confusion: "bimo_duda.png"
    };

    const imagen = expresiones[emocion] || "bimo_calma.png";

    cambiarExpresionBimo(imagen);
}
function alternarBimo() {
    const ventana = document.getElementById("ventanaBimo");
    const personaje = document.querySelector(".bimo-flotante");

    ventana.classList.toggle("abierta");

    if (ventana.classList.contains("abierta")) {
        personaje.style.display = "none";
    } else {
        personaje.style.display = "flex";
    }
}

        // Mostrar mensajes en la conversación
        function agregarMensajeBimo(texto, tipo) {
            const contenedor = document.getElementById("mensajesBimo");
            const mensaje = document.createElement("div");

            mensaje.className = "mensaje-bimo";

            if (tipo === "usuario") {
                mensaje.classList.add("mensaje-usuario");
            }

            mensaje.textContent = texto;
            contenedor.appendChild(mensaje);

            contenedor.scrollTop = contenedor.scrollHeight;
        }

        // Respuestas a las opciones iniciales
        function seleccionarOpcion(opcion) {

            const respuestas = {
                sentimientos:
                    "Te escucho. 💙 ¿Quieres contarme qué ha pasado o cómo te has sentido últimamente?",

                relajacion:
                    "Vamos a hacer una pausa. 🌿 Inhala lentamente, mantén el aire unos segundos y exhala con calma. Repite a tu ritmo.",

                consejo:
                    "Un pequeño paso también es un avance. 😊 Date un momento para reconocer qué necesitas hoy y qué puedes hacer por ti."
            };

            const preguntas = {
                sentimientos: "Quiero hablar de cómo me siento",
                relajacion: "Necesito relajarme",
                consejo: "Quiero recibir un consejo"
            };

            agregarMensajeBimo(preguntas[opcion], "usuario");
            agregarMensajeBimo(respuestas[opcion], "bimo");
        }

        // Enviar mensajes escritos por el trabajador

function reaccionBimo(tipo) {
    const expresiones = {
        "bimo-feliz": "bimo_alegria.png",
        "bimo-triste": "bimo_tristeza.png",
        "bimo-estres": "bimo_ansiedad.png",
        "bimo-enojo": "bimo_enojo.png",
        "bimo-miedo": "bimo_miedo.png",
        "bimo-confusion": "bimo_duda.png",
        "bimo-calma": "bimo_calma.png"
    };

    const imagen = expresiones[tipo] || "bimo_calma.png";

    cambiarExpresionBimo(imagen);

    const personaje = document.getElementById("personajeBimo");

    if (!personaje) return;

    personaje.classList.remove(
        "bimo-feliz",
        "bimo-triste",
        "bimo-estres",
        "bimo-enojo"
    );

    if (["bimo-feliz", "bimo-triste", "bimo-estres", "bimo-enojo"].includes(tipo)) {
        void personaje.offsetWidth;
        personaje.classList.add(tipo);

        setTimeout(function() {
            personaje.classList.remove(tipo);
        }, 1300);
    }
}
        function enviarMensajeBimo(event) {
            event.preventDefault();

            const campo = document.getElementById("textoBimo");
            const texto = campo.value.trim();

            if (!texto) return;

            agregarMensajeBimo(texto, "usuario");
            campo.value = "";

            const mensaje = texto.toLowerCase();
            let reaccion = "bimo-calma";
            let respuesta = "";

            if (mensaje.includes("triste") ||
                mensaje.includes("mal") ||
                mensaje.includes("pena")) {
                reaccion = "bimo-triste";

                respuesta = "Lamento que estés pasando por un momento difícil. 💙 ¿Quieres contarme un poco más? Recuerda que no tienes que enfrentar todo a solas.";

            } else if (mensaje.includes("estres") ||
                       mensaje.includes("ansiedad") ||
                       mensaje.includes("nervios")) {
                       reaccion = "bimo-estres";

                respuesta = "Parece que estás viviendo un momento de tensión. 🌿 Quizás una pequeña pausa y respirar tranquilamente pueda ayudarte.";

            } else if (mensaje.includes("feliz") ||
                       mensaje.includes("bien") ||
                       mensaje.includes("contento")) {
                       reaccion = "bimo-feliz";

                respuesta = "¡Me alegra mucho saberlo! 😊 ¿Qué crees que ha contribuido a que te sientas así?";
} else if (mensaje.includes("miedo") || mensaje.includes("asustado") || mensaje.includes("temor") || mensaje.includes("inseguro")) {
    reaccion = "bimo-miedo";
    respuesta = "Entiendo que puedas sentir miedo. 💙 Estoy aquí para escucharte. ¿Quieres contarme qué te está preocupando?";
                
} else if (mensaje.includes("enojo") ||
           mensaje.includes("rabia") ||
           mensaje.includes("molesto")) {

    reaccion = "bimo-enojo";
    respuesta = "Es válido sentir enojo. 💙 Puedes tomarte un momento para identificar qué lo provocó antes de actuar.";

} else if (mensaje.includes("no sé") ||
           mensaje.includes("no se") ||
           mensaje.includes("nose") ||
           mensaje.includes("confundido") ||
           mensaje.includes("confusión") ||
           mensaje.includes("confusion") ||
           mensaje.includes("duda") ||
           mensaje.includes("no entiendo")) {

    reaccion = "bimo-confusion";
    respuesta = "No pasa nada si todavía no tienes claridad sobre lo que sientes. 💙 Podemos ir descubriéndolo poco a poco. ¿Quieres que lo conversemos?";

} else {

    reaccion = "bimo-calma";
    respuesta = "Gracias por compartirlo conmigo. 💙 Me gustaría escucharte un poco más. ¿Puedes contarme cómo te has sentido con esa situación?";

}
            reaccionBimo(reaccion);
            setTimeout(function() {
                agregarMensajeBimo(respuesta, "bimo");
            }, 500);
        }
document.addEventListener("DOMContentLoaded", function() {
    const ultimaEmocion = "{{ ultima_emocion }}";
    actualizarBimoRegistro(ultimaEmocion);
});


// Datos reales de los registros de bienestar
const registrosGrafico = [
    {% for registro in registros|reverse %}
    {
        fecha: "{{ registro.fecha.strftime('%d/%m') }}",
        puntuacion: {{ registro.puntuacion }},
        emocion: "{{ registro.emocion }}"
    },
    {% endfor %}
];

// Dibujar gráfico de evolución
function dibujarGraficoBienestar() {
    const svg = document.getElementById("graficoLineas");

    if (!svg) return;

    const NS = "http://www.w3.org/2000/svg";
    const ancho = 700;
    const alto = 300;
    const izquierda = 55;
    const derecha = 665;
    const arriba = 35;
    const abajo = 235;

    svg.innerHTML = "";

    const emociones = {
        alegria: "😊",
        tristeza: "😔",
        estres: "😣",
        enojo: "😠",
        miedo: "😨",
        calma: "😌",
        confusion: "🤔"
    };

    function crearElemento(tipo, atributos, texto) {
        const elemento = document.createElementNS(NS, tipo);

        Object.entries(atributos).forEach(([clave, valor]) => {
            elemento.setAttribute(clave, valor);
        });

        if (texto !== undefined) {
            elemento.textContent = texto;
        }

        svg.appendChild(elemento);
        return elemento;
    }

    // Líneas horizontales y escala
    for (let nivel = 1; nivel <= 5; nivel++) {
        const y = abajo - ((nivel - 1) * (abajo - arriba) / 4);

        crearElemento("line", {
            x1: izquierda,
            y1: y,
            x2: derecha,
            y2: y,
            stroke: "#dce4f3",
            "stroke-dasharray": "4 4"
        });

        crearElemento("text", {
            x: 30,
            y: y + 4,
            fill: "#71809a",
            "font-size": 12,
            "text-anchor": "middle"
        }, nivel);
    }

    if (registrosGrafico.length === 0) return;

    const posiciones = registrosGrafico.map((registro, indice) => {
        const x = registrosGrafico.length === 1
            ? (izquierda + derecha) / 2
            : izquierda + indice * (derecha - izquierda) /
              (registrosGrafico.length - 1);

        const y = abajo - ((registro.puntuacion - 1) *
            (abajo - arriba) / 4);

        return { x, y, registro };
    });

    // Línea que une los registros
    const puntos = posiciones
        .map(p => `${p.x},${p.y}`)
        .join(" ");

    crearElemento("polyline", {
        points: puntos,
        fill: "none",
        stroke: "#6387e8",
        "stroke-width": 3,
        "stroke-linecap": "round",
        "stroke-linejoin": "round"
    });

    // Puntos, caritas y fechas
    posiciones.forEach(p => {
        const grupo = crearElemento("g", {});
        grupo.style.cursor = "pointer";

grupo.addEventListener("click", function() {
    mostrarDetalleRegistro(p.registro);
});

        const circulo = document.createElementNS(NS, "circle");
        circulo.setAttribute("cx", p.x);
        circulo.setAttribute("cy", p.y);
        circulo.setAttribute("r", 14);
        circulo.setAttribute("fill", "white");
        circulo.setAttribute("stroke", "#6387e8");
        circulo.setAttribute("stroke-width", 2);
        grupo.appendChild(circulo);

        const carita = document.createElementNS(NS, "text");
        carita.setAttribute("x", p.x);
        carita.setAttribute("y", p.y + 5);
        carita.setAttribute("font-size", 16);
        carita.setAttribute("text-anchor", "middle");
        carita.textContent = emociones[p.registro.emocion] || "💙";
        grupo.appendChild(carita);

        const titulo = document.createElementNS(NS, "title");
        titulo.textContent =
            p.registro.fecha + " | Bienestar: " +
            p.registro.puntuacion + "/5 | Emoción: " +
            p.registro.emocion;
        grupo.appendChild(titulo);

        svg.appendChild(grupo);

        crearElemento("text", {
            x: p.x,
            y: 265,
            fill: "#71809a",
            "font-size": 11,
            "text-anchor": "middle"
        }, p.registro.fecha);
    });
}

function mostrarDetalleRegistro(registro) {
    let tarjeta = document.getElementById("detalleRegistro");

    if (!tarjeta) {
        tarjeta = document.createElement("div");
        tarjeta.id = "detalleRegistro";

        tarjeta.style.cssText = `
            margin-top: 20px;
            padding: 18px;
            background: #f1f5ff;
            border-radius: 12px;
            color: #34415c;
            max-width: 350px;
        `;

        document.getElementById("graficoBienestar")
            .appendChild(tarjeta);
    }

    const emociones = {
        alegria: "😊 Alegría",
        tristeza: "😔 Tristeza",
        estres: "😣 Estrés",
        enojo: "😠 Enojo",
        miedo: "😨 Miedo",
        calma: "😌 Calma",
        confusion: "🤔 Confusión"
    };

    tarjeta.innerHTML = `
        <strong>Detalle del registro</strong>
        <p>📅 Fecha: ${registro.fecha}</p>
        <p>📊 Nivel de bienestar: ${registro.puntuacion} de 5</p>
        <p>💙 Emoción: ${
            emociones[registro.emocion] || "No identificada"
        }</p>
    `;
}

// Dibujar al cargar la página
dibujarGraficoBienestar();

    </script>

</body>
</html>
"""



@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.rol == "administrador":
            return redirect(url_for("panel_admin"))
        elif current_user.rol == "organizacional":
            return redirect(url_for("panel_organizacional"))
        return redirect(url_for("inicio"))

    error = None

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        contrasena = request.form.get("contrasena", "")

        usuario = Usuario.query.filter_by(
            correo=correo,
            activo=True
        ).first()

        if usuario and check_password_hash(
            usuario.contrasena_hash,
            contrasena
        ):
            login_user(usuario)

            if usuario.rol == "administrador":
                return redirect(url_for("panel_admin"))
            elif usuario.rol == "organizacional":
                return redirect(url_for("panel_organizacional"))

            return redirect(url_for("inicio"))

        error = "Correo o contraseña incorrectos."

    return render_template_string(
        LOGIN_PAGINA,
        error=error
    )

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/cambiar-contrasena", methods=["GET", "POST"])
@login_required
def cambiar_contrasena():
    mensaje = None
    error = None

    if request.method == "POST":
        contrasena_actual = request.form.get("contrasena_actual", "")
        nueva_contrasena = request.form.get("nueva_contrasena", "")
        confirmar_contrasena = request.form.get("confirmar_contrasena", "")

        if not check_password_hash(
            current_user.contrasena_hash,
            contrasena_actual
        ):
            error = "La contraseña actual es incorrecta."

        elif len(nueva_contrasena) < 10:
            error = "La nueva contraseña debe tener al menos 10 caracteres."

        elif nueva_contrasena != confirmar_contrasena:
            error = "Las nuevas contraseñas no coinciden."

        elif check_password_hash(
            current_user.contrasena_hash,
            nueva_contrasena
        ):
            error = "La nueva contraseña debe ser diferente a la actual."

        else:
            current_user.contrasena_hash = generate_password_hash(
                nueva_contrasena
            )
            db.session.commit()

            mensaje = "¡Tu contraseña fue actualizada correctamente!"

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Bimo | Cambiar contraseña</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #eef4ff;
                color: #263b60;
                padding: 40px 20px;
            }
            .contenedor {
                max-width: 450px;
                margin: auto;
                background: white;
                padding: 30px;
                border-radius: 20px;
                box-shadow: 0 8px 25px #00000012;
            }
            input {
                width: 100%;
                box-sizing: border-box;
                padding: 12px;
                margin: 8px 0 18px;
                border: 1px solid #ccd6e8;
                border-radius: 8px;
            }
            button {
                width: 100%;
                padding: 13px;
                background: #527bea;
                color: white;
                border: none;
                border-radius: 8px;
                cursor: pointer;
            }
            .mensaje { color: green; }
            .error { color: #c0392b; }
            a { color: #527bea; }
        </style>
    </head>
    <body>
        <div class="contenedor">
            <h2>🔐 Cambiar contraseña</h2>
            <p>Actualiza tu contraseña para mantener segura tu cuenta Bimo.</p>

            {% if mensaje %}
                <p class="mensaje">{{ mensaje }}</p>
            {% endif %}

            {% if error %}
                <p class="error">{{ error }}</p>
            {% endif %}

            <form method="POST">
                <label>Contraseña actual</label>
                <input type="password" name="contrasena_actual" required>

                <label>Nueva contraseña</label>
                <input type="password" name="nueva_contrasena"
                       minlength="10" required>

                <label>Confirmar nueva contraseña</label>
                <input type="password" name="confirmar_contrasena"
                       minlength="10" required>

                <button type="submit">Actualizar contraseña</button>
            </form>

            <p><a href="{{ url_for('inicio') }}">Volver a Bimo</a></p>
        </div>
    </body>
    </html>
    """, mensaje=mensaje, error=error)

@app.route("/admin", methods=["GET", "POST"])
@login_required

def panel_admin():
    if current_user.rol != "administrador":
        return "No tienes permisos para acceder a esta sección.", 403

    mensaje = None

    if request.method == "POST":
        accion = request.form.get("accion", "crear_organizacion")

        # Crear organización
        if accion == "crear_organizacion":
            nombre = request.form.get("nombre", "").strip()

            if not nombre:
                mensaje = "Debes ingresar un nombre."
            else:
                organizacion = Organizacion(nombre=nombre)
                db.session.add(organizacion)
                db.session.commit()
                mensaje = "¡Organización creada correctamente!"

        # Crear usuario
        elif accion == "crear_usuario":
            nombre = request.form.get("nombre_usuario", "").strip()
            correo = request.form.get("correo", "").strip().lower()
            contrasena = request.form.get("contrasena", "")
            rol = request.form.get("rol", "")
            organizacion_id = request.form.get("organizacion_id", "")

            if not nombre or not correo or not contrasena:
                mensaje = "Debes completar todos los campos."

            elif not correo_valido(correo):
                mensaje = "Debes ingresar un correo electrónico válido."

            elif len(contrasena) < 10:
                mensaje = "La contraseña debe tener al menos 10 caracteres."

            elif rol not in ["trabajador", "organizacional"]:
                mensaje = "El perfil seleccionado no es válido."

            elif Usuario.query.filter_by(correo=correo).first():
                mensaje = "Ya existe un usuario con ese correo."

            else:
                try:
                    organizacion = db.session.get(
                        Organizacion,
                        int(organizacion_id)
                    )
                except (ValueError, TypeError):
                    organizacion = None

                if organizacion is None or not organizacion.activa:
                    mensaje = "Debes seleccionar una organización activa."

                else:
                    nuevo_usuario = Usuario(
                        nombre=nombre,
                        correo=correo,
                        contrasena_hash=generate_password_hash(contrasena),
                        rol=rol,
                        organizacion_id=organizacion.id,
                        activo=True
                    )

                    db.session.add(nuevo_usuario)
                    db.session.commit()

                    mensaje = "¡Usuario creado correctamente!"

    organizaciones = Organizacion.query.order_by(
        Organizacion.id.desc()
    ).all()

    usuarios = Usuario.query.filter(
        Usuario.rol != "administrador"
    ).order_by(Usuario.id.desc()).all()

    return render_template_string(
        PANEL_ADMIN,
        usuario=current_user,
        organizaciones=organizaciones,
        usuarios=usuarios,
        mensaje=mensaje
    )


@app.route("/organizacional")
@login_required
def panel_organizacional():
    if current_user.rol != "organizacional":
        return "No tienes permisos para acceder a esta sección.", 403

    organizacion = current_user.organizacion

    if not organizacion:
        return "Tu usuario no tiene una organización asociada.", 403

    participantes = db.session.query(
        db.func.count(db.func.distinct(RegistroBienestar.usuario_id))
    ).join(
        Usuario,
        RegistroBienestar.usuario_id == Usuario.id
    ).filter(
        Usuario.organizacion_id == organizacion.id,
        Usuario.rol == "trabajador"
    ).scalar()

    mostrar_indicadores = participantes >= 5
    registros = RegistroBienestar.query.join(
        Usuario,
        RegistroBienestar.usuario_id == Usuario.id
    ).filter(
        Usuario.organizacion_id == organizacion.id,
        Usuario.rol == "trabajador"
    ).all()

    promedio_bienestar = None
    distribucion = {}

    if mostrar_indicadores and registros:
        promedio_bienestar = round(
            sum(r.puntuacion for r in registros) / len(registros), 2
        )

        for puntuacion in range(1, 6):
            distribucion[puntuacion] = sum(
                1 for r in registros if r.puntuacion == puntuacion
            )
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Bimo | Panel organizacional</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #eef4ff;
                color: #263b60;
                text-align: center;
                padding: 40px 20px;
            }
            .contenedor {
                max-width: 650px;
                margin: auto;
                background: white;
                padding: 35px;
                border-radius: 20px;
                box-shadow: 0 8px 25px #00000012;
            }
            .tarjeta {
                background: #f3f6ff;
                padding: 20px;
                border-radius: 12px;
                margin: 25px 0;
            }
            a {
                color: #527bea;
            }
        </style>
    </head>
    <body>
        <div class="contenedor">
            <h1>🏢 Espacio organizacional Bimo</h1>
            <p>Bienvenido/a, {{ usuario.nombre }}.</p>

            <div class="tarjeta">
                <h2>{{ organizacion.nombre }}</h2>
                <p>Panel de bienestar organizacional.</p>
            </div>

{% if mostrar_indicadores %}
    <div class="tarjeta">
        <h2>📊 Indicadores generales de bienestar</h2>

        <p><strong>Trabajadores participantes:</strong> {{ participantes }}</p>

        <p><strong>Promedio general de bienestar:</strong>
            {{ promedio_bienestar }} / 5
        </p>

        <h3>Distribución de puntuaciones</h3>

        {% for puntuacion, cantidad in distribucion.items() %}
            <p>
                Puntuación {{ puntuacion }}:
                {{ cantidad }} registros
            </p>
        {% endfor %}
    </div>
{% else %}
    <div class="tarjeta">
        <h2>🔒 Protección de privacidad</h2>
        <p>
            Los indicadores organizacionales estarán disponibles
            cuando existan al menos cinco trabajadores participantes.
        </p>
        <p>Participantes actuales: {{ participantes }}</p>
    </div>
{% endif %}

            <p>
                <a href="{{ url_for('logout') }}">Cerrar sesión</a>
            </p>
        </div>
    </body>
    </html>
""",
        usuario=current_user,
        organizacion=organizacion,
        participantes=participantes,
        mostrar_indicadores=mostrar_indicadores,
        promedio_bienestar=promedio_bienestar,
        distribucion=distribucion
    )

def detectar_patron_bienestar(registros):
    """
    Detecta tres registros consecutivos con puntuación
    igual o inferior a 2.
    """
    if len(registros) < 3:
        return False

    ultimos_registros = registros[:3]

    return all(
        registro.puntuacion <= 2
        for registro in ultimos_registros
    )

def obtener_consejo(puntuacion, emocion):

    # Bienestar bajo: mensajes de contención y autocuidado
    if puntuacion <= 2:
        consejos = {
            "estres": "Parece que estás pasando por un momento exigente. Intenta hacer una pausa y respirar tranquilamente. 💙",
            "tristeza": "Está bien no sentirse bien todo el tiempo. Puedes buscar a alguien de confianza para conversar. 💙",
            "enojo": "Cuando sientas enojo, intenta tomar distancia por un momento y recuperar la calma. 🌿",
            "miedo": "No tienes que enfrentar todo a solas. Acercarte a alguien de confianza puede ayudarte. 💙",
            "alegria": "Aunque hoy tu bienestar sea bajo, puedes reconocer los momentos que te generan alegría. 🌱",
            "calma": "Intenta conservar esos pequeños momentos de tranquilidad durante tu día. 🌿",
            "confusion": "Si sientes confusión, puedes tomarte un momento para ordenar tus ideas. 💙"
        }
        return consejos.get(
            emocion,
            "Gracias por compartir cómo te sientes. Recuerda que puedes buscar apoyo cuando lo necesites. 💙"
        )

    # Bienestar intermedio
    if puntuacion == 3:
        consejos = {
            "estres": "Identifica qué situación te está generando estrés y considera realizar una pausa. 🌿",
            "tristeza": "Puedes realizar una actividad agradable o conversar con alguien de confianza. 💙",
            "enojo": "Intenta reconocer qué provocó tu enojo y busca una forma tranquila de expresarlo. 🌱",
            "miedo": "Avanza paso a paso. No necesitas resolver todo de inmediato. 💙",
            "alegria": "Reconoce aquello que te hizo sentir alegría y piensa cómo puedes repetirlo. 🌱",
            "calma": "Qué bueno que encuentres momentos de calma. Intenta mantener ese espacio para ti. 🌿",
            "confusion": "Puedes tomarte un tiempo para identificar qué necesitas en este momento. 💙"
        }
        return consejos.get(
            emocion,
            "¿Qué pequeña acción podría ayudarte a sentirte mejor hoy? 🌿"
        )

    # Bienestar alto
    consejos = {
        "estres": "Aunque tu bienestar sea positivo, recuerda darte espacios de descanso para prevenir la sobrecarga. 🌿",
        "tristeza": "Reconoce lo que estás sintiendo y continúa dedicando tiempo a actividades que te hagan bien. 💙",
        "enojo": "Es positivo reconocer tus emociones. Sigue buscando formas saludables de expresarlas. 🌱",
        "miedo": "Reconoce tus avances y recuerda que puedes afrontar los desafíos paso a paso. 💙",
        "alegria": "¡Qué bueno que te sientas así! Identifica qué contribuye a tu bienestar y sigue cultivándolo. 🌻",
        "calma": "Disfruta este momento de tranquilidad y procura mantener hábitos que favorezcan tu bienestar. 🌿",
        "confusion": "Aunque tengas dudas, puedes confiar en tus recursos y avanzar paso a paso. 💙"
    }

    return consejos.get(
        emocion,
        "¡Gracias por compartir tu bienestar! Sigue cuidando de ti. 💙"
    )


@app.route("/", methods=["GET", "POST"])
@login_required
def inicio():
    if current_user.rol != "trabajador":
        return "No tienes permisos para acceder a esta sección.", 403

    mensaje = None
    consejo = None

    if request.method == "POST":

            try:
                puntuacion = int(request.form["puntuacion"])
                emocion = request.form["emocion"]

                emociones_validas = {
                    "alegria", "tristeza", "estres", "enojo",
                    "miedo", "calma", "confusion"
                }

                if puntuacion not in range(1, 6):
                    raise ValueError("Puntuación no válida")

                if emocion not in emociones_validas:
                    raise ValueError("Emoción no válida")

                hoy = date.today()

                registro = RegistroBienestar.query.filter_by(
                    fecha=hoy,
                    usuario_id=current_user.id
                ).first()

                if registro is None:
                    registro = RegistroBienestar(
                        fecha=hoy,
                        puntuacion=puntuacion,
                        emocion=emocion,
                        usuario_id=current_user.id
                    )
                    db.session.add(registro)
                else:
                    registro.puntuacion = puntuacion
                    registro.emocion = emocion

                db.session.commit()

                mensaje = "¡Tu registro se guardó correctamente!"
                consejo = obtener_consejo(puntuacion, emocion)

            except (ValueError, KeyError):
                db.session.rollback()
                mensaje = "No pudimos guardar el registro."
                consejo = "Selecciona una puntuación y una emoción válidas."

    registros = RegistroBienestar.query.filter_by(
        usuario_id=current_user.id
    ).order_by(
        RegistroBienestar.fecha.desc()
    ).limit(7).all()
    ultima_emocion = registros[0].emocion if registros else "calma"
    alerta_preventiva = detectar_patron_bienestar(registros)

    return render_template_string(
    PAGINA,
    mensaje=mensaje,
    consejo=consejo,
    registros=registros,
    ultima_emocion=ultima_emocion,
    alerta_preventiva=alerta_preventiva
)

if __name__ == "__main__":
    app.run(debug=True)
