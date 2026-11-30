# Club del Mate 🧉

Portal de cultura matera construido con Flask. Conserva la identidad verde, celeste, blanca y crema del sitio original.

## Funciones incorporadas
- Inicio responsive con accesos a las secciones.
- Registro, inicio y cierre de sesión.
- Perfiles públicos.
- Comunidad con publicaciones, comentarios y paginación.
- Enciclopedia inicial con artículos sobre historia, yerba, preparación, temperatura, tereré y accesorios.
- Trivia interactiva de siete preguntas y guardado de resultados.
- Página de retos para participar desde la comunidad.
- Panel de administración para consultar usuarios y moderar publicaciones.
- Protección CSRF en formularios, hash seguro de contraseñas, límites de longitud y cookies de sesión protegidas.

## Ejecutar localmente
1. Instalar Python 3.10 o superior.
2. Crear un entorno virtual e instalar dependencias:

   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Configurar una clave secreta:

   Windows CMD:
   ```cmd
   set SECRET_KEY=una-clave-larga-y-aleatoria
   ```

4. Iniciar:
   ```bash
   python app.py
   ```

La base local SQLite se crea automáticamente.

## Configuración de Render
Build command:
```bash
pip install -r requirements.txt
```

Start command:
```bash
gunicorn app:app
```

Variables de entorno recomendadas:
- `SECRET_KEY`: clave aleatoria larga y privada. No usar el valor de desarrollo.
- `DATABASE_URL`: URL interna de una base PostgreSQL de Render. Es importante para conservar cuentas y publicaciones entre despliegues.
- `ADMIN_EMAIL`: correo exacto de la cuenta que debe tener rol administrador.
- `COOKIE_SECURE`: dejar `true` en producción HTTPS.

### Crear el primer administrador
1. Agregá `ADMIN_EMAIL` en Environment de Render con tu correo.
2. Si todavía no existe una cuenta con ese correo, registrate en `/registro` usando ese mismo correo.
3. Si ya existe, la aplicación le asignará el rol administrador al iniciar.
4. Entrá en `/admin`.

No compartas tu contraseña ni los valores de las variables secretas.

## Persistencia
SQLite sirve para desarrollo local. En Render, configurá PostgreSQL y guardá su URL en `DATABASE_URL`. Sin una base de datos persistente, los datos pueden perderse al reiniciar o redeplegar el servicio.

## Alcance actual y próximas fases
Esta versión incorpora la base funcional de comunidad y administración. Los rankings competitivos, insignias automáticas, subida de imágenes, mensajería privada, denuncias y editor completo de artículos todavía no están implementados; deben agregarse y probarse en etapas posteriores.
