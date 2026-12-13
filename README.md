# Bimo — Aplicación de bienestar emocional

## 1. Descripción del proyecto

Bimo es una aplicación web de acompañamiento emocional orientada al bienestar de las personas en el contexto laboral. Utiliza una mascota virtual que acompaña al trabajador en el registro de su bienestar y entrega mensajes y sugerencias de autocuidado mediante respuestas predefinidas.

El proyecto busca facilitar el reconocimiento del estado emocional, favorecer la identificación de tendencias personales y promover el autocuidado, resguardando la privacidad de los registros individuales.

## 2. Objetivo del proyecto

Desarrollar una aplicación web que permita registrar voluntariamente el bienestar emocional, consultar la evolución personal e interactuar con una mascota virtual mediante respuestas basadas en reglas. Además, incorpora orientación preventiva e indicadores organizacionales agregados, considerando medidas de protección de la información personal.

## 3. Funcionalidades implementadas

### F1. Acceso y perfiles de usuario

- Inicio y cierre de sesión.
- Autenticación mediante correo electrónico y contraseña.
- Gestión de tres perfiles: administrador, trabajador y usuario organizacional.
- Control de acceso según el perfil.
- Administración de organizaciones y creación de usuarios desde el panel administrador.
- Asociación de usuarios a una organización.
- Protección de rutas según los permisos de cada perfil.
- Validación de correo electrónico y contraseñas.

### F2. Registro de bienestar

- Registro voluntario del bienestar por parte del trabajador.
- Selección obligatoria de una puntuación de bienestar de 1 a 5.
- Selección de una emoción.
- Posibilidad de asociar factores contextuales.
- Validación de los datos ingresados.
- Asociación de cada registro al trabajador autenticado.
- Actualización del registro existente cuando se realiza un nuevo registro durante el mismo día.
- Restricción del registro de bienestar al perfil trabajador.

### F3. Seguimiento personal

- Visualización del historial de registros de bienestar.
- Gráfico de evolución personal.
- Consulta exclusiva de los registros del trabajador autenticado.
- Protección de la información personal.
- Mensaje de privacidad que informa al trabajador que sus registros son personales.

### F4. Agente virtual Bimo

- Acompañamiento durante el registro de bienestar.
- Entrega de mensajes y sugerencias de autocuidado.
- Respuestas predefinidas según la puntuación y emoción seleccionadas.
- Diferentes respuestas para niveles de bienestar bajo, intermedio y alto.
- Funcionamiento mediante reglas, sin realizar diagnósticos clínicos.

### F5. Orientación preventiva

- Identificación de patrones de bienestar desfavorables.
- Detección de tres registros consecutivos con puntuaciones iguales o inferiores a 2.
- Presentación de mensajes de orientación preventiva al trabajador.
- Enfoque de autocuidado y prevención, sin realizar diagnósticos clínicos.

### F6. Indicadores organizacionales

- Panel de indicadores para el perfil organizacional.
- Visualización de información agregada de bienestar.
- Separación de la información según la organización correspondiente.
- Aplicación de un umbral mínimo de cinco participantes para presentar indicadores.
- Visualización de tendencias semanales y mensuales, respetando las condiciones de privacidad establecidas.
- Herramientas de consulta y visualización de información organizacional.

### Mejoras de interfaz y experiencia de usuario

- Actualización de la interfaz del panel organizacional.
- Ajustes de presentación y visualización de indicadores.
- Mejoras en las secciones de ayuda y sugerencias y configuración de cuenta.
- Ajustes en la navegación y retorno según el perfil de usuario.
- Incorporación de nuevos recursos visuales para la mascota virtual Bimo.

## 4. Perfiles de usuario

- **Administrador:** administra organizaciones y usuarios, y gestiona el acceso al sistema.
- **Trabajador:** registra su bienestar, consulta su historial personal e interactúa con Bimo.
- **Usuario organizacional:** consulta indicadores agregados correspondientes a su organización, sin acceso a los registros individuales de los trabajadores.

## 5. Tecnologías y herramientas utilizadas

- **Lenguaje de programación:** Python.
- **Backend:** Flask.
- **Frontend:** HTML, CSS y JavaScript.
- **Base de datos:** SQLite.
- **Gestión de datos:** Flask-SQLAlchemy.
- **Autenticación:** Flask-Login.
- **Seguridad de contraseñas:** Werkzeug Security.
- **Pruebas automatizadas:** pytest.
- **Editor de código:** Visual Studio Code.
- **Diseño de interfaces y mockups:** Figma.
- **Control de versiones:** Git y GitHub.

## 6. Estructura general del proyecto

```text
BIMO/
├── app.py
├── crear_admin.py
├── requirements.txt
├── README.md
├── CHANGELOG.md
├── tests/
│   └── test_bimo.py
├── static/
│   └── img/
│       └── bimo/
└── instance/
    └── bimo.db
```

La carpeta `instance/` contiene la base de datos local de la aplicación. Esta carpeta y el archivo de base de datos se generan durante la ejecución cuando corresponde. No deben incorporarse al repositorio bases de datos que contengan información real de usuarios.

## 7. Instalación y ejecución local

### Requisitos previos

- Python instalado.
- Git instalado.
- Acceso al repositorio de GitHub.

### 7.1. Obtener el proyecto

Clonar el repositorio:

```bash
git clone https://github.com/wiiken360/bimo-bienestar-emocional.git
```

Ingresar a la carpeta:

```bash
cd bimo-bienestar-emocional
```

### 7.2. Crear un entorno virtual

En Windows:

```bash
python -m venv .venv
```

Activar el entorno virtual mediante PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Alternativamente, desde CMD:

```cmd
.venv\Scripts\activate.bat
```

### 7.3. Instalar dependencias

Con el entorno virtual activado:

```bash
python -m pip install -r requirements.txt
```

### 7.4. Configurar la clave de seguridad

La aplicación utiliza la variable de entorno `SECRET_KEY` para proteger las sesiones de usuario.

En PowerShell se puede establecer una clave propia para la sesión actual mediante:

```powershell
$env:SECRET_KEY = "reemplazar-por-una-clave-segura"
```

Para entornos de producción se debe configurar una clave secreta propia, segura y no compartirla ni incorporarla al repositorio.

Si no se define esta variable, la aplicación utiliza una clave predeterminada destinada al desarrollo local.

### 7.5. Crear el primer administrador

Ejecutar desde la carpeta principal del proyecto:

```bash
python crear_admin.py
```

El programa solicitará los datos necesarios para crear el usuario administrador.

La contraseña debe tener al menos 10 caracteres. El sistema valida el correo electrónico y la coincidencia de las contraseñas. Las contraseñas se almacenan mediante mecanismos de hash y no en texto plano.

### 7.6. Ejecutar la aplicación

Con el entorno virtual activado:

```bash
python app.py
```

La aplicación crea automáticamente la carpeta de instancia y las tablas de la base de datos cuando se inicia en modo normal.

Abrir el navegador en:

http://127.0.0.1:5000/login

La aplicación utiliza SQLite para almacenar la información.

## 8. Ejecución de pruebas

El proyecto utiliza pytest para realizar pruebas automatizadas unitarias y de integración.

Con el entorno virtual activado, ejecutar:

```bash
python -m pytest -v
```

La suite de pruebas contempla validaciones de:

- Inicio de sesión y autenticación.
- Control de acceso según perfil.
- Validación de puntuaciones y emociones.
- Registro y actualización del bienestar.
- Historial y privacidad de los registros personales.
- Respuestas del agente virtual Bimo.
- Detección de patrones para la orientación preventiva F5.
- Umbrales de privacidad de los indicadores organizacionales F6.
- Separación de información entre organizaciones.
- Validación de correo electrónico.
- Gestión y cambio de contraseñas.
- Desactivación de cuentas y pérdida de sesiones activas.
- Asociación y actualización de factores contextuales.

**Resultado de la última ejecución de pruebas documentada: 45 pruebas aprobadas.**

Las pruebas utilizan una base de datos independiente para evitar modificar los datos de trabajo.

## 9. Privacidad y alcance

Bimo tiene un enfoque preventivo y de bienestar emocional. No realiza diagnósticos clínicos ni reemplaza la atención de profesionales de salud mental.

Los registros personales son privados y solo pueden ser consultados por el trabajador al que pertenecen.

Los indicadores organizacionales se presentan de forma agregada y consideran un mínimo de cinco participantes para evitar la exposición de información individual.

El sistema incorpora controles de acceso según los perfiles de usuario y separación de la información correspondiente a cada organización.

## 10. Uso de inteligencia artificial

Se utilizaron herramientas de asistencia basadas en inteligencia artificial como apoyo en tareas de planificación, redacción y desarrollo del proyecto.

La interacción del agente Bimo funciona mediante reglas y respuestas predefinidas, sin utilizar inteligencia artificial generativa para producir sus respuestas dentro de la aplicación.

## 11. Control de versiones

El proyecto utiliza Git y GitHub para administrar los cambios del código fuente y mantener un historial de versiones.

Se utiliza un archivo `CHANGELOG.md` para documentar las modificaciones relevantes.

La versión `v0.6.0` corresponde a la versión candidata de cierre del proyecto, que incorpora mejoras de interfaz, ajustes del panel organizacional y recursos visuales de la mascota virtual Bimo, junto con las funcionalidades y medidas de seguridad desarrolladas en las versiones anteriores.

## 12. Estado actual del proyecto

Bimo cuenta con la implementación de las seis funcionalidades definidas para su alcance: F1, F2, F3, F4, F5 y F6.

La aplicación permite gestionar los perfiles de usuario, registrar y consultar el bienestar personal, entregar orientación mediante la mascota virtual y visualizar indicadores organizacionales agregados.

Asimismo, dispone de pruebas automatizadas para validar las principales funcionalidades, controles de acceso y condiciones de privacidad.

El proyecto puede instalarse y ejecutarse localmente siguiendo las instrucciones descritas en este documento.