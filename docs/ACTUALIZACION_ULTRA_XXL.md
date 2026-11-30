# Club del Mate — Plan de actualización ULTRA XXL

## Decisiones confirmadas
- Nombre: Club del Mate.
- Mantener la identidad visual original: verde, celeste, blanco, crema y estética cálida.
- Mantener Python + Flask y despliegue en Render.
- Alcance: ULTRA XXL.
- Objetivo: comunidad + enciclopedia + juegos + retos + experiencia matera integral.
- Principio: evolución progresiva, sin borrar ni romper las secciones existentes.

## Auditoría inicial del repositorio
El repositorio actual tiene una aplicación Flask mínima:
- `app.py`: crea Flask y muestra `templates/index.html`.
- `templates/index.html`: página única con estilos y JavaScript embebidos; contiene portada, guía básica, curiosidades y un quiz de cinco preguntas.
- `requirements.txt`: Flask y gunicorn.
- `Procfile`: comando de arranque de Gunicorn.
No se detectó todavía una carpeta `static/`, base de datos, autenticación ni panel administrativo. La web publicada y el código del repositorio deben verificarse antes de desplegar cambios grandes.

## Visión del producto
Convertir Club del Mate en un portal comunitario y educativo, adaptable a teléfonos y computadoras, manteniendo el espíritu de la página original.

## Módulos funcionales

### 1. Inicio y navegación
- Portada con identidad original y accesos rápidos.
- Buscador global.
- Secciones destacadas, novedades y reto vigente.
- Diseño responsive, accesible y liviano.

### 2. Enciclopedia matera
- Historia del mate y de la yerba mate.
- Cultivo, cosecha, secado, estacionamiento y molienda.
- Tipos de yerba y perfiles de sabor.
- Tipos de mate, bombillas y termos.
- Preparación tradicional, mate dulce, tereré y variantes regionales.
- Diccionario matero.
- Curiosidades organizadas por categorías.
- Guías de cuidado, limpieza y mantenimiento.
- Artículos con etiquetas, búsqueda y navegación relacionada.

### 3. Comunidad
- Registro, inicio y cierre de sesión.
- Perfil público con alias, avatar, biografía y estadísticas.
- Publicaciones de texto e imágenes con límites de tamaño.
- Comentarios, respuestas y reacciones.
- Seguir usuarios y feed de actividad.
- Denuncias, bloqueo y herramientas de moderación.
- Reglas de convivencia y protección contra spam.

### 4. Retos y gamificación
- Reto semanal y retos especiales.
- Puntos por actividades válidas.
- Insignias y niveles materos.
- Rachas y objetivos personales.
- Ranking semanal y general, con opción de privacidad.
- Historial de logros.
- Reglas anti-trampa y límites para evitar sumar puntos repetidamente.

### 5. Juegos y trivias
- Trivia por categorías y dificultad.
- Pregunta diaria.
- Verdadero o falso.
- Adivinanzas y desafíos de vocabulario.
- Modo práctica sin afectar el ranking.
- Resultados, explicaciones y progreso.

### 6. Herramientas interactivas
- Temporizador de cebado configurable.
- Calculadora orientativa de cantidad de yerba y agua.
- Guía interactiva para preparar mate.
- Selector de tipo de mate según preferencias.
- Lista de accesorios y checklist de limpieza.
- Generador de temas para conversar en una ronda.

### 7. Panel de administración
- Acceso administrativo seguro.
- Gestión de usuarios, publicaciones, comentarios y denuncias.
- Crear, editar, publicar y archivar artículos.
- Administrar preguntas, retos, puntos e insignias.
- Registro de acciones administrativas.
- Confirmación para acciones destructivas.
- Nunca guardar contraseñas en texto plano.

### 8. Seguridad y privacidad
- Contraseñas con hash seguro.
- Sesiones seguras y protección CSRF en formularios.
- Validación de datos en servidor.
- Consultas parametrizadas mediante ORM.
- Límites de frecuencia para login, comentarios y publicaciones.
- Validación de archivos subidos y nombres aleatorios.
- Variables secretas configuradas en Render, nunca en el repositorio.
- Política de privacidad, reglas de comunidad y opción de eliminar cuenta.

### 9. Operación y calidad
- SQLite para desarrollo inicial y PostgreSQL recomendado para producción.
- Migraciones de base de datos.
- Páginas 404 y 500 personalizadas.
- Logs útiles sin exponer contraseñas ni datos privados.
- Pruebas de rutas, modelos, permisos y funciones principales.
- Copias de seguridad y procedimiento de restauración.
- Requisitos fijados por versión y arranque compatible con Render.

## Arquitectura objetivo
```
app.py
config.py
extensions.py
models/
  user.py
  post.py
  comment.py
  article.py
  challenge.py
  achievement.py
  report.py
blueprints/
  main/
  auth/
  community/
  encyclopedia/
  games/
  challenges/
  admin/
templates/
  base.html
  main/
  auth/
  community/
  encyclopedia/
  games/
  challenges/
  admin/
static/
  css/
  js/
  img/
migrations/
tests/
requirements.txt
Procfile
```

## Modelo de datos inicial
- User: identidad, email normalizado, password_hash, rol, estado y fechas.
- Post: autor, contenido, imagen opcional, estado y fechas.
- Comment: publicación, autor, contenido y estado.
- Reaction: usuario, publicación y tipo; combinación única para evitar duplicados.
- Follow: seguidor y seguido; combinación única.
- Article: título, slug, contenido, categoría, autor y estado.
- QuizQuestion: categoría, pregunta, opciones, respuesta correcta y explicación.
- QuizAttempt: usuario opcional, puntaje y fecha.
- Challenge: título, descripción, fechas, reglas y estado.
- UserChallenge: progreso y finalización.
- Achievement: nombre, descripción, icono y regla.
- UserAchievement: usuario, insignia y fecha.
- Report: denunciante, elemento reportado, motivo, estado y resolución.
- AdminLog: administrador, acción, objetivo y fecha.

## Rutas previstas
- `/`: inicio.
- `/enciclopedia` y `/enciclopedia/<slug>`: contenidos.
- `/comunidad`: feed.
- `/publicar`: crear publicación, requiere sesión.
- `/p/<id>`: publicación y comentarios.
- `/u/<username>`: perfil.
- `/retos`: retos disponibles.
- `/juegos`: juegos y trivias.
- `/mi-progreso`: puntos, nivel e insignias.
- `/registro`, `/ingresar`, `/salir`: autenticación.
- `/admin`: panel restringido a administradores.

## Variables de entorno previstas en Render
- `SECRET_KEY`: clave aleatoria privada.
- `DATABASE_URL`: conexión PostgreSQL en producción.
- `ADMIN_EMAIL`: email inicial del administrador, si se implementa alta inicial segura.
No se deben publicar valores secretos ni codificar credenciales en archivos.

## Plan de implementación por etapas
1. **Base segura:** separar CSS/JS, crear estructura Flask, configuración, base de datos y migraciones; conservar la portada y las secciones existentes.
2. **Contenido ampliado:** enciclopedia, diccionario, guías y buscador.
3. **Cuenta y comunidad:** registro, perfiles, publicaciones, comentarios, reacciones y moderación.
4. **Juegos y retos:** trivias, pregunta diaria, puntos, insignias y rankings.
5. **Panel de administración:** gestión completa y registros de auditoría.
6. **Calidad y lanzamiento:** pruebas, accesibilidad, seguridad, rendimiento, backups y despliegue en Render.

## Criterios para considerar terminada la actualización
- La página original sigue reconocible y funciona en móvil y PC.
- Los visitantes pueden leer contenidos sin registrarse.
- Las funciones comunitarias exigen autenticación y validación del servidor.
- Los permisos administrativos se comprueban en cada ruta protegida.
- Los puntos y rankings se calculan en servidor, nunca confiando en el navegador.
- La aplicación arranca en Render y usa PostgreSQL persistente.
- Existen pruebas de las rutas críticas y un procedimiento de backup.

## Alcance realista
“ULTRA XXL” describe la amplitud del producto, no una promesa de que cientos de funciones complejas aparezcan de golpe. Se implementará por etapas verificables para evitar una web inestable, pérdida de datos o errores de despliegue.
