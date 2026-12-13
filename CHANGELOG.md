# Historial de cambios - Bimo

Este archivo registra las versiones y principales modificaciones del proyecto Bimo.

## [0.6.0] - 2026-12-13

### Mejoras del panel organizacional e interfaz

- Actualización y mejora de la interfaz del panel organizacional.
- Incorporación y ajustes de las secciones de ayuda y sugerencias y configuración de cuenta.
- Corrección de la navegación de retorno según el perfil de usuario.
- Incorporación de la nueva imagen `bimo_asomado.png` para la mascota virtual Bimo.

### Validación

- 45 pruebas automatizadas aprobadas.
- Verificación de las funcionalidades existentes.
- Comprobación de controles de acceso y privacidad de la información.

## [0.5.0] - 2026-12-11

### Mejoras de seguridad y control de acceso

- Mejora del mecanismo de recuperación de usuarios autenticados mediante la validación del estado de actividad de la cuenta.
- Restricción del acceso a usuarios cuyas cuentas se encuentren desactivadas.
- Invalidación de sesiones activas cuando el usuario asociado ha sido desactivado.
- Incorporación de una prueba automatizada para verificar la pérdida de acceso de usuarios desactivados.

### Validación

- 45 pruebas automatizadas aprobadas.
- Verificación de privacidad entre organizaciones.
- Verificación del umbral mínimo de cinco participantes para la visualización de indicadores organizacionales.
- Verificación del control de acceso tras la desactivación de una cuenta.

## [0.4.0] - 2026-12-11

### Seguimiento comparativo de factores de bienestar

- Incorporación de una nueva pestaña «Mi evolución de factores» dentro de la sección de seguimiento personal.
- Implementación de un gráfico de líneas comparativo que permite visualizar simultáneamente varios factores de bienestar.
- Incorporación de selección múltiple para activar y desactivar los factores que se desean comparar.
- Asignación de colores diferenciados y permanentes para cada factor.
- Incorporación de puntuaciones numéricas sobre los puntos del gráfico.
- Visualización de fechas y valoraciones registradas en una escala de 1 a 5.
- Protección de la información individual, manteniendo las valoraciones de factores disponibles únicamente para el trabajador correspondiente.
- Mejora visual del selector mediante tarjetas interactivas con colores asociados a cada factor.

### Validación

- 38 pruebas automatizadas aprobadas.
- Verificación de funcionamiento de las funcionalidades existentes después de incorporar las mejoras.

## [0.3.0] - 2026-12-10

### Mejoras en seguimiento personal y mascota virtual

- Incorporación de un gráfico de líneas para visualizar la evolución del bienestar emocional.
- Representación de las emociones registradas mediante emojis en los puntos del gráfico.
- Incorporación de interacción con los puntos del gráfico para consultar el detalle de cada registro.
- Visualización de fecha, puntuación de bienestar y emoción asociada a cada registro.
- Persistencia de la última emoción registrada para actualizar la expresión de Bimo al volver a ingresar.
- Ampliación de las expresiones emocionales de Bimo según las emociones identificadas.
- Mejora de la interacción visual y el comportamiento de la mascota virtual Bimo.

### Orientación preventiva (F5)

- Incorporación de detección de patrones reiterados de bajo bienestar.
- Presentación de mensajes de orientación preventiva y acompañamiento por parte de Bimo.

### Indicadores organizacionales (F6)

- Incorporación de indicadores agregados de bienestar emocional por organización.
- Aplicación de un umbral mínimo de cinco trabajadores participantes para visualizar indicadores.
- Incorporación de tendencias semanales y mensuales.
- Aplicación del umbral mínimo de cinco participantes para mostrar información de cada período.

### Validación

- 37 pruebas automatizadas aprobadas.
- Incorporación de pruebas para verificar la detección de patrones preventivos y las condiciones de privacidad de los indicadores y tendencias.

## [0.2.0] - 2026-12-01

### Versión MVP - Sumativa 2

- Implementación de inicio de sesión con tres perfiles: administrador, organizacional y trabajador.
- Registro de bienestar emocional de los trabajadores.
- Historial personal con gráfico de evolución.
- Integración de respuestas de la mascota virtual Bimo según puntuación y emoción.
- Administración de organizaciones y usuarios.
- Control de acceso según perfiles.
- Protección de registros personales.
- Almacenamiento de contraseñas mediante hash.
- Incorporación de pruebas automatizadas de funcionalidades y seguridad.
- Base de datos SQLite para ejecución local.

### Validación
- 20 pruebas automatizadas aprobadas.