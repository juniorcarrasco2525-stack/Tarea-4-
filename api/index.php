<?php
// API REST en PHP para XAMPP. Reemplaza las capas business y data del proyecto Java:
// valida igual que los *Service y llama a los mismos procedimientos almacenados (sp_*).
declare(strict_types=1);

ini_set('display_errors', '0');
error_reporting(E_ALL);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

class ErrorValidacion extends Exception {}

function responder(int $codigo, $datos): never {
    http_response_code($codigo);
    echo json_encode($datos, JSON_UNESCAPED_UNICODE);
    exit;
}
function fallo(int $codigo, string $mensaje): never { responder($codigo, ['error' => $mensaje]); }

// ---------------------------------------------------------------
// Conexión (ConnectionFactory)
// ---------------------------------------------------------------
function pdo(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $c = require __DIR__ . '/config.php';
        $dsn = "mysql:host={$c['host']};port={$c['port']};dbname={$c['db']};charset=utf8mb4";
        $pdo = new PDO($dsn, $c['user'], $c['password'], [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
    }
    return $pdo;
}

/** Ejecuta un procedimiento almacenado y devuelve las filas de su primer SELECT. */
function llamar(string $sp, array $params = []): array {
    $marcas = implode(', ', array_fill(0, count($params), '?'));
    $st = pdo()->prepare("CALL $sp($marcas)");
    $st->execute($params);
    $filas = $st->columnCount() > 0 ? $st->fetchAll() : [];
    $st->closeCursor();
    foreach ($filas as &$f) {
        foreach ($f as $k => &$v) {
            if (($k === 'anio' || str_starts_with($k, 'id_')) && is_numeric($v)) $v = (int)$v;
        }
        unset($v);
    }
    unset($f);
    return $filas;
}

// ---------------------------------------------------------------
// Validaciones (capa business)
// ---------------------------------------------------------------
function texto($v, string $etiqueta, int $max, bool $obligatorio = true, bool $fem = false): string {
    $t = is_string($v) ? trim($v) : '';
    if ($obligatorio && $t === '') throw new ErrorValidacion($etiqueta . ' es obligatori' . ($fem ? 'a' : 'o') . '.');
    if (mb_strlen($t) > $max) throw new ErrorValidacion("$etiqueta no puede superar los $max caracteres.");
    return $t;
}
function entero($v, string $msg = 'Identificador no válido.'): int {
    if (is_int($v)) $n = $v;
    elseif (is_string($v) && preg_match('/^\d+$/', trim($v))) $n = (int)trim($v);
    else throw new ErrorValidacion($msg);
    if ($n <= 0) throw new ErrorValidacion($msg);
    return $n;
}
function vChofer(array $b): array {
    $nombre = texto($b['nombre'] ?? null, 'El nombre', 50);
    $apellido = texto($b['apellido'] ?? null, 'El apellido', 50);
    $fecha = is_string($b['fecha_nacimiento'] ?? null) ? trim($b['fecha_nacimiento']) : '';
    if ($fecha === '') throw new ErrorValidacion('La fecha de nacimiento es obligatoria.');
    $d = DateTime::createFromFormat('!Y-m-d', $fecha);
    if (!$d || $d->format('Y-m-d') !== $fecha) throw new ErrorValidacion('La fecha de nacimiento no es válida.');
    if ($d->diff(new DateTime('today'))->y < 18 || $d > new DateTime('today')) {
        throw new ErrorValidacion('El chofer debe ser mayor de edad (18 años o más).');
    }
    $cedula = is_string($b['cedula'] ?? null) ? trim($b['cedula']) : '';
    if (!preg_match('/^\d{3}-?\d{7}-?\d{1}$/', $cedula)) {
        throw new ErrorValidacion('La cédula debe tener el formato 000-0000000-0.');
    }
    return [$nombre, $apellido, $fecha, $cedula];
}
function vAutobus(array $b): array {
    $marca = texto($b['marca'] ?? null, 'La marca', 50, true, true);
    $modelo = texto($b['modelo'] ?? null, 'El modelo', 50);
    $placa = texto($b['placa'] ?? null, 'La placa', 20, true, true);
    $color = texto($b['color'] ?? null, 'El color', 30);
    $a = $b['anio'] ?? null;
    $anio = (is_int($a) || (is_string($a) && preg_match('/^\d{1,4}$/', trim($a)))) ? (int)$a : 0;
    if ($anio < 1980 || $anio > (int)date('Y') + 1) throw new ErrorValidacion('El año del autobús no es válido.');
    return [$marca, $modelo, $placa, $color, $anio];
}
function vRuta(array $b): array {
    return [
        texto($b['nombre_ruta'] ?? null, 'El nombre de la ruta', 100),
        texto($b['descripcion'] ?? null, 'La descripción', 200, false, true),
    ];
}
function vAsignacion(array $b): array {
    $m = 'Debe seleccionar un chofer, un autobús y una ruta.';
    return [entero($b['id_chofer'] ?? null, $m), entero($b['id_autobus'] ?? null, $m), entero($b['id_ruta'] ?? null, $m)];
}

// ---------------------------------------------------------------
// Sesión y permisos (SessionManager + roles de MainFrame)
// ---------------------------------------------------------------
session_name('buscontrol');
session_set_cookie_params(['lifetime' => 0, 'path' => '/', 'httponly' => true, 'samesite' => 'Lax']);
session_start();

function requerirSesion(): array {
    if (empty($_SESSION['usuario'])) fallo(401, 'Debe iniciar sesión.');
    return $_SESSION['usuario'];
}
function requerirAdmin(): void {
    $u = requerirSesion();
    if ($u['rol'] !== 'ADMIN') fallo(403, 'No tiene permisos para realizar esta acción.');
}

// ---------------------------------------------------------------
// Enrutado
// ---------------------------------------------------------------
$metodo = $_SERVER['REQUEST_METHOD'];
$ruta = '/' . trim((string)($_GET['ruta'] ?? ''), '/');
$cuerpo = [];
if ($metodo === 'POST' || $metodo === 'PUT') {
    $crudo = file_get_contents('php://input');
    if ($crudo !== '' && $crudo !== false) {
        $cuerpo = json_decode($crudo, true);
        if (!is_array($cuerpo)) fallo(400, 'Solicitud no válida.');
    }
}

const ENTIDADES = [
    'choferes'  => ['listar' => 'sp_chofer_listar',  'disp' => 'sp_chofer_disponibles',  'crear' => 'sp_chofer_crear',
                    'act' => 'sp_chofer_actualizar',  'elim' => 'sp_chofer_eliminar',  'val' => 'vChofer'],
    'autobuses' => ['listar' => 'sp_autobus_listar', 'disp' => 'sp_autobus_disponibles', 'crear' => 'sp_autobus_crear',
                    'act' => 'sp_autobus_actualizar', 'elim' => 'sp_autobus_eliminar', 'val' => 'vAutobus'],
    'rutas'     => ['listar' => 'sp_ruta_listar',    'disp' => 'sp_ruta_disponibles',    'crear' => 'sp_ruta_crear',
                    'act' => 'sp_ruta_actualizar',    'elim' => 'sp_ruta_eliminar',    'val' => 'vRuta'],
];

function despachar(string $metodo, string $ruta, array $cuerpo): void {
    // ---- Autenticación ----
    if ($ruta === '/auth/login' && $metodo === 'POST') {
        $u = $cuerpo['username'] ?? null;
        $p = $cuerpo['password'] ?? null;
        if (!is_string($u) || !is_string($p) || trim($u) === '' || trim($p) === '') {
            fallo(400, 'Usuario y contraseña son obligatorios.');
        }
        $filas = llamar('sp_login', [trim($u), $p]);
        if (!$filas) fallo(401, 'Usuario o contraseña incorrectos.');
        session_regenerate_id(true); // evita fijación de sesión
        $_SESSION['usuario'] = $filas[0];
        responder(200, $filas[0]);
    }
    if ($ruta === '/auth/logout' && $metodo === 'POST') {
        $_SESSION = [];
        session_destroy();
        responder(200, ['ok' => true]);
    }
    if ($ruta === '/auth/me' && $metodo === 'GET') responder(200, requerirSesion());

    // ---- Choferes, autobuses y rutas ----
    if (preg_match('#^/(choferes|autobuses|rutas)(?:/(disponibles|\d+))?$#', $ruta, $m)) {
        $e = ENTIDADES[$m[1]];
        $extra = $m[2] ?? null;

        if ($metodo === 'GET' && $extra === 'disponibles') { requerirSesion(); responder(200, llamar($e['disp'])); }
        if ($metodo === 'GET' && $extra === null)          { requerirAdmin();  responder(200, llamar($e['listar'])); }
        if ($metodo === 'POST' && $extra === null) {
            requerirAdmin();
            $filas = llamar($e['crear'], $e['val']($cuerpo));
            responder(201, ['id' => $filas[0]['id_generado'] ?? null]);
        }
        if ($metodo === 'PUT' && $extra !== null && ctype_digit($extra)) {
            requerirAdmin();
            llamar($e['act'], [entero($extra), ...$e['val']($cuerpo)]);
            responder(200, ['ok' => true]);
        }
        if ($metodo === 'DELETE' && $extra !== null && ctype_digit($extra)) {
            requerirAdmin();
            llamar($e['elim'], [entero($extra)]);
            responder(200, ['ok' => true]);
        }
    }

    // ---- Asignaciones (ADMIN y USUARIO) ----
    if ($ruta === '/asignaciones' && $metodo === 'GET') { requerirSesion(); responder(200, llamar('sp_asignacion_listar')); }
    if ($ruta === '/asignaciones' && $metodo === 'POST') {
        requerirSesion();
        $filas = llamar('sp_asignacion_crear', vAsignacion($cuerpo));
        responder(201, ['id' => $filas[0]['id_generado'] ?? null]);
    }
    if (preg_match('#^/asignaciones/(\d+)/finalizar$#', $ruta, $m) && $metodo === 'POST') {
        requerirSesion();
        llamar('sp_asignacion_finalizar', [entero($m[1])]);
        responder(200, ['ok' => true]);
    }
    if (preg_match('#^/asignaciones/(\d+)$#', $ruta, $m) && $metodo === 'DELETE') {
        requerirSesion();
        llamar('sp_asignacion_eliminar', [entero($m[1])]);
        responder(200, ['ok' => true]);
    }

    fallo(404, 'Recurso no encontrado.');
}

// ---------------------------------------------------------------
// Manejo de errores
// ---------------------------------------------------------------
$DUPLICADOS = [
    'cedula' => 'Ya existe un chofer con esa cédula.',
    'placa' => 'Ya existe un autobús con esa placa.',
    'nombre_ruta' => 'Ya existe una ruta con ese nombre.',
];

try {
    despachar($metodo, $ruta, $cuerpo);
} catch (ErrorValidacion $e) {
    fallo(400, $e->getMessage());
} catch (PDOException $e) {
    $estado = $e->errorInfo[0] ?? (string)$e->getCode();
    $codigo = (int)($e->errorInfo[1] ?? 0);
    $texto = (string)($e->errorInfo[2] ?? $e->getMessage());
    // SIGNAL SQLSTATE '45000' de los procedimientos: el mensaje ya es amigable.
    if ($estado === '45000') fallo(409, $texto);
    if ($codigo === 1062) {
        $clave = preg_match("/for key '(?:[\\w\$]+\\.)?([\\w\$]+)'/", $texto, $mm) ? $mm[1] : '';
        fallo(409, $DUPLICADOS[$clave] ?? 'Ya existe un registro con esos datos.');
    }
    error_log('[bus-control] ' . $e->getMessage());
    if (in_array((int)$e->getCode(), [2002, 1045, 1049], true)) fallo(503, 'Error de conexión con la base de datos.');
    fallo(500, 'Ocurrió un error inesperado en el servidor.');
} catch (Throwable $e) {
    error_log('[bus-control] ' . $e->getMessage());
    fallo(500, 'Ocurrió un error inesperado en el servidor.');
}
