# Control de Autobuses — versión web para XAMPP (Apache + PHP + MySQL)

Misma base de datos `bus_control_db` y mismos procedimientos almacenados que el proyecto Java. No necesitas Node.js.

## Instalación

1. Abre el **Panel de Control de XAMPP** y inicia **Apache** y **MySQL**.
2. Copia esta carpeta completa a `C:\xampp\htdocs\` y asegúrate de que se llame **`autobus-web`**
   (queda `C:\xampp\htdocs\autobus-web\index.html`).
3. Base de datos: si ya la creaste para la app Java, no hagas nada. Si no, importa `database/bus_control_db.sql`
   en http://localhost/phpmyadmin. (**No la importes si ya tienes datos**: el script hace `DROP DATABASE`.)
4. Abre **http://localhost/autobus-web/**

## Usuarios de prueba
- `admin` / `admin123` → Choferes, Autobuses, Rutas y Asignaciones
- `operador` / `operador123` → solo Asignaciones

## Configuración
Si tu MySQL no usa `root` sin contraseña, edita `api/config.php`.

## Estructura
- `index.html`, `css/`, `js/` → interfaz (HTML, CSS y JavaScript)
- `api/index.php` → validaciones, permisos por rol y llamadas a los `sp_*`
- `api/config.php` → datos de conexión (equivale a ConnectionFactory.java)

## Problemas comunes
- **"El servidor respondió con el error 404"**: la carpeta no se llama `autobus-web` o no está en `htdocs`.
- **"Error de conexión con la base de datos"**: MySQL no está iniciado, o la BD/credenciales no coinciden con `api/config.php`.
- Requiere PHP 8.1 o superior (XAMPP actual lo trae).
