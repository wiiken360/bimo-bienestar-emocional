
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
    usuario = db.session.get(Usuario, int(usuario_id))

    if usuario and usuario.activo:
        return usuario

    return None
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

# Catálogo de factores que pueden influir en el bienestar
class Factor(db.Model):
    __tablename__ = "factor"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), unique=True, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)


# Valoración privada de factores asociada a un registro de bienestar
class RegistroFactor(db.Model):
    __tablename__ = "registro_factor"

    id = db.Column(db.Integer, primary_key=True)

    registro_bienestar_id = db.Column(
        db.Integer,
        db.ForeignKey("registro_bienestar.id"),
        nullable=False
    )

    factor_id = db.Column(
        db.Integer,
        db.ForeignKey("factor.id"),
        nullable=False
    )

    puntuacion = db.Column(db.Integer, nullable=False)

    registro_bienestar = db.relationship(
        "RegistroBienestar",
        backref=db.backref("factores", lazy=True)
    )

    factor = db.relationship("Factor")

    __table_args__ = (
        db.UniqueConstraint(
            "registro_bienestar_id",
            "factor_id",
            name="uq_registro_factor"
        ),
        db.CheckConstraint(
            "puntuacion BETWEEN 1 AND 5",
            name="ck_puntuacion_factor"
        ),
    )

# Crear las tablas al ejecutar la aplicación normalmente.
# Durante las pruebas se utilizará una base de datos independiente.
if os.environ.get("BIMO_TESTING") != "1":
    with app.app_context():
        db.create_all()

        factores_iniciales = [
            "Energía",
            "Estrés",
            "Relaciones",
            "Carga de trabajo",
            "Descanso",
            "Ambiente laboral",
            "Situación personal",
            "Situación económica"
        ]

        for nombre in factores_iniciales:
            factor_existente = Factor.query.filter_by(
                nombre=nombre
            ).first()

            if factor_existente is None:
                db.session.add(Factor(nombre=nombre))

        db.session.commit()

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


/* Contenedor de Bimo flotante */
.bimo-flotante .bimo-avatar {
    position: relative;
    width: 110px;
    height: 110px;
    display: inline-block;
    animation: respirar 2.5s ease-in-out infinite;
    filter: drop-shadow(0 5px 5px #00000020);
}

/* Imagen original transparente */
.bimo-flotante img.bimo-personaje {
    width: 100%;
    height: 100%;
    object-fit: contain;
    display: block;
}

/* Visor de ojos animados */
.bimo-avatar .visor-ojos {
    position: absolute;
    top: 45%;
    left: 29%;
    width: 42%;
    height: 12%;
    background: #0d2636;
    border-radius: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 5%;
    box-sizing: border-box;
}

/* Ojos luminosos */
.bimo-avatar .ojo {
    width: 23%;
    height: 75%;
    background: #66f3ff;
    border-radius: 50%;
    box-shadow: 0 0 8px #00e5ff, inset 0 0 3px #ffffff;
    transform-origin: center;
    animation: parpadearBimo 4.5s infinite;
    translate: var(--mirada-x, 0px) var(--mirada-y, 0px);
}
/* Modo sueño de Bimo */
.bimo-avatar.dormido .ojo {
    animation: none;
    transform: scaleY(0.08);
    transition: transform 0.5s ease;
}

.bimo-avatar.dormido {
    animation: respirarSueno 3s ease-in-out infinite;
}

.bimo-avatar.dormido::after {
    content: "Zzz";
    position: absolute;
    top: -12px;
    right: 5px;
    color: #66cfff;
    font-size: 19px;
    font-weight: bold;
    animation: burbujasSueno 2s ease-in-out infinite;
    pointer-events: none;
}

@keyframes respirarSueno {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(3px); }
}

@keyframes burbujasSueno {
    0%, 100% { opacity: 0.5; transform: translateY(3px); }
    50% { opacity: 1; transform: translateY(-4px); }
}

/* Parpadeo */
@keyframes parpadearBimo {
    0%, 92%, 100% {
        transform: scaleY(1);
    }
    96% {
        transform: scaleY(0.08);
    }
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

.bimo-flotante:hover .bimo-avatar {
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

/* Pestañas internas de Mi evolución */
.pestanas-evolucion {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 25px;
    padding-bottom: 12px;
    border-bottom: 1px solid #e2e9f5;
}

.pestana-evolucion {
    padding: 13px 20px;
    border: none;
    border-radius: 12px;
    background: #f0f4ff;
    color: #53617a;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.2s;
}

.pestana-evolucion:hover {
    background: #e3ebff;
}

.pestana-evolucion.activa {
    background: #6387e8;
    color: white;
    box-shadow: 0 4px 12px #6387e840;
}

.contenido-evolucion {
    display: none;
    animation: aparecerEvolucion 0.25s ease;
}

.contenido-evolucion.activa {
    display: block;
}
/* Selector visual de factores */
.opciones-factores {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
    margin: 18px 0 25px;
}

.opcion-factor {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 13px 15px;
    background: #f7f9ff;
    border: 1px solid #e2e9f5;
    border-radius: 13px;
    cursor: pointer;
    color: #53617a;
    font-size: 14px;
    font-weight: 600;
    transition: all 0.2s ease;
}

.opcion-factor:hover {
    background: #eef3ff;
    border-color: #a9bdf5;
    transform: translateY(-2px);
}

.opcion-factor:has(input:checked) {
    background: color-mix(in srgb, var(--color-factor) 12%, white);
    border: 1px solid var(--color-factor);
    color: var(--color-factor);
    box-shadow: 0 3px 10px color-mix(in srgb, var(--color-factor) 18%, transparent);
}

.opcion-factor input {
    accent-color: var(--color-factor, #6387e8);
}

.opcion-factor input {
    width: 17px;
    height: 17px;
    accent-color: #6387e8;
    cursor: pointer;
    flex-shrink: 0;
}

.selector-factor h3 {
    color: #34415a;
    margin-bottom: 5px;
}

@media (max-width: 600px) {
    .opciones-factores {
        grid-template-columns: 1fr;
    }
}
@keyframes aparecerEvolucion {
    from {
        opacity: 0;
        transform: translateY(5px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@media (max-width: 600px) {
    .pestanas-evolucion {
        flex-direction: column;
    }

    .pestana-evolucion {
        width: 100%;
    }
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

<style>
.factores-bienestar {
    margin-top: 22px;
    text-align: left;
}

.factores-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px;
    margin-top: 16px;
}

.factor-card {
    background: #ffffff;
    border: 1px solid #e5eaf2;
    border-radius: 14px;
    padding: 14px;
    box-shadow: 0 2px 7px rgba(0,0,0,0.04);
}

.factor-nombre {
    font-weight: 700;
    color: #34445f;
    margin-bottom: 12px;
}

.factor-opciones {
    display: flex;
    gap: 5px;
}

.factor-opciones input {
    display: none;
}

.factor-opciones label {
    flex: 1;
    text-align: center;
    cursor: pointer;
}

.factor-opciones label span {
    display: block;
    padding: 7px 2px;
    border-radius: 6px;
    background: #edf1f6;
    color: #64748b;
    font-size: 13px;
    font-weight: 600;
}

.factor-opciones input:checked + span {
    background: #3985ee;
    color: white;
}

.factor-limpiar {
    margin-top: 9px;
    font-size: 12px;
    color: #718096;
}

@media (max-width: 600px) {
    .factores-grid {
        grid-template-columns: 1fr;
    }
}
</style>

<div class="factores-bienestar">

    <h3>🌱 ¿Qué factores influyeron en tu bienestar hoy?</h3>

    <p style="font-size: 14px; color: #718096;">
        Selecciona los factores que quieras valorar.
        Todos son opcionales.
    </p>

    <div class="factores-grid">

        {% for factor in factores %}

        <div class="factor-card">

            <div class="factor-nombre">
                {{ factor.nombre }}
            </div>

            <div class="factor-opciones">

                {% for numero in range(1, 6) %}

                <label>
                    <input
                        type="radio"
                        name="factor_{{ factor.id }}"
                        value="{{ numero }}"
                    >
                    <span>{{ numero }}</span>
                </label>

                {% endfor %}

            </div>

            <label class="factor-limpiar">
                <input
                    type="radio"
                    name="factor_{{ factor.id }}"
                    value=""
                    checked
                >
                Sin respuesta
            </label>

        </div>

        {% endfor %}

    </div>

    <p style="font-size: 12px; color: #718096; margin-top: 14px;">
        🔒 Tus valoraciones son privadas y solo tú puedes consultarlas.
    </p>

</div>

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

        <!-- PESTAÑAS INTERNAS -->
        <div class="pestanas-evolucion">

            <button
                type="button"
                class="pestana-evolucion activa"
                onclick="mostrarPestanaEvolucion('bienestar', this)">
                📊 Mi evolución de bienestar
            </button>

            <button
                type="button"
                class="pestana-evolucion"
                onclick="mostrarPestanaEvolucion('factores', this)">
                🌱 Mi evolución de factores
            </button>

        </div>

        <!-- PESTAÑA BIENESTAR -->
        <div id="contenido-bienestar" class="contenido-evolucion activa">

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

        <!-- PESTAÑA FACTORES -->
        <div id="contenido-factores" class="contenido-evolucion">

            <h2>🌱 Mi evolución de factores</h2>

            <p>
                Observa cómo han cambiado los factores que influyen
                en tu bienestar a lo largo del tiempo.
            </p>

<div class="selector-factor">

    <h3>¿Qué factores quieres comparar?</h3>

    <p class="nota">
        Puedes seleccionar uno o varios factores.
    </p>

    <div class="opciones-factores">

        {% for factor in factores %}
        <label class="opcion-factor">
            <input
                type="checkbox"
                class="check-factor"
                value="{{ factor.nombre }}"
                onchange="dibujarGraficoFactor()">

            <span>{{ factor.nombre }}</span>
        </label>
        {% endfor %}

    </div>

</div>

<div id="graficoFactorContenedor"
     style="width: 100%; overflow-x: auto;">

    <svg id="graficoFactor"
         viewBox="0 0 700 300"
         style="width: 100%; min-width: 500px; display: block;">
    </svg>

</div>

<div id="detalleFactor"></div>

        </div>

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


<div class="bimo-avatar">

    <img
        class="bimo-personaje"
        id="personajeBimo"
        src="{{ url_for('static', filename='img/bimo/bimo_calma.png') }}"
        alt="Bimo, tu compañero de bienestar emocional">

    <div class="visor-ojos">
        <div class="ojo"></div>
        <div class="ojo"></div>
    </div>

</div>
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

    // Cambia la expresión del espacio personal y del chat,
    // pero no modifica la mascota flotante.
    ["bimoInicio", "bimoChat"].forEach(function(id) {
        const personaje = document.getElementById(id);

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


// ============================================
// CHATBOT BIMО - CONVERSACIÓN Y RESPUESTAS
// ============================================

let temaPendienteBimo = null;


// ============================================
// OPCIONES INICIALES DEL CHAT
// ============================================

function seleccionarOpcion(opcion) {

    const preguntas = {
        sentimientos: "Quiero hablar de cómo me siento",
        relajacion: "Necesito relajarme",
        consejo: "Quiero recibir un consejo"
    };

    agregarMensajeBimo(
        preguntas[opcion] || "Quiero conversar con Bimo",
        "usuario"
    );

    let respuesta = "";

    if (opcion === "sentimientos") {
        temaPendienteBimo = "sentimientos";
        respuesta = "¡Claro que sí! 💙 Estoy aquí para escucharte. ¿Cómo te has sentido últimamente? Puedes contarme si has estado feliz, triste, estresado, preocupado, enojado o si simplemente no sabes bien qué te pasa.";
    }

    else if (opcion === "relajacion") {
        temaPendienteBimo = "relajacion";
        respuesta = "Vamos a buscar un momento de tranquilidad. 🌿 Podemos probar una respiración pausada, escuchar música, hacer una pequeña caminata o simplemente descansar unos minutos. ¿Qué te gustaría intentar?";
    }

    else if (opcion === "consejo") {
        temaPendienteBimo = "consejo";
        respuesta = "¡Por supuesto! 😊 A veces conversar ayuda a mirar las cosas de otra manera. ¿Sobre qué necesitas un consejo? Puede ser algo del trabajo, una decisión, tus relaciones personales, la organización de tus tareas o el autocuidado.";
    }

    else {
        temaPendienteBimo = null;
        respuesta = "¡Aquí estoy! 💙 Cuéntame qué tienes en mente.";
    }

    agregarMensajeBimo(respuesta, "bimo");
}


// ============================================
// REACCIÓN EMOCIONAL DE BIMО
// ============================================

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
}


// ============================================
// PARPADEO DE BIMО
// ============================================

function iniciarParpadeoBimo() {

    const personaje = document.getElementById("personajeBimo");

    if (!personaje) return;

    const ojosAbiertos = "/static/img/bimo/bimo_calma_abiertos.png";
    const ojosCerrados = "/static/img/bimo/bimo_calma_parpadeo.png";

    personaje.src = ojosAbiertos;

    function programarParpadeo() {

        const espera = 4000 + Math.random() * 2000;

        setTimeout(function() {

            if (personaje.offsetParent !== null) {

                personaje.src = ojosCerrados;

                setTimeout(function() {
                    personaje.src = ojosAbiertos;
                    programarParpadeo();
                }, 220);

            } else {
                programarParpadeo();
            }

        }, espera);
    }

    programarParpadeo();
}


// ============================================
// MOVIMIENTO DE OJOS DE BIMО
// ============================================

function iniciarOjosBimo() {

    const mascota = document.querySelector(".bimo-avatar");
    const ojos = document.querySelectorAll(".bimo-avatar .ojo");

    if (!mascota || ojos.length === 0) return;

    let temporizadorSueno;

    function despertarBimo() {

        mascota.classList.remove("dormido");

        clearTimeout(temporizadorSueno);

        temporizadorSueno = setTimeout(function() {
            mascota.classList.add("dormido");
        }, 10000);
    }

    function moverOjos(evento) {

        despertarBimo();

        const rect = mascota.getBoundingClientRect();

        const centroX = rect.left + rect.width / 2;
        const centroY = rect.top + rect.height * 0.50;

        const deltaX = evento.clientX - centroX;
        const deltaY = evento.clientY - centroY;

        const distanciaMaxima = 3;

        const distancia = Math.min(
            distanciaMaxima,
            Math.hypot(deltaX, deltaY) * 0.015
        );

        const angulo = Math.atan2(deltaY, deltaX);

        const moverX = Math.cos(angulo) * distancia;
        const moverY = Math.sin(angulo) * distancia;

        ojos.forEach(function(ojo) {
            ojo.style.setProperty("--mirada-x", moverX + "px");
            ojo.style.setProperty("--mirada-y", moverY + "px");
        });
    }

    document.addEventListener("mousemove", moverOjos);
    document.addEventListener("keydown", despertarBimo);
    document.addEventListener("touchstart", despertarBimo);

    despertarBimo();
}


// ============================================
// ENVÍO Y PROCESAMIENTO DE MENSAJES
// ============================================

function enviarMensajeBimo(event) {

    event.preventDefault();

    const campo = document.getElementById("textoBimo");

    const texto = campo.value.trim();

    if (!texto) return;

    agregarMensajeBimo(texto, "usuario");

    campo.value = "";

    // Normalizar texto para reconocer tildes y mayúsculas.
    const mensaje = texto.toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/[¿?¡!,.;:]/g, " ")
        .replace(/\\s+/g, " ")
        .trim();

    // Reconocer frases completas o palabras.
// Reconocer frases completas o palabras.
function contiene(expresiones) {

    const texto = " " + mensaje + " ";

    return expresiones.some(function(expresion) {

        const frase = expresion.toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "");

        return texto.includes(" " + frase + " ");
    });
}

    function esAfirmacion() {
        return /^(si|claro|por supuesto|dale|ya|bueno|ok|okay|me parece|de acuerdo|esta bien|quiero|me gustaria|por favor)$/.test(mensaje);
    }

    function esNegacion() {
        return /^(no|no gracias|ahora no|prefiero que no|no quiero|mejor despues)$/.test(mensaje);
    }

    let reaccion = "bimo-calma";
    let respuesta = "";

    // ========================================
    // 1. PROTECCIÓN ANTE MENSAJES DE RIESGO
    // ========================================

    if (contiene([
        "quiero hacerme dano",
        "hacerme dano",
        "quiero quitarme la vida",
        "no quiero vivir",
        "quiero morir",
        "quiero suicidarme",
        "me quiero suicidar",
        "seria mejor estar muerto",
        "seria mejor estar muerta"
    ])) {

        reaccion = "bimo-triste";
        temaPendienteBimo = null;

        respuesta = "Gracias por confiarme algo tan importante. 💙 No tienes que enfrentar esto a solas. Me importa que puedas recibir apoyo de una persona de confianza ahora mismo y que le cuentes cómo te estás sintiendo. Si sientes que podrías hacerte daño o estás en peligro inmediato, busca atención de urgencia y procura permanecer acompañado. Soy un compañero virtual y no sustituyo la ayuda de un profesional.";

    }

    // ========================================
    // 2. CAMBIAR DE TEMA
    // ========================================

    else if (contiene([
        "hablemos de otra cosa",
        "cambiemos de tema",
        "quiero hablar de otra cosa",
        "dejemos ese tema",
        "mejor otra cosa",
        "cambiemos el tema"
    ])) {

        temaPendienteBimo = null;

        respuesta = "¡Por supuesto! 💙 Podemos conversar sobre lo que tú quieras. ¿Qué tienes en mente?";

    }

    // ========================================
    // 3. SOLICITUD DE RELAJACIÓN
    // ========================================

    else if (contiene([
        "necesito relajarme",
        "quiero relajarme",
        "ayudame a relajarme",
        "quiero tranquilizarme",
        "necesito tranquilidad",
        "quiero calmarme",
        "despejar la mente",
        "manejar la ansiedad",
        "necesito una pausa"
    ])) {

        reaccion = "bimo-calma";
        temaPendienteBimo = "relajacion";

        respuesta = "Vamos paso a paso. 🌿 Puedes probar una respiración tranquila: toma aire suavemente, suéltalo despacio y repite a tu propio ritmo. También podemos buscar otra alternativa, como caminar, escuchar música o descansar. ¿Cuál te gustaría probar?";

    }

    // ========================================
    // 4. SOLICITUD DE CONSEJO
    // ========================================

    else if (contiene([
        "quiero un consejo",
        "necesito un consejo",
        "dame un consejo",
        "que me aconsejas",
        "necesito orientacion",
        "que puedo hacer",
        "no se que hacer"
    ]) && temaPendienteBimo !== "estres-continuacion") {

        temaPendienteBimo = "consejo";

        respuesta = "Claro que sí. 💙 No siempre tenemos que encontrar todas las respuestas de inmediato. Cuéntame un poco más: ¿tu situación tiene que ver con el trabajo, una decisión personal, tus relaciones o cómo te has estado sintiendo?";

    }

    // ========================================
    // 5. CONTINUACIÓN DE RELAJACIÓN
    // ========================================

    else if (temaPendienteBimo === "relajacion") {

        reaccion = "bimo-calma";

        if (contiene([
            "respirar",
            "respiracion",
            "hacer respiraciones"
        ])) {

            respuesta = "Muy bien. 🌿 Busca una posición cómoda. Inhala suavemente y luego exhala de manera lenta, sin forzar la respiración. Repite durante un par de minutos si te resulta agradable. ¿Cómo te sientes ahora?";

        }

        else if (contiene([
            "caminar",
            "pasear",
            "salir a caminar",
            "tomar aire",
            "salir un rato"
        ])) {

            respuesta = "¡Buena idea! 💙 Si tienes la posibilidad, regálate unos minutos para caminar y cambiar de ambiente. No necesitas hacer una gran actividad; basta con darte ese espacio. ¿Crees que puedes hacerlo hoy?";

        }

        else if (contiene([
            "musica",
            "escuchar musica",
            "canciones"
        ])) {

            respuesta = "La música puede ser una buena compañía. 🎵 Puedes elegir algo que te transmita tranquilidad o que simplemente disfrutes. Date unos minutos sin exigencias. ¿Hay alguna canción que te ayude a sentirte mejor?";

        }

        else if (contiene([
            "descansar",
            "descanso",
            "dormir",
            "pausa",
            "desconectarme"
        ])) {

            respuesta = "Descansar también es una forma de cuidarte. 💙 Si puedes, deja por unos minutos las tareas pendientes, aléjate de las pantallas y date un espacio para recuperar energía. ¿En qué momento podrías hacerlo?";

            temaPendienteBimo = "relajacion-descanso";

        }

        else if (temaPendienteBimo === "relajacion-descanso" &&
            contiene([
                "ahora",
                "ahora podria",
                "mas tarde",
                "despues",
                "en la tarde",
                "en la noche",
                "cuando termine"
            ])) {

            respuesta = "¡Me parece muy bien! 💙 Intenta respetar ese pequeño espacio cuando llegue el momento. No tienes que resolverlo todo hoy.";

            temaPendienteBimo = null;

        }

        else if (esAfirmacion()) {

            respuesta = "¡Perfecto! 🌿 Elige una alternativa sencilla y hazla a tu ritmo. No necesitas sentirte completamente tranquilo de inmediato. ¿Qué opción prefieres: respirar, caminar, escuchar música o descansar?";

        }

        else if (esNegacion()) {

            respuesta = "Está bien. 💙 No tienes que hacer nada que no quieras. Podemos conversar un momento o simplemente pensar en qué necesitas ahora.";

            temaPendienteBimo = null;

        }

        else {

            respuesta = "Te escucho. 💙 ¿Qué es lo que más necesitas en este momento: tranquilidad, descansar, despejarte o conversar sobre lo que te preocupa?";

        }

    }

    // ========================================
    // 6. CONTINUACIÓN DE CONSEJOS
    // ========================================

    else if (temaPendienteBimo === "consejo") {

        reaccion = "bimo-calma";

        if (contiene([
            "trabajo",
            "laboral",
            "oficina",
            "colegas",
            "companeros",
            "jefe",
            "companerismo"
        ])) {

            respuesta = "En el trabajo puede ser útil separar lo que depende de ti de aquello que no puedes controlar. 💙 Intenta identificar una acción concreta que puedas realizar y, si necesitas apoyo, considera conversar con alguien de confianza. ¿Qué situación laboral te está preocupando?";

        }

        else if (contiene([
            "tareas",
            "pendientes",
            "administrativas",
            "administrativa",
            "organizarme",
            "organizar",
            "priorizar",
            "mucho trabajo",
            "muchas cosas"
        ])) {

            respuesta = "Cuando hay muchas tareas, intenta no resolverlas todas al mismo tiempo. 😊 Anota tus pendientes, identifica cuáles tienen una fecha límite y comienza por una tarea pequeña o urgente. ¿Qué pendientes tienes actualmente?";

            temaPendienteBimo = "estres-continuacion";

        }

        else if (contiene([
            "familia",
            "pareja",
            "amigo",
            "amiga",
            "relacion",
            "discusion",
            "pelea",
            "conflicto"
        ])) {

            respuesta = "Las relaciones pueden ser complejas y es importante darte tiempo para comprender lo que sientes. 💙 Si es posible, conversa desde la calma, expresa cómo te afectó la situación y escucha también a la otra persona. ¿Qué ocurrió?";

        }

        else if (contiene([
            "decision",
            "decidir",
            "elegir",
            "no se que elegir",
            "no se que decidir"
        ])) {

            respuesta = "Cuando tienes que tomar una decisión, puede ayudar escribir las alternativas, pensar en sus consecuencias y reconocer qué es lo más importante para ti. 🌿 ¿Qué opciones estás considerando?";

        }

        else if (contiene([
            "cansado",
            "cansada",
            "agotado",
            "agotada",
            "descansar",
            "autocuidado",
            "no tengo tiempo para mi",
            "necesito tiempo para mi"
        ])) {

            respuesta = "Recuerda que cuidar de ti también es importante. 💙 No necesitas esperar a estar completamente agotado para descansar. Intenta reservar un pequeño espacio para alguna actividad que disfrutes. ¿Qué te gustaría hacer por ti?";

        }

        else if (esAfirmacion()) {

            respuesta = "¡Te escucho! 😊 Cuéntame qué situación estás viviendo y podemos pensar juntos en algún paso que te ayude.";

        }

        else if (esNegacion()) {

            respuesta = "Está bien. 💙 No tienes que compartir nada que no quieras. Cuando necesites conversar, aquí estaré.";

            temaPendienteBimo = null;

        }

        else {

            respuesta = "Gracias por contarme. 💙 ¿Qué es lo que más te preocupa de esa situación? Podemos analizarlo paso a paso.";

        }

    }

    // ========================================
    // 7. CONTINUACIÓN DE ESTRÉS Y TRABAJO
    // ========================================

    else if (temaPendienteBimo === "estres-continuacion") {

        reaccion = "bimo-estres";

        if (contiene([
            "la mas facil",
            "mas facil",
            "la mas sencilla",
            "mas sencilla",
            "la mas simple",
            "mas simple"
        ])) {

            respuesta = "¡Excelente elección! 💙 Comenzar por la tarea más sencilla puede ayudarte a tomar impulso. Concéntrate en terminar esa primera actividad y después evalúa cómo continuar. ¡Un paso a la vez!";

            temaPendienteBimo = null;

        }

        else if (contiene([
            "la mas urgente",
            "mas urgente",
            "la urgente",
            "la que vence primero",
            "la que tiene plazo",
            "la que tiene fecha"
        ])) {

            respuesta = "¡Buena decisión! 💙 Resolver primero lo que tiene un plazo más cercano puede ayudarte a evitar preocupaciones posteriores. Concéntrate en esa tarea y luego revisa los demás pendientes.";

            temaPendienteBimo = null;

        }

        else if (contiene([
            "no se cual empezar",
            "no se por donde empezar",
            "no se por donde comenzar",
            "cual puedo empezar",
            "por cual empiezo",
            "muchas pero por cual empiezo",
            "no se que tarea empezar",
            "no se que hacer primero",
            "no se como organizarme",
            "no se como ordenar",
            "no se cual priorizar",
            "no se que priorizar"
        ])) {

            respuesta = "No te preocupes. 💙 Hagámoslo sencillo: primero identifica si alguna tarea tiene una fecha límite cercana. Si ninguna es urgente, puedes comenzar por la más fácil o la que te tome menos tiempo. ¿Tienes alguna tarea que debas entregar pronto?";

        }

        else if (contiene([
            "tengo mucho trabajo",
            "demasiado trabajo",
            "muchas tareas",
            "demasiadas tareas",
            "muchos pendientes",
            "tengo hartas cosas",
            "tengo hartas tareas",
            "tengo muchas cosas",
            "son muchas cosas",
            "son tareas administrativas",
            "tareas administrativas",
            "estoy colapsado",
            "estoy colapsada",
            "estoy bloqueado",
            "estoy bloqueada",
            "me siento sobrepasado",
            "me siento sobrepasada",
            "no me alcanza el tiempo",
            "no puedo con todo",
            "tengo una carga grande",
            "tengo demasiadas responsabilidades",
            "tengo varias cosas pendientes"
        ])) {

            respuesta = "Entiendo. 💙 Cuando se acumulan muchas responsabilidades, es normal que cueste saber por dónde comenzar. No tienes que resolverlo todo de una vez. Podemos ordenar los pendientes según su urgencia y el tiempo que requieren. ¿Qué tareas tienes que realizar?";

        }

        else if (contiene([
            "comenzare con esa",
            "empezare con esa",
            "empezare por esa",
            "voy a comenzar",
            "voy a empezar",
            "lo hare ahora",
            "la hare ahora",
            "comenzare ahora",
            "ya empece",
            "ya comence"
        ])) {

            respuesta = "¡Muy bien! 💙 Dar ese primer paso ya es un avance. Concéntrate en esa tarea sin preocuparte todavía por todas las demás. Cuando termines, puedes evaluar cómo continuar. ¡Confío en que puedes hacerlo!";

            temaPendienteBimo = null;

        }

        else if (contiene([
            "son administrativas",
            "administrativas",
            "administrativa",
            "informes",
            "documentos",
            "registros",
            "correos",
            "oficios",
            "redactar",
            "redaccion"
        ])) {

            respuesta = "Entiendo. 😊 Las tareas administrativas pueden acumularse fácilmente. Te propongo agrupar las que sean similares y comenzar por aquellas que tengan un plazo más cercano. ¿Hay algún informe, documento o trámite que debas terminar primero?";

        }

        else if (contiene([
            "descansar",
            "necesito descansar",
            "tomar una pausa",
            "estoy cansado",
            "estoy cansada",
            "no doy mas"
        ])) {

            respuesta = "También es importante reconocer cuándo necesitas descansar. 💙 Una pausa breve puede ayudarte a recuperar energía y retomar las actividades con más claridad. ¿Podrías regalarte unos minutos?";

            temaPendienteBimo = "relajacion-descanso";

        }

        else if (esAfirmacion()) {

            respuesta = "¡Perfecto! 💙 Entonces vamos paso a paso. Cuéntame cuáles son tus pendientes y podemos identificar juntos cuál conviene abordar primero.";

        }

        else if (esNegacion()) {

            respuesta = "Está bien. 💙 No tienes que resolverlo todo ahora. Podemos pensar en otra alternativa o simplemente conversar un momento.";

            temaPendienteBimo = null;

        }

        else {

            respuesta = "Te escucho. 💙 Para ayudarte a ordenar la situación, cuéntame qué tareas tienes pendientes o qué es lo que más te está complicando.";

        }

    }

    // ========================================
    // 8. SEGUIMIENTO DE EMOCIONES
    // ========================================

    else if (temaPendienteBimo === "sentimientos" ||
             (temaPendienteBimo && temaPendienteBimo.endsWith("-detalle"))) {

        if (contiene([
            "triste",
            "pena",
            "desanimado",
            "desanimada",
            "decepcionado",
            "decepcionada",
            "solo",
            "sola",
            "me siento mal"
        ])) {

            reaccion = "bimo-triste";
            temaPendienteBimo = "bimo-triste-detalle";

            respuesta = "Lamento que estés pasando por un momento así. 💙 A veces ayuda mucho poder expresar lo que llevamos dentro. ¿Ha ocurrido algo que te haya hecho sentir de esta manera?";

        }

        else if (contiene([
            "estres",
            "estresado",
            "estresada",
            "ansiedad",
            "ansioso",
            "ansiosa",
            "nervioso",
            "nerviosa",
            "agobiado",
            "agobiada",
            "colapsado",
            "colapsada",
            "sobrepasado",
            "sobrepasada"
        ])) {

            reaccion = "bimo-estres";
            temaPendienteBimo = "estres-continuacion";

            respuesta = "Parece que estás viviendo un momento de mucha tensión. 🌿 ¿Qué está generando principalmente ese estrés: el trabajo, las responsabilidades personales, el descanso o alguna otra situación?";

        }

        else if (contiene([
            "feliz",
            "contento",
            "contenta",
            "alegre",
            "alegria",
            "motivado",
            "motivada",
            "bien",
            "emocionado",
            "emocionada"
        ])) {

            reaccion = "bimo-feliz";
            temaPendienteBimo = "bimo-feliz-detalle";

            respuesta = "¡Qué bueno saberlo! 😊 Me alegra que estés teniendo un momento positivo. ¿Ha ocurrido algo especial o simplemente has tenido un buen día?";

        }

        else if (contiene([
            "miedo",
            "asustado",
            "asustada",
            "temor",
            "preocupado",
            "preocupada",
            "inseguro",
            "insegura"
        ])) {

            reaccion = "bimo-miedo";
            temaPendienteBimo = "bimo-miedo-detalle";

            respuesta = "Entiendo que sentir miedo o preocupación puede ser difícil. 💙 ¿Hay alguna situación específica que te esté generando esa sensación?";

        }

        else if (contiene([
            "enojo",
            "enojado",
            "enojada",
            "rabia",
            "molesto",
            "molesta",
            "furioso",
            "furiosa",
            "irritado",
            "irritada"
        ])) {

            reaccion = "bimo-enojo";
            temaPendienteBimo = "bimo-enojo-detalle";

            respuesta = "Es válido sentir enojo cuando algo nos afecta. 💙 ¿Quieres contarme qué ocurrió y qué fue lo que más te molestó?";

        }

        else if (contiene([
            "confundido",
            "confundida",
            "confusion",
            "no entiendo",
            "no se que hacer",
            "tengo dudas",
            "indeciso",
            "indecisa"
        ])) {

            reaccion = "bimo-confusion";
            temaPendienteBimo = "bimo-confusion-detalle";

            respuesta = "No tienes que tener todas las respuestas de inmediato. 💙 Podemos ordenar tus ideas poco a poco. ¿Qué situación te gustaría aclarar primero?";

        }

        else if (contiene([
            "tranquilo",
            "tranquila",
            "calmado",
            "calmada",
            "en calma",
            "relajado",
            "relajada",
            "en paz"
        ])) {

            reaccion = "bimo-calma";
            temaPendienteBimo = "bimo-calma-detalle";

            respuesta = "Me alegra saber que te sientes así. 🌿 ¿Hay algo que te haya ayudado a encontrar esa tranquilidad?";

        }

        else if (contiene([
            "cansado",
            "cansada",
            "agotado",
            "agotada",
            "sin energia",
            "sin fuerzas",
            "fatigado",
            "fatigada"
        ])) {

            reaccion = "bimo-calma";
            temaPendienteBimo = "bimo-cansancio-detalle";

            respuesta = "Parece que necesitas recuperar un poco de energía. 💙 ¿Has podido descansar lo suficiente o sientes que las responsabilidades te han agotado?";

        }

        else if (esAfirmacion()) {

            respuesta = "Te escucho. 💙 Puedes contarme con tranquilidad qué estás viviendo. No necesitas encontrar las palabras perfectas.";

        }

        else if (esNegacion()) {

            respuesta = "Está bien. 💙 No tienes que hablar si no lo deseas. Podemos conversar de otra cosa o buscar algo que te ayude a sentirte mejor.";

            temaPendienteBimo = null;

        }

        else {

            respuesta = "Gracias por compartirlo conmigo. 💙 Quiero comprender mejor cómo te sientes. ¿Podrías contarme un poquito más?";

        }

    }

    // ========================================
    // 9. RECONOCIMIENTO DE NUEVAS EMOCIONES
    // ========================================

    else if (contiene([
        "triste",
        "tristeza",
        "pena",
        "desanimado",
        "desanimada",
        "deprimido",
        "deprimida",
        "solo",
        "sola"
    ])) {

        reaccion = "bimo-triste";
        temaPendienteBimo = "sentimientos";

        respuesta = "Lamento que estés pasando por un momento difícil. 💙 ¿Quieres contarme qué ha ocurrido o qué te tiene así?";

    }

    else if (contiene([
        "estres",
        "estresado",
        "estresada",
        "estresante",
        "ansiedad",
        "ansioso",
        "ansiosa",
        "nervioso",
        "nerviosa",
        "agobiado",
        "agobiada",
        "colapsado",
        "colapsada",
        "sobrepasado",
        "sobrepasada"
    ])) {

        reaccion = "bimo-estres";
        temaPendienteBimo = "estres-continuacion";

        respuesta = "Parece que estás viviendo un momento de tensión. 🌿 ¿Quieres contarme qué está generando ese estrés? Puede ser algo del trabajo, de tu vida personal o varias cosas a la vez.";

    }

    else if (contiene([
        "feliz",
        "contento",
        "contenta",
        "alegre",
        "alegria",
        "motivado",
        "motivada"
    ])) {

        reaccion = "bimo-feliz";
        temaPendienteBimo = "sentimientos";

        respuesta = "¡Me alegra mucho saberlo! 😊 ¿Qué ha contribuido a que te sientas así?";

    }

    else if (contiene([
        "miedo",
        "asustado",
        "asustada",
        "temor",
        "preocupado",
        "preocupada",
        "inseguro",
        "insegura"
    ])) {

        reaccion = "bimo-miedo";
        temaPendienteBimo = "sentimientos";

        respuesta = "Entiendo que puedas sentir preocupación o miedo. 💙 ¿Quieres contarme qué está ocurriendo?";

    }

    else if (contiene([
        "enojo",
        "enojado",
        "enojada",
        "rabia",
        "molesto",
        "molesta",
        "furioso",
        "furiosa",
        "irritado",
        "irritada"
    ])) {

        reaccion = "bimo-enojo";
        temaPendienteBimo = "sentimientos";

        respuesta = "Es válido sentir enojo. 💙 ¿Quieres contarme qué ocurrió y qué te hizo sentir así?";

    }

    else if (contiene([
        "confundido",
        "confundida",
        "confusion",
        "tengo dudas",
        "indeciso",
        "indecisa"
    ])) {

        reaccion = "bimo-confusion";
        temaPendienteBimo = "sentimientos";

        respuesta = "No pasa nada si todavía no tienes claridad sobre lo que sientes. 💙 Podemos conversar poco a poco. ¿Qué te está generando dudas?";

    }

    else if (contiene([
        "tranquilo",
        "tranquila",
        "calmado",
        "calmada",
        "relajado",
        "relajada",
        "en calma"
    ])) {

        reaccion = "bimo-calma";
        temaPendienteBimo = "sentimientos";

        respuesta = "Me alegra saber que te sientes tranquilo. 🌿 ¿Qué te ha ayudado a encontrar esa calma?";

    }

    // ========================================
    // 10. RESPUESTA GENERAL
    // ========================================

    else {

        reaccion = "bimo-calma";

        respuesta = "Gracias por compartirlo conmigo. 💙 Quiero entender mejor lo que estás viviendo. ¿Podrías contarme un poco más? También puedes decirme si necesitas conversar, relajarte o recibir un consejo.";

    }

    // Mostrar expresión emocional.
    reaccionBimo(reaccion);

    // Mostrar respuesta de Bimo.
    setTimeout(function() {
        agregarMensajeBimo(respuesta, "bimo");
    }, 500);
}

document.addEventListener("DOMContentLoaded", function() {
    const ultimaEmocion = "{{ ultima_emocion }}";

    actualizarBimoRegistro(ultimaEmocion);

    iniciarOjosBimo();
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

// Datos privados de las valoraciones de factores del trabajador
const registrosFactoresGrafico = [
    {% for valor in registros_factores %}
    {
        fecha: "{{ valor.registro_bienestar.fecha.strftime('%d/%m/%Y') }}",
        factor: {{ valor.factor.nombre|tojson }},
        puntuacion: {{ valor.puntuacion }}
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

// Cambiar entre las pestañas de Mi evolución
function mostrarPestanaEvolucion(nombre, boton) {
    document.querySelectorAll(".contenido-evolucion").forEach(
        contenido => contenido.classList.remove("activa")
    );

    document.querySelectorAll(".pestana-evolucion").forEach(
        pestana => pestana.classList.remove("activa")
    );

    const contenidoSeleccionado = document.getElementById(
        "contenido-" + nombre
    );

    if (contenidoSeleccionado) {
        contenidoSeleccionado.classList.add("activa");
    }

    if (boton) {
        boton.classList.add("activa");
    }
}
// Dibujar gráfico de evolución de factores
// Gráfico comparativo de evolución de factores
function dibujarGraficoFactor() {

    const grafico = document.getElementById("graficoFactor");
    const detalle = document.getElementById("detalleFactor");

    const seleccionados = Array.from(
        document.querySelectorAll(".check-factor:checked")
    ).map(check => check.value);

    grafico.innerHTML = "";
    detalle.innerHTML = "";

    if (seleccionados.length === 0) {
        grafico.innerHTML = `
            <text x="350" y="150"
                  text-anchor="middle"
                  fill="#718096"
                  font-size="15">
                Selecciona uno o varios factores para comparar.
            </text>`;
        return;
    }

const coloresFactores = {
    "Energía": "#6387e8",
    "Estrés": "#28a879",
    "Relaciones": "#ed9b42",
    "Carga de trabajo": "#a477d5",
    "Descanso": "#e16b91",
    "Ambiente laboral": "#35a6b8",
    "Situación personal": "#8996a8",
    "Situación económica": "#c0a13d"
};
// Aplicar a cada tarjeta el color de su factor
document.querySelectorAll(".opcion-factor").forEach(opcion => {
    const nombreFactor = opcion.querySelector("input").value;
    const color = coloresFactores[nombreFactor] || "#6387e8";

    opcion.style.setProperty("--color-factor", color);
});

    const ancho = 700;
    const alto = 300;
    const izquierda = 65;
    const derecha = 25;
    const arriba = 30;
    const abajo = 55;

    const anchoUtil = ancho - izquierda - derecha;
    const altoUtil = alto - arriba - abajo;

    const fechas = [...new Set(
        registrosFactoresGrafico.map(registro => registro.fecha)
    )];

    const obtenerY = puntuacion =>
        arriba + ((5 - puntuacion) / 4) * altoUtil;

    const obtenerX = indice => {
        if (fechas.length === 1) {
            return izquierda + anchoUtil / 2;
        }

        return izquierda +
            (indice / (fechas.length - 1)) * anchoUtil;
    };

    // Dibujar escala vertical de 1 a 5
    for (let nivel = 1; nivel <= 5; nivel++) {

        const y = obtenerY(nivel);

        grafico.innerHTML += `
            <line x1="${izquierda}" y1="${y}"
                  x2="${ancho - derecha}" y2="${y}"
                  stroke="#e2e8f0"
                  stroke-dasharray="4 4"/>

            <text x="${izquierda - 15}" y="${y + 5}"
                  text-anchor="end"
                  fill="#718096"
                  font-size="12">
                ${nivel}
            </text>`;
    }

    // Dibujar fechas del eje horizontal
    fechas.forEach((fecha, indice) => {

        const x = obtenerX(indice);

        grafico.innerHTML += `
            <text x="${x}" y="${alto - 20}"
                  text-anchor="middle"
                  fill="#718096"
                  font-size="10">
                ${fecha}
            </text>`;
    });

    // Dibujar una línea por cada factor seleccionado
    seleccionados.forEach((factor, indiceFactor) => {

const color = coloresFactores[factor] || "#6387e8";

        const datos = registrosFactoresGrafico.filter(
            registro => registro.factor === factor
        );

        const puntos = datos.map(dato => {

            const indiceFecha = fechas.indexOf(dato.fecha);

            return {
                x: obtenerX(indiceFecha),
                y: obtenerY(dato.puntuacion),
                puntuacion: dato.puntuacion,
                fecha: dato.fecha
            };

        });

        // Unir los puntos disponibles del factor
        if (puntos.length > 1) {

            const coordenadas = puntos.map(
                punto => `${punto.x},${punto.y}`
            ).join(" ");

            grafico.innerHTML += `
                <polyline points="${coordenadas}"
                          fill="none"
                          stroke="${color}"
                          stroke-width="3"
                          stroke-linecap="round"
                          stroke-linejoin="round"/>`;
        }

        // Dibujar puntos y puntuaciones
        puntos.forEach(punto => {

            grafico.innerHTML += `
                <circle cx="${punto.x}" cy="${punto.y}"
                        r="6"
                        fill="${color}"
                        stroke="white"
                        stroke-width="2">
                    <title>
                        ${factor}: ${punto.puntuacion}/5
                        - ${punto.fecha}
                    </title>
                </circle>

                <text x="${punto.x}"
                      y="${punto.y - 12}"
                      text-anchor="middle"
                      fill="${color}"
                      font-size="12"
                      font-weight="bold">
                    ${punto.puntuacion}
                </text>`;
        });

        // Nombre y color del factor en la leyenda
        const leyendaY = 18 + indiceFactor * 18;

        grafico.innerHTML += `
            <rect x="480" y="${leyendaY - 9}"
                  width="10" height="10"
                  rx="3"
                  fill="${color}"/>

            <text x="495" y="${leyendaY}"
                  fill="#53617a"
                  font-size="11">
                ${factor}
            </text>`;
    });

    detalle.innerHTML = `
        <p class="nota">
            Comparación de ${seleccionados.length} factor(es).
            Escala de valoración de 1 a 5.
            Solo se muestran las fechas con valoraciones registradas.
        </p>`;
}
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
    total_registros = len(registros)
    distribucion = {}
    mostrar_distribucion = False
    tendencia_semanal = []
    tendencia_mensual = []

    if mostrar_indicadores and registros:
        promedio_bienestar = round(
            sum(r.puntuacion for r in registros) / len(registros), 2
        )

        # Distribución general de puntuaciones
        for puntuacion in range(1, 6):
            distribucion[puntuacion] = sum(
                1 for r in registros if r.puntuacion == puntuacion
            )

        mostrar_distribucion = True

        acumulado_semanal = {}
        acumulado_mensual = {}

        for registro in registros:
            fecha_registro = registro.fecha
            usuario_id = registro.usuario_id
            puntuacion = registro.puntuacion

            # Agrupar por semana
            anio, semana, _ = fecha_registro.isocalendar()
            clave_semanal = (anio, semana)

            if clave_semanal not in acumulado_semanal:
                acumulado_semanal[clave_semanal] = {}

            if usuario_id not in acumulado_semanal[clave_semanal]:
                acumulado_semanal[clave_semanal][usuario_id] = []

            acumulado_semanal[clave_semanal][usuario_id].append(puntuacion)

            # Agrupar por mes
            clave_mensual = (fecha_registro.year, fecha_registro.month)

            if clave_mensual not in acumulado_mensual:
                acumulado_mensual[clave_mensual] = {}

            if usuario_id not in acumulado_mensual[clave_mensual]:
                acumulado_mensual[clave_mensual][usuario_id] = []

            acumulado_mensual[clave_mensual][usuario_id].append(puntuacion)

        # Calcular promedio semanal, exigiendo cinco participantes
        for (anio, semana), trabajadores in sorted(acumulado_semanal.items()):
            if len(trabajadores) >= 5:
                promedios = [
                    sum(puntuaciones) / len(puntuaciones)
                    for puntuaciones in trabajadores.values()
                ]

                tendencia_semanal.append({
                    "periodo": f"Semana {semana} · {anio}",
                    "promedio": round(sum(promedios) / len(promedios), 2)
                })

        # Calcular promedio mensual, exigiendo cinco participantes
        meses = [
            "Enero", "Febrero", "Marzo", "Abril",
            "Mayo", "Junio", "Julio", "Agosto",
            "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]

        for (anio, mes), trabajadores in sorted(acumulado_mensual.items()):
            if len(trabajadores) >= 5:
                promedios = [
                    sum(puntuaciones) / len(puntuaciones)
                    for puntuaciones in trabajadores.values()
                ]

                tendencia_mensual.append({
                    "periodo": f"{meses[mes - 1]} {anio}",
                    "promedio": round(sum(promedios) / len(promedios), 2)
                })

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Bimo | Panel organizacional</title>
        <style>

* {
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', Arial, sans-serif;
    background: linear-gradient(135deg, #eef4ff, #f7f9ff);
    color: #263b60;
    margin: 0;
    padding: 35px 20px;
}

.contenedor {
    max-width: 1100px;
    margin: auto;
    background: #ffffff;
    padding: 35px;
    border-radius: 24px;
    box-shadow: 0 10px 35px rgba(38, 59, 96, 0.09);
}

h1 {
    font-size: 32px;
    color: #29466f;
    margin-bottom: 12px;
}

h2 {
    color: #31558b;
}

h3 {
    color: #405d87;
}

p {
    line-height: 1.6;
}

.tarjeta {
    background: #f5f7ff;
    padding: 25px;
    border-radius: 18px;
    margin: 22px 0;
    border: 1px solid #e6ebfa;
    box-shadow: 0 5px 15px rgba(38, 59, 96, 0.04);
    transition: transform 0.2s, box-shadow 0.2s;
}

.tarjeta:hover {
    transform: translateY(-3px);
    box-shadow: 0 9px 22px rgba(38, 59, 96, 0.09);
}

a {
    color: #527bea;
    text-decoration: none;
    font-weight: 600;
}

a:hover {
    text-decoration: underline;
}

@media (max-width: 600px) {
    body {
        padding: 15px 10px;
    }

    .contenedor {
        padding: 22px 16px;
    }

    h1 {
        font-size: 25px;
    }
}


.resumen-indicadores {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
    margin: 25px 0;
}

.tarjeta-indicador {
    background: linear-gradient(145deg, #f3f6ff, #eaf0ff);
    padding: 24px 15px;
    border-radius: 17px;
    border: 1px solid #e2eaff;
    text-align: center;
}

.tarjeta-indicador .icono {
    font-size: 28px;
}

.tarjeta-indicador .valor {
    display: block;
    font-size: 30px;
    font-weight: 700;
    color: #426bd0;
    margin: 10px 0 5px;
}

.tarjeta-indicador .descripcion {
    color: #64748b;
    font-size: 14px;
}

.grafico-puntuaciones {
    background: #ffffff;
    padding: 25px;
    border-radius: 17px;
    border: 1px solid #e6ebfa;
    margin-top: 22px;
    text-align: left;
}

.fila-barra {
    display: grid;
    grid-template-columns: 115px 1fr 45px;
    align-items: center;
    gap: 12px;
    margin: 18px 0;
    font-size: 14px;
}

.fondo-barra {
    height: 13px;
    background: #edf1fa;
    border-radius: 20px;
    overflow: hidden;
}

.relleno-barra {
    height: 100%;
    background: linear-gradient(90deg, #81a5f5, #527bea);
    border-radius: 20px;
}


/* Distribución visual de puntuaciones Bimo */
.lista-puntuaciones {
    display: flex;
    flex-direction: column;
    gap: 20px;
    margin-top: 25px;
}

.puntuacion-item {
    display: flex;
    flex-direction: column;
    gap: 9px;
}

.puntuacion-cabecera {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.puntuacion-carita {
    font-size: 29px;
    width: 38px;
    text-align: center;
}

.puntuacion-nombre {
    font-weight: 700;
    color: #405d87;
    flex: 1;
}

.puntuacion-datos {
    color: #71809a;
    font-size: 13px;
}

.puntuacion-fondo {
    height: 12px;
    background: #edf1fa;
    border-radius: 20px;
    overflow: hidden;
}

.puntuacion-relleno {
    height: 100%;
    background: linear-gradient(90deg, #81a5f5, #527bea);
    border-radius: 20px;
    transition: width 0.4s ease;
}

.nota-privacidad {
    margin-top: 25px;
    padding: 12px 15px;
    background: #f3f7ff;
    border-radius: 10px;
    color: #71809a;
    font-size: 12px;
    line-height: 1.5;
}

@media (max-width: 600px) {
    .puntuacion-datos {
        width: 100%;
        margin-left: 50px;
    }
}

@media (max-width: 650px) {
    .resumen-indicadores {
        grid-template-columns: 1fr;
    }

    .fila-barra {
        grid-template-columns: 90px 1fr 35px;
        gap: 7px;
    }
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

    <h2>📊 Indicadores generales de bienestar</h2>
    <p>Una mirada general al bienestar de los trabajadores participantes.</p>

    <div class="resumen-indicadores">

        <div class="tarjeta-indicador">
            <div class="icono">👥</div>
            <span class="valor">{{ participantes }}</span>
            <span class="descripcion">Trabajadores participantes</span>
        </div>

        <div class="tarjeta-indicador">
            <div class="icono">💙</div>
            <span class="valor">{{ promedio_bienestar }} / 5</span>
            <span class="descripcion">Promedio de bienestar</span>
        </div>

        <div class="tarjeta-indicador">
            <div class="icono">📋</div>
            <span class="valor">{{ total_registros }}</span>
            <span class="descripcion">Registros analizados</span>
        </div>

    </div>

<div class="pestanas-organizacionales">

    <div class="barra-pestanas">
        <button type="button" class="boton-pestana activa"
                onclick="mostrarPestana('puntuaciones', this)">
            📊 Puntuaciones
        </button>

        <button type="button" class="boton-pestana"
                onclick="mostrarPestana('tendencia', this)">
            📈 Tendencia
        </button>
    </div>


<div id="pestana-puntuaciones" class="contenido-pestana activa">

    <div class="grafico-puntuaciones">

        <h3>📊 Distribución de puntuaciones</h3>

        <p>
            ¿Cómo se sienten los trabajadores?
            Distribución de las valoraciones de bienestar registradas.
        </p>

{% if mostrar_distribucion %}

    {% set total_puntuaciones = distribucion.values()|sum %}

    {% set interpretaciones = {
        1: ('😞', 'Muy mal'),
        2: ('🙁', 'Mal'),
        3: ('😐', 'Regular'),
        4: ('🙂', 'Bien'),
        5: ('😄', 'Muy bien')
    } %}

    <div class="lista-puntuaciones">

        {% for puntuacion, cantidad in distribucion.items() %}

            {% set porcentaje = (cantidad / total_puntuaciones * 100) if total_puntuaciones > 0 else 0 %}

            <div class="puntuacion-item">

                <div class="puntuacion-cabecera">

                    <span class="puntuacion-carita">
                        {{ interpretaciones[puntuacion][0] }}
                    </span>

                    <span class="puntuacion-nombre">
                        {{ puntuacion }}/5 · {{ interpretaciones[puntuacion][1] }}
                    </span>

                    <span class="puntuacion-datos">
                        {{ porcentaje|round(1) }}%
                    </span>

                </div>

                <div class="puntuacion-fondo">
                    <div class="puntuacion-relleno"
                         style="width: {{ porcentaje }}%;">
                    </div>
                </div>

            </div>

        {% endfor %}

    </div>

    <div class="nota-privacidad">
        🔒 Resultados presentados mediante porcentajes agregados.
        No se muestran cantidades individuales por puntuación.
    </div>

{% else %}

    <div class="nota-privacidad">
        No hay suficientes participantes para mostrar los indicadores.
    </div>

{% endif %}

    </div>

</div>

    <div id="pestana-tendencia" class="contenido-pestana">
        <div class="grafico-puntuaciones">
            <h3>📈 Tendencia del bienestar organizacional</h3>
            <p>Consulta cómo evoluciona el promedio de bienestar.</p>

            <div class="selector-periodo">
                <button type="button" id="boton-semanal"
                        class="boton-periodo activo"
                        onclick="cambiarPeriodo('semanal')">
                    Semanal
                </button>

                <button type="button" id="boton-mensual"
                        class="boton-periodo"
                        onclick="cambiarPeriodo('mensual')">
                    Mensual
                </button>
            </div>

            <div class="contenedor-lineal">
                <canvas id="graficoTendencia"></canvas>
            </div>

            <p id="mensaje-tendencia" class="mensaje-tendencia"></p>
        </div>
    </div>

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

<style>
.barra-pestanas {
    display: flex;
    gap: 8px;
    border-bottom: 2px solid #e6ebfa;
    margin-top: 28px;
    flex-wrap: wrap;
}

.boton-pestana,
.boton-periodo {
    border: none;
    background: #f0f3fb;
    color: #52698d;
    padding: 13px 20px;
    border-radius: 10px 10px 0 0;
    cursor: pointer;
    font-weight: 600;
}

.boton-pestana.activa,
.boton-periodo.activo {
    background: #527bea;
    color: white;
}

.contenido-pestana {
    display: none;
}

.contenido-pestana.activa {
    display: block;
}

.selector-periodo {
    display: flex;
    gap: 10px;
    margin: 20px 0;
}

.boton-periodo {
    border-radius: 9px;
}


.contenedor-lineal {
    position: relative;
    width: 100%;
    height: 360px;
    margin: 20px 0 10px;
    overflow: hidden;
}

.contenedor-lineal canvas {
    display: block;
    width: 100%;
    height: 100%;
}


.mensaje-tendencia {
    color: #71809a;
    font-size: 13px;
}

@media (max-width: 600px) {
    .boton-pestana {
        flex: 1;
        padding: 11px 7px;
        font-size: 12px;
    }
}
</style>

<script>
const tendenciaSemanal = {{ tendencia_semanal | tojson }};
const tendenciaMensual = {{ tendencia_mensual | tojson }};

let periodoActual = "semanal";

function mostrarPestana(nombre, boton) {
    document.querySelectorAll(".contenido-pestana").forEach(p => {
        p.classList.remove("activa");
    });

    document.querySelectorAll(".boton-pestana").forEach(b => {
        b.classList.remove("activa");
    });

    document.getElementById("pestana-" + nombre).classList.add("activa");
    boton.classList.add("activa");

    if (nombre === "tendencia") {
        dibujarTendencia();
    }
}

function cambiarPeriodo(periodo) {
    periodoActual = periodo;

    document.getElementById("boton-semanal").classList.toggle(
        "activo", periodo === "semanal"
    );

    document.getElementById("boton-mensual").classList.toggle(
        "activo", periodo === "mensual"
    );

    dibujarTendencia();
}


function dibujarTendencia() {
    const canvas = document.getElementById("graficoTendencia");
    const mensaje = document.getElementById("mensaje-tendencia");

    if (!canvas || !mensaje) return;

    const datos = periodoActual === "semanal"
        ? tendenciaSemanal
        : tendenciaMensual;

    const rect = canvas.getBoundingClientRect();
    const ancho = rect.width;
    const alto = rect.height;

    if (ancho <= 0 || alto <= 0) return;

    const escala = window.devicePixelRatio || 1;

    canvas.width = Math.round(ancho * escala);
    canvas.height = Math.round(alto * escala);

    const ctx = canvas.getContext("2d");

    ctx.setTransform(escala, 0, 0, escala, 0, 0);
    ctx.clearRect(0, 0, ancho, alto);

    if (!datos.length) {
        mensaje.textContent =
            "Aún no existen períodos con cinco trabajadores participantes para mostrar esta tendencia.";

        return;
    }

    mensaje.textContent = datos.length === 1
        ? "Se muestra un período disponible. Se necesitan más períodos para observar una tendencia."
        : "Promedio de bienestar por período. Escala de 1 a 5.";

    // Espacio del gráfico
    const izquierda = 50;
    const derecha = 25;
    const arriba = 38;
    const abajo = 75;

    const anchoGrafico = ancho - izquierda - derecha;
    const altoGrafico = alto - arriba - abajo;

    // Escala vertical de 1 a 5
    ctx.font = "13px Arial";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#64748b";

    for (let nivel = 1; nivel <= 5; nivel++) {

        const y = arriba +
            altoGrafico * (5 - nivel) / 4;

        ctx.beginPath();
        ctx.strokeStyle = "#e7edf8";
        ctx.lineWidth = 1;

        ctx.moveTo(izquierda, y);
        ctx.lineTo(ancho - derecha, y);

        ctx.stroke();

        ctx.fillText(nivel, izquierda - 12, y);
    }

    // Calcular posición de cada período
    const puntos = datos.map((dato, i) => {

        const x = datos.length === 1
            ? izquierda + anchoGrafico / 2
            : izquierda + i * anchoGrafico /
              (datos.length - 1);

        const y = arriba +
            altoGrafico * (5 - dato.promedio) / 4;

        return { x, y, dato };
    });

    // Dibujar línea solamente cuando existen varios períodos
    if (puntos.length > 1) {

        ctx.beginPath();
        ctx.strokeStyle = "#527bea";
        ctx.lineWidth = 3;
        ctx.lineJoin = "round";
        ctx.lineCap = "round";

        puntos.forEach((p, i) => {
            if (i === 0) {
                ctx.moveTo(p.x, p.y);
            } else {
                ctx.lineTo(p.x, p.y);
            }
        });

        ctx.stroke();
    }

    // Dibujar puntos y etiquetas
    puntos.forEach((p, i) => {

        // Punto
        ctx.beginPath();
        ctx.arc(p.x, p.y, 6, 0, Math.PI * 2);

        ctx.fillStyle = "#527bea";
        ctx.fill();

        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Promedio
        ctx.fillStyle = "#344b70";
        ctx.font = "bold 12px Arial";
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";

        ctx.fillText(
            Number(p.dato.promedio).toFixed(2),
            p.x,
            p.y - 10
        );

        // Etiquetas horizontales, sin rotación
        const mostrarEtiqueta =
            datos.length <= 8 ||
            i % Math.ceil(datos.length / 8) === 0 ||
            i === datos.length - 1;

        if (mostrarEtiqueta) {

            const partes = p.dato.periodo.split(" · ");

            ctx.fillStyle = "#64748b";
            ctx.font = "11px Arial";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";

            ctx.fillText(
                partes[0],
                p.x,
                alto - 38
            );

            if (partes[1]) {
                ctx.fillText(
                    partes[1],
                    p.x,
                    alto - 20
                );
            }
        }
    });
}

window.addEventListener("resize", () => {
    if (document.getElementById("pestana-tendencia").classList.contains("activa")) {
        dibujarTendencia();
    }
});
</script>

    </body>
    </html>
""",
        usuario=current_user,
        organizacion=organizacion,
        participantes=participantes,
        mostrar_indicadores=mostrar_indicadores,
        promedio_bienestar=promedio_bienestar,
        total_registros=total_registros,
        distribucion=distribucion,
        mostrar_distribucion=mostrar_distribucion,
        tendencia_semanal=tendencia_semanal,
        tendencia_mensual=tendencia_mensual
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

                db.session.flush()

                # Eliminar valoraciones anteriores de este registro
                RegistroFactor.query.filter_by(
                    registro_bienestar_id=registro.id
                ).delete()

                # Guardar las nuevas valoraciones seleccionadas
                for factor in Factor.query.filter_by(activo=True).all():
                    valor = request.form.get(f"factor_{factor.id}")

                    if valor:
                        puntuacion_factor = int(valor)

                        if puntuacion_factor not in range(1, 6):
                            raise ValueError("Valoración de factor no válida")

                        nueva_valoracion = RegistroFactor(
                            registro_bienestar_id=registro.id,
                            factor_id=factor.id,
                            puntuacion=puntuacion_factor
                        )

                        db.session.add(nueva_valoracion)

                db.session.commit()

                mensaje = "¡Tu registro se guardó correctamente!"
                consejo = obtener_consejo(puntuacion, emocion)

            except (ValueError, KeyError, TypeError):
                db.session.rollback()
                mensaje = "No pudimos guardar el registro."
                consejo = "Selecciona una puntuación y una emoción válidas."

    registros = RegistroBienestar.query.filter_by(
        usuario_id=current_user.id
    ).order_by(
        RegistroBienestar.fecha.desc()
    ).limit(7).all()
    registros_factores = db.session.query(
    RegistroFactor
).join(
    RegistroBienestar
).filter(
    RegistroBienestar.usuario_id == current_user.id
).order_by(
    RegistroBienestar.fecha.asc()
).all()
    factores = Factor.query.filter_by(
    activo=True
).order_by(Factor.id).all()
    ultima_emocion = registros[0].emocion if registros else "calma"
    alerta_preventiva = detectar_patron_bienestar(registros)

    return render_template_string(
    PAGINA,
    mensaje=mensaje,
    consejo=consejo,
    registros=registros,
    factores=factores,
    registros_factores=registros_factores,
    ultima_emocion=ultima_emocion,
    alerta_preventiva=alerta_preventiva
)

if __name__ == "__main__":
    app.run(debug=True)
