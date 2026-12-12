
import os
from datetime import date
# Activar el modo de pruebas antes de importar la aplicación.
os.environ["BIMO_TESTING"] = "1"

import pytest
from flask import g

from app import app, db, Usuario, Organizacion, RegistroBienestar, RegistroFactor, Factor, obtener_consejo, detectar_patron_bienestar
from werkzeug.security import generate_password_hash

# Base de datos temporal en memoria.
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"
app.config["TESTING"] = True

@pytest.fixture()
def cliente():
    with app.app_context():

        # Verificar que las pruebas utilicen una base de datos temporal.
        assert db.engine.url.drivername == "sqlite"
        assert db.engine.url.database in (None, "")

        db.create_all()
        factores = [
            Factor(nombre="Energía", activo=True),
            Factor(nombre="Estrés", activo=True)
        ]

        db.session.add_all(factores)
        db.session.commit()

        organizacion = Organizacion(
            nombre="Organizacion de Prueba",
            activa=True
        )
        db.session.add(organizacion)
        db.session.commit()

        usuario = Usuario(
            nombre="Trabajador de Prueba",
            correo="trabajador@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )
        db.session.add(usuario)
        db.session.commit()
        usuario2 = Usuario(
            nombre="Segundo Trabajador de Prueba",
            correo="trabajador2@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )

        db.session.add(usuario2)
        db.session.commit()
        usuario_organizacional = Usuario(
            nombre="Encargado Organizacional",
            correo="organizacion@test.cl",
            contrasena_hash=generate_password_hash("OrgPrueba123"),
            rol="organizacional",
            organizacion_id=organizacion.id,
            activo=True
        )

        db.session.add(usuario_organizacional)
        db.session.commit()

        usuario_admin = Usuario(
            nombre="Administrador de Prueba",
            correo="admin@test.cl",
            contrasena_hash=generate_password_hash("AdminPrueba123"),
            rol="administrador",
            organizacion_id=organizacion.id,
            activo=True
        )

        db.session.add(usuario_admin)
        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()

def test_consejo_estres_bienestar_bajo():
    consejo = obtener_consejo(2, "estres")

    assert "pausa" in consejo.lower()
    assert "respirar" in consejo.lower()


def test_consejo_tristeza_bienestar_bajo():
    consejo = obtener_consejo(2, "tristeza")

    assert "confianza" in consejo.lower()
    assert "conversar" in consejo.lower()


def test_emociones_generan_consejos_diferentes():
    consejo_estres = obtener_consejo(2, "estres")
    consejo_tristeza = obtener_consejo(2, "tristeza")

    assert consejo_estres != consejo_tristeza


def test_consejo_bienestar_intermedio():
    consejo = obtener_consejo(3, "alegria")

    assert "alegría" in consejo.lower()

def test_trabajador_puede_iniciar_sesion(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        },
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"Mis registros recientes" in respuesta.data

def test_administrador_puede_iniciar_sesion(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "correo": "admin@test.cl",
            "contrasena": "AdminPrueba123"
        },
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert "Bimo | Administración".encode("utf-8") in respuesta.data
def test_trabajador_no_puede_acceder_al_panel_admin(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/admin")

    assert respuesta.status_code == 403


def test_trabajador_no_puede_acceder_al_panel_organizacional(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/organizacional")

    assert respuesta.status_code == 403

def test_usuario_organizacional_puede_acceder_a_su_panel(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        },
        follow_redirects=True
    )

    assert respuesta.status_code == 200, respuesta.data.decode("utf-8")



def test_usuario_organizacional_no_puede_acceder_al_panel_admin(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        }
    )

    respuesta = cliente.get("/admin")

    assert respuesta.status_code == 403
def test_trabajador_solo_visualiza_sus_propios_registros(cliente):
    trabajador1 = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    trabajador2 = Usuario.query.filter_by(
        correo="trabajador2@test.cl"
    ).first()

    registro1 = RegistroBienestar(
        fecha=date.today(),
        puntuacion=2,
        emocion="estres",
        usuario_id=trabajador1.id
    )

    registro2 = RegistroBienestar(
        fecha=date.today(),
        puntuacion=5,
        emocion="alegria",
        usuario_id=trabajador2.id
    )

    db.session.add_all([registro1, registro2])
    db.session.commit()

    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert b"Bienestar: 2/5" in respuesta.data
    assert b"Bienestar: 5/5" not in respuesta.data
def test_no_permite_puntuacion_fuera_de_rango(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/",
        data={
            "puntuacion": "6",
            "emocion": "estres"
        }
    )

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registros = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id
    ).count()

    assert respuesta.status_code == 200
    assert b"No pudimos guardar el registro." in respuesta.data
    assert registros == 0
def test_no_permite_emocion_no_reconocida(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/",
        data={
            "puntuacion": "3",
            "emocion": "ansiedad"
        }
    )

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registros = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id
    ).count()

    assert respuesta.status_code == 200
    assert b"No pudimos guardar el registro." in respuesta.data
    assert registros == 0
def test_actualiza_registro_existente_del_mismo_dia(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    # Primer registro: estrés, puntuación 2.
    cliente.post(
        "/",
        data={
            "puntuacion": "2",
            "emocion": "estres"
        }
    )

    # Segundo registro: calma, puntuación 4.
    respuesta = cliente.post(
        "/",
        data={
            "puntuacion": "4",
            "emocion": "calma"
        }
    )

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registros = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id,
        fecha=date.today()
    ).all()

    assert respuesta.status_code == 200
    assert len(registros) == 1
    assert registros[0].puntuacion == 4
    assert registros[0].emocion == "calma"

def test_administrador_no_puede_acceder_al_panel_organizacional(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "admin@test.cl",
            "contrasena": "AdminPrueba123"
        }
    )

    respuesta = cliente.get("/organizacional")

    assert respuesta.status_code == 403

def test_panel_organizacional_muestra_su_organizacion(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        }
    )

    respuesta = cliente.get("/organizacional")

    assert respuesta.status_code == 200
    assert b"Espacio organizacional Bimo" in respuesta.data
    assert b"Organizacion de Prueba" in respuesta.data

def test_panel_organizacional_protege_privacidad_con_menos_de_cinco_participantes(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        }
    )

    respuesta = cliente.get("/organizacional")

    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "Protección de privacidad" in contenido
    assert "Participantes actuales: 0" in contenido
    assert "Indicadores generales de bienestar" not in contenido

def test_panel_organizacional_muestra_indicadores_con_cinco_participantes(cliente):
    organizacion = Organizacion.query.first()

    for i in range(3, 6):
        trabajador = Usuario(
            nombre=f"Trabajador {i}",
            correo=f"trabajador{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )
        db.session.add(trabajador)
        db.session.flush()

        registro = RegistroBienestar(
            fecha=date.today(),
            puntuacion=4,
            emocion="calma",
            usuario_id=trabajador.id
        )
        db.session.add(registro)

    for correo in ["trabajador@test.cl", "trabajador2@test.cl"]:
        trabajador = Usuario.query.filter_by(correo=correo).first()

        registro = RegistroBienestar(
            fecha=date.today(),
            puntuacion=3,
            emocion="calma",
            usuario_id=trabajador.id
        )
        db.session.add(registro)

    db.session.commit()

    cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        }
    )

    respuesta = cliente.get("/organizacional")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "Indicadores generales de bienestar" in contenido
    assert '<span class="valor">5</span>' in contenido
    assert '<span class="descripcion">Trabajadores participantes</span>' in contenido
    assert "3.6 / 5" in contenido
    assert "Protección de privacidad" not in contenido
def test_usuario_organizacional_no_puede_registrar_bienestar(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "organizacion@test.cl",
            "contrasena": "OrgPrueba123"
        }
    )

    respuesta = cliente.get("/")

    assert respuesta.status_code == 403

def test_administrador_no_puede_registrar_bienestar(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "admin@test.cl",
            "contrasena": "AdminPrueba123"
        }
    )

    respuesta = cliente.get("/")

    assert respuesta.status_code == 403

def test_login_rechaza_contrasena_incorrecta(cliente):
    respuesta = cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "ContrasenaIncorrecta"
        }
    )

    assert respuesta.status_code == 200
    assert "Correo o contraseña incorrectos." in respuesta.get_data(as_text=True)

def test_pagina_principal_redirige_sin_sesion(cliente):
    respuesta = cliente.get("/")

    assert respuesta.status_code == 302
    assert "/login" in respuesta.location

def test_administrador_no_puede_crear_usuario_con_correo_invalido(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "admin@test.cl",
            "contrasena": "AdminPrueba123"
        }
    )

    respuesta = cliente.post(
        "/admin",
        data={
            "accion": "crear_usuario",
            "nombre_usuario": "Carlos Usuario",
            "correo": "carlosu@cl",
            "contrasena": "Contrasena123",
            "rol": "trabajador",
            "organizacion_id": "1"
        },
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"Debes ingresar un correo electr" in respuesta.data

    usuario = Usuario.query.filter_by(
        correo="carlosu@cl"
    ).first()

    assert usuario is None

def test_administrador_puede_crear_usuario_con_correo_valido(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "admin@test.cl",
            "contrasena": "AdminPrueba123"
        }
    )

    respuesta = cliente.post(
        "/admin",
        data={
            "accion": "crear_usuario",
            "nombre_usuario": "Carlos Usuario",
            "correo": "carlos@gmail.com",
            "contrasena": "Contrasena123",
            "rol": "trabajador",
            "organizacion_id": "1"
        },
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"Usuario creado correctamente" in respuesta.data

    usuario = Usuario.query.filter_by(
        correo="carlos@gmail.com"
    ).first()

    assert usuario is not None
    assert usuario.rol == "trabajador"

def test_f5_detecta_tres_registros_bajos():
    registros = [
        RegistroBienestar(puntuacion=2),
        RegistroBienestar(puntuacion=1),
        RegistroBienestar(puntuacion=2)
    ]

    assert detectar_patron_bienestar(registros) is True


def test_f5_no_detecta_con_solo_dos_registros():
    registros = [
        RegistroBienestar(puntuacion=1),
        RegistroBienestar(puntuacion=2)
    ]

    assert detectar_patron_bienestar(registros) is False


def test_f5_se_interrumpe_con_puntuacion_superior_a_dos():
    registros = [
        RegistroBienestar(puntuacion=2),
        RegistroBienestar(puntuacion=4),
        RegistroBienestar(puntuacion=1)
    ]

    assert detectar_patron_bienestar(registros) is False


def test_f5_no_detecta_tres_registros_superiores_a_dos():
    registros = [
        RegistroBienestar(puntuacion=3),
        RegistroBienestar(puntuacion=4),
        RegistroBienestar(puntuacion=5)
    ]

    assert detectar_patron_bienestar(registros) is False

def test_f5_muestra_alerta_al_trabajador_con_tres_registros_bajos(cliente):
    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registros = [
        RegistroBienestar(
            fecha=date(2026, 12, 6),
            puntuacion=2,
            emocion="estres",
            usuario_id=trabajador.id
        ),
        RegistroBienestar(
            fecha=date(2026, 12, 7),
            puntuacion=1,
            emocion="tristeza",
            usuario_id=trabajador.id
        ),
        RegistroBienestar(
            fecha=date(2026, 12, 8),
            puntuacion=2,
            emocion="estres",
            usuario_id=trabajador.id
        )
    ]

    db.session.add_all(registros)
    db.session.commit()

    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert "Bimo quiere acompañarte" in respuesta.get_data(as_text=True)


def test_trabajador_puede_acceder_a_cambiar_contrasena(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/cambiar-contrasena")

    assert respuesta.status_code == 200
    assert "Cambiar contraseña" in respuesta.get_data(as_text=True)


def test_cambiar_contrasena_rechaza_contrasena_actual_incorrecta(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/cambiar-contrasena",
        data={
            "contrasena_actual": "Incorrecta123",
            "nueva_contrasena": "NuevaClave2026",
            "confirmar_contrasena": "NuevaClave2026"
        }
    )

    assert "La contraseña actual es incorrecta." in respuesta.get_data(as_text=True)


def test_cambiar_contrasena_rechaza_confirmacion_diferente(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/cambiar-contrasena",
        data={
            "contrasena_actual": "Prueba12345",
            "nueva_contrasena": "NuevaClave2026",
            "confirmar_contrasena": "OtraClave2026"
        }
    )

    assert "Las nuevas contraseñas no coinciden." in respuesta.get_data(as_text=True)


def test_cambiar_contrasena_rechaza_menos_de_diez_caracteres(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/cambiar-contrasena",
        data={
            "contrasena_actual": "Prueba12345",
            "nueva_contrasena": "Corta123",
            "confirmar_contrasena": "Corta123"
        }
    )

    assert "al menos 10 caracteres" in respuesta.get_data(as_text=True)


def test_cambiar_contrasena_rechaza_reutilizar_contrasena_actual(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/cambiar-contrasena",
        data={
            "contrasena_actual": "Prueba12345",
            "nueva_contrasena": "Prueba12345",
            "confirmar_contrasena": "Prueba12345"
        }
    )

    assert "debe ser diferente a la actual" in respuesta.get_data(as_text=True)


def test_trabajador_puede_cambiar_contrasena_e_iniciar_sesion(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.post(
        "/cambiar-contrasena",
        data={
            "contrasena_actual": "Prueba12345",
            "nueva_contrasena": "NuevaClave2026",
            "confirmar_contrasena": "NuevaClave2026"
        }
    )

    assert "Tu contraseña fue actualizada correctamente" in respuesta.get_data(as_text=True)

    cliente.get("/logout")

    nuevo_login = cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "NuevaClave2026"
        },
        follow_redirects=True
    )

    assert nuevo_login.status_code == 200
    assert b"Mis registros recientes" in nuevo_login.data


def test_f6_tendencia_semanal_exige_cinco_participantes_en_el_periodo(cliente):
    organizacion = Organizacion.query.first()

    trabajadores = [
        Usuario.query.filter_by(correo="trabajador@test.cl").first(),
        Usuario.query.filter_by(correo="trabajador2@test.cl").first()
    ]

    for i in range(3, 6):
        trabajador = Usuario(
            nombre=f"Trabajador {i}",
            correo=f"trabajador{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )
        db.session.add(trabajador)
        trabajadores.append(trabajador)

    db.session.flush()

    # Cuatro trabajadores participan en una semana
    for trabajador in trabajadores[:4]:
        db.session.add(RegistroBienestar(
            fecha=date(2026, 12, 1),
            puntuacion=3,
            emocion="calma",
            usuario_id=trabajador.id
        ))

    # El quinto participa en otra semana del mismo mes
    db.session.add(RegistroBienestar(
        fecha=date(2026, 12, 15),
        puntuacion=4,
        emocion="alegria",
        usuario_id=trabajadores[4].id
    ))

    db.session.commit()

    cliente.post("/login", data={
        "correo": "organizacion@test.cl",
        "contrasena": "OrgPrueba123"
    })

    respuesta = cliente.get("/organizacional")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "const tendenciaSemanal = [];" in contenido
    assert "Diciembre 2026" in contenido


def test_f6_tendencia_mensual_exige_cinco_participantes_en_el_periodo(cliente):
    organizacion = Organizacion.query.first()

    trabajadores = [
        Usuario.query.filter_by(correo="trabajador@test.cl").first(),
        Usuario.query.filter_by(correo="trabajador2@test.cl").first()
    ]

    for i in range(3, 6):
        trabajador = Usuario(
            nombre=f"Trabajador {i}",
            correo=f"trabajador{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )
        db.session.add(trabajador)
        trabajadores.append(trabajador)

    db.session.flush()

    # Cuatro trabajadores participan durante diciembre
    for trabajador in trabajadores[:4]:
        db.session.add(RegistroBienestar(
            fecha=date(2026, 12, 1),
            puntuacion=3,
            emocion="calma",
            usuario_id=trabajador.id
        ))

    # El quinto participa durante enero
    db.session.add(RegistroBienestar(
        fecha=date(2027, 1, 15),
        puntuacion=4,
        emocion="alegria",
        usuario_id=trabajadores[4].id
    ))

    db.session.commit()

    cliente.post("/login", data={
        "correo": "organizacion@test.cl",
        "contrasena": "OrgPrueba123"
    })

    respuesta = cliente.get("/organizacional")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "const tendenciaMensual = [];" in contenido

def test_trabajador_visualiza_seccion_historial(cliente):
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert b"Mi historial" in respuesta.data
    assert b"seccion-historial" in respuesta.data


def test_trabajador_puede_guardar_factores_de_bienestar(cliente):
    cliente.post("/login", data={
        "correo": "trabajador@test.cl",
        "contrasena": "Prueba12345"
    })

    respuesta = cliente.post("/", data={
        "puntuacion": "4",
        "emocion": "calma",
        "factor_1": "5",
        "factor_2": "2"
    })

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registro = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id,
        fecha=date.today()
    ).first()

    assert respuesta.status_code == 200
    assert registro is not None
    assert len(registro.factores) == 2


def test_trabajador_puede_guardar_bienestar_sin_factores(cliente):
    cliente.post("/login", data={
        "correo": "trabajador@test.cl",
        "contrasena": "Prueba12345"
    })

    respuesta = cliente.post("/", data={
        "puntuacion": "4",
        "emocion": "calma"
    })

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registro = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id,
        fecha=date.today()
    ).first()

    assert respuesta.status_code == 200
    assert registro is not None
    assert len(registro.factores) == 0


def test_actualizar_registro_reemplaza_factores_anteriores(cliente):
    cliente.post("/login", data={
        "correo": "trabajador@test.cl",
        "contrasena": "Prueba12345"
    })

    # Primer registro: Energía y Estrés.
    cliente.post("/", data={
        "puntuacion": "2",
        "emocion": "estres",
        "factor_1": "2",
        "factor_2": "5"
    })

    # Segundo registro del mismo día: solo Energía.
    respuesta = cliente.post("/", data={
        "puntuacion": "4",
        "emocion": "calma",
        "factor_1": "4"
    })

    trabajador = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    registro = RegistroBienestar.query.filter_by(
        usuario_id=trabajador.id,
        fecha=date.today()
    ).first()

    assert respuesta.status_code == 200
    assert registro is not None
    assert registro.puntuacion == 4
    assert registro.emocion == "calma"
    assert len(registro.factores) == 1
    assert registro.factores[0].factor.nombre == "Energía"
    assert registro.factores[0].puntuacion == 4


def test_trabajador_solo_recibe_sus_propios_factores(cliente):
    trabajador1 = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    trabajador2 = Usuario.query.filter_by(
        correo="trabajador2@test.cl"
    ).first()

    factor = Factor.query.filter_by(nombre="Energía").first()

    registro1 = RegistroBienestar(
        fecha=date.today(),
        puntuacion=4,
        emocion="calma",
        usuario_id=trabajador1.id
    )

    registro2 = RegistroBienestar(
        fecha=date.today(),
        puntuacion=2,
        emocion="estres",
        usuario_id=trabajador2.id
    )

    db.session.add_all([registro1, registro2])
    db.session.flush()

    valoracion1 = RegistroFactor(
        registro_bienestar_id=registro1.id,
        factor_id=factor.id,
        puntuacion=5
    )

    valoracion2 = RegistroFactor(
        registro_bienestar_id=registro2.id,
        factor_id=factor.id,
        puntuacion=1
    )

    db.session.add_all([valoracion1, valoracion2])
    db.session.commit()

    cliente.post("/login", data={
        "correo": "trabajador@test.cl",
        "contrasena": "Prueba12345"
    })

    respuesta = cliente.get("/")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "registrosFactoresGrafico" in contenido
    assert "puntuacion: 5" in contenido
    assert "puntuacion: 1" not in contenido


def test_f6_no_incluye_datos_de_otra_organizacion(cliente):
    organizacion_principal = Organizacion.query.first()

    # Crear tres trabajadores adicionales en la organización principal.
    trabajadores_principales = [
        Usuario.query.filter_by(correo="trabajador@test.cl").first(),
        Usuario.query.filter_by(correo="trabajador2@test.cl").first()
    ]

    for i in range(3, 6):
        trabajador = Usuario(
            nombre=f"Trabajador Principal {i}",
            correo=f"principal{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion_principal.id,
            activo=True
        )
        db.session.add(trabajador)
        trabajadores_principales.append(trabajador)

    # Crear una segunda organización.
    otra_organizacion = Organizacion(
        nombre="Otra Organización",
        activa=True
    )
    db.session.add(otra_organizacion)
    db.session.flush()

    trabajadores_externos = []

    for i in range(1, 6):
        trabajador = Usuario(
            nombre=f"Trabajador Externo {i}",
            correo=f"externo{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=otra_organizacion.id,
            activo=True
        )
        db.session.add(trabajador)
        trabajadores_externos.append(trabajador)

    db.session.flush()

    # La organización principal tiene cinco registros con puntuación 2.
    for trabajador in trabajadores_principales:
        db.session.add(RegistroBienestar(
            fecha=date.today(),
            puntuacion=2,
            emocion="estres",
            usuario_id=trabajador.id
        ))

    # La otra organización tiene cinco registros con puntuación 5.
    for trabajador in trabajadores_externos:
        db.session.add(RegistroBienestar(
            fecha=date.today(),
            puntuacion=5,
            emocion="alegria",
            usuario_id=trabajador.id
        ))

    db.session.commit()

    cliente.post("/login", data={
        "correo": "organizacion@test.cl",
        "contrasena": "OrgPrueba123"
    })

    respuesta = cliente.get("/organizacional")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "Indicadores generales de bienestar" in contenido
    assert "2.0 / 5" in contenido
    assert "Otra Organización" not in contenido


def test_f6_no_muestra_indicadores_generales_con_cuatro_participantes(cliente):
    organizacion = Organizacion.query.first()

    trabajadores = [
        Usuario.query.filter_by(correo="trabajador@test.cl").first(),
        Usuario.query.filter_by(correo="trabajador2@test.cl").first()
    ]

    # Crear dos trabajadores adicionales.
    for i in range(3, 5):
        trabajador = Usuario(
            nombre=f"Trabajador {i}",
            correo=f"trabajador{i}@test.cl",
            contrasena_hash=generate_password_hash("Prueba12345"),
            rol="trabajador",
            organizacion_id=organizacion.id,
            activo=True
        )
        db.session.add(trabajador)
        trabajadores.append(trabajador)

    db.session.flush()

    # Registrar bienestar para los cuatro trabajadores.
    for trabajador in trabajadores:
        db.session.add(RegistroBienestar(
            fecha=date.today(),
            puntuacion=4,
            emocion="calma",
            usuario_id=trabajador.id
        ))

    db.session.commit()

    cliente.post("/login", data={
        "correo": "organizacion@test.cl",
        "contrasena": "OrgPrueba123"
    })

    respuesta = cliente.get("/organizacional")
    contenido = respuesta.get_data(as_text=True)

    assert respuesta.status_code == 200
    assert "Participantes actuales: 4" in contenido
    assert "Protección de privacidad" in contenido
    assert "Indicadores generales de bienestar" not in contenido

def test_usuario_desactivado_pierde_sesion_activa(cliente):
    # Iniciar sesión como trabajador.
    cliente.post(
        "/login",
        data={
            "correo": "trabajador@test.cl",
            "contrasena": "Prueba12345"
        }
    )

    # Desactivar la cuenta en el contexto de prueba actual.
    usuario = Usuario.query.filter_by(
        correo="trabajador@test.cl"
    ).first()

    usuario.activo = False
    db.session.commit()

    # Limpiar el usuario almacenado en el contexto actual.
    g.pop("_login_user", None)

    # Intentar acceder nuevamente a la página protegida.
    respuesta = cliente.get("/")

    assert respuesta.status_code == 302
    assert "/login" in respuesta.headers["Location"]