-- =========================================================
-- Sistema de Control de Autobuses - ITLA
-- Script de creación de base de datos, tablas, datos semilla
-- y procedimientos almacenados.
-- Motor: MySQL / MariaDB (XAMPP)
-- =========================================================

DROP DATABASE IF EXISTS bus_control_db;
CREATE DATABASE bus_control_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bus_control_db;

-- =========================================================
-- TABLAS
-- =========================================================

CREATE TABLE usuarios (
    id_usuario       INT AUTO_INCREMENT PRIMARY KEY,
    username         VARCHAR(50)  NOT NULL UNIQUE,
    password_hash    VARCHAR(255) NOT NULL,
    nombre_completo  VARCHAR(100) NOT NULL,
    rol              ENUM('ADMIN','USUARIO') NOT NULL DEFAULT 'USUARIO',
    estado           ENUM('ACTIVO','INACTIVO') NOT NULL DEFAULT 'ACTIVO'
) ENGINE=InnoDB;

CREATE TABLE choferes (
    id_chofer         INT AUTO_INCREMENT PRIMARY KEY,
    nombre            VARCHAR(50)  NOT NULL,
    apellido          VARCHAR(50)  NOT NULL,
    fecha_nacimiento  DATE         NOT NULL,
    cedula            VARCHAR(20)  NOT NULL UNIQUE,
    estado            ENUM('ACTIVO','INACTIVO') NOT NULL DEFAULT 'ACTIVO'
) ENGINE=InnoDB;

CREATE TABLE autobuses (
    id_autobus  INT AUTO_INCREMENT PRIMARY KEY,
    marca       VARCHAR(50) NOT NULL,
    modelo      VARCHAR(50) NOT NULL,
    placa       VARCHAR(20) NOT NULL UNIQUE,
    color       VARCHAR(30) NOT NULL,
    anio        INT NOT NULL,
    estado      ENUM('ACTIVO','INACTIVO') NOT NULL DEFAULT 'ACTIVO'
) ENGINE=InnoDB;

CREATE TABLE rutas (
    id_ruta       INT AUTO_INCREMENT PRIMARY KEY,
    nombre_ruta   VARCHAR(100) NOT NULL UNIQUE,
    descripcion   VARCHAR(200) NULL,
    estado        ENUM('ACTIVO','INACTIVO') NOT NULL DEFAULT 'ACTIVO'
) ENGINE=InnoDB;

CREATE TABLE asignaciones (
    id_asignacion     INT AUTO_INCREMENT PRIMARY KEY,
    id_chofer         INT NOT NULL,
    id_autobus        INT NOT NULL,
    id_ruta           INT NOT NULL,
    fecha_asignacion  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado            ENUM('ACTIVA','FINALIZADA') NOT NULL DEFAULT 'ACTIVA',
    CONSTRAINT fk_asig_chofer   FOREIGN KEY (id_chofer)  REFERENCES choferes(id_chofer),
    CONSTRAINT fk_asig_autobus  FOREIGN KEY (id_autobus) REFERENCES autobuses(id_autobus),
    CONSTRAINT fk_asig_ruta     FOREIGN KEY (id_ruta)    REFERENCES rutas(id_ruta)
) ENGINE=InnoDB;

-- =========================================================
-- DATOS SEMILLA
-- =========================================================

INSERT INTO usuarios (username, password_hash, nombre_completo, rol) VALUES
('admin',    SHA2('admin123', 256),    'Administrador General', 'ADMIN'),
('operador', SHA2('operador123', 256), 'Operador de Turno',     'USUARIO');

INSERT INTO rutas (nombre_ruta, descripcion) VALUES
('Villa Mella',         'Ruta hacia Villa Mella'),
('Sabana',               'Ruta hacia Sabana'),
('La Charle',            'Ruta hacia La Charle'),
('La Churchill',         'Ruta hacia Av. Churchill'),
('Puente Juan Carlo',    'Ruta hacia Puente Juan Carlo');

-- =========================================================
-- PROCEDIMIENTOS ALMACENADOS
-- =========================================================
DELIMITER $$

-- ---------------------------------------------------------
-- LOGIN
-- ---------------------------------------------------------
CREATE PROCEDURE sp_login(IN p_username VARCHAR(50), IN p_password VARCHAR(255))
BEGIN
    SELECT id_usuario, username, nombre_completo, rol
    FROM usuarios
    WHERE username = p_username
      AND password_hash = SHA2(p_password, 256)
      AND estado = 'ACTIVO';
END$$

-- ---------------------------------------------------------
-- CHOFERES
-- ---------------------------------------------------------
CREATE PROCEDURE sp_chofer_crear(
    IN p_nombre VARCHAR(50), IN p_apellido VARCHAR(50),
    IN p_fecha_nacimiento DATE, IN p_cedula VARCHAR(20))
BEGIN
    INSERT INTO choferes (nombre, apellido, fecha_nacimiento, cedula)
    VALUES (p_nombre, p_apellido, p_fecha_nacimiento, p_cedula);
    SELECT LAST_INSERT_ID() AS id_generado;
END$$

CREATE PROCEDURE sp_chofer_listar()
BEGIN
    SELECT id_chofer, nombre, apellido, fecha_nacimiento, cedula, estado
    FROM choferes
    WHERE estado = 'ACTIVO'
    ORDER BY apellido, nombre;
END$$

CREATE PROCEDURE sp_chofer_actualizar(
    IN p_id INT, IN p_nombre VARCHAR(50), IN p_apellido VARCHAR(50),
    IN p_fecha_nacimiento DATE, IN p_cedula VARCHAR(20))
BEGIN
    UPDATE choferes
    SET nombre = p_nombre, apellido = p_apellido,
        fecha_nacimiento = p_fecha_nacimiento, cedula = p_cedula
    WHERE id_chofer = p_id;
END$$

CREATE PROCEDURE sp_chofer_eliminar(IN p_id INT)
BEGIN
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_chofer = p_id AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No se puede eliminar: el chofer tiene una asignación activa.';
    END IF;
    UPDATE choferes SET estado = 'INACTIVO' WHERE id_chofer = p_id;
END$$

CREATE PROCEDURE sp_chofer_disponibles()
BEGIN
    SELECT c.id_chofer, c.nombre, c.apellido, c.fecha_nacimiento, c.cedula, c.estado
    FROM choferes c
    WHERE c.estado = 'ACTIVO'
      AND c.id_chofer NOT IN (
          SELECT id_chofer FROM asignaciones WHERE estado = 'ACTIVA'
      )
    ORDER BY c.apellido, c.nombre;
END$$

-- ---------------------------------------------------------
-- AUTOBUSES
-- ---------------------------------------------------------
CREATE PROCEDURE sp_autobus_crear(
    IN p_marca VARCHAR(50), IN p_modelo VARCHAR(50), IN p_placa VARCHAR(20),
    IN p_color VARCHAR(30), IN p_anio INT)
BEGIN
    INSERT INTO autobuses (marca, modelo, placa, color, anio)
    VALUES (p_marca, p_modelo, p_placa, p_color, p_anio);
    SELECT LAST_INSERT_ID() AS id_generado;
END$$

CREATE PROCEDURE sp_autobus_listar()
BEGIN
    SELECT id_autobus, marca, modelo, placa, color, anio, estado
    FROM autobuses
    WHERE estado = 'ACTIVO'
    ORDER BY marca, modelo;
END$$

CREATE PROCEDURE sp_autobus_actualizar(
    IN p_id INT, IN p_marca VARCHAR(50), IN p_modelo VARCHAR(50), IN p_placa VARCHAR(20),
    IN p_color VARCHAR(30), IN p_anio INT)
BEGIN
    UPDATE autobuses
    SET marca = p_marca, modelo = p_modelo, placa = p_placa,
        color = p_color, anio = p_anio
    WHERE id_autobus = p_id;
END$$

CREATE PROCEDURE sp_autobus_eliminar(IN p_id INT)
BEGIN
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_autobus = p_id AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No se puede eliminar: el autobús tiene una asignación activa.';
    END IF;
    UPDATE autobuses SET estado = 'INACTIVO' WHERE id_autobus = p_id;
END$$

CREATE PROCEDURE sp_autobus_disponibles()
BEGIN
    SELECT a.id_autobus, a.marca, a.modelo, a.placa, a.color, a.anio, a.estado
    FROM autobuses a
    WHERE a.estado = 'ACTIVO'
      AND a.id_autobus NOT IN (
          SELECT id_autobus FROM asignaciones WHERE estado = 'ACTIVA'
      )
    ORDER BY a.marca, a.modelo;
END$$

-- ---------------------------------------------------------
-- RUTAS
-- ---------------------------------------------------------
CREATE PROCEDURE sp_ruta_crear(IN p_nombre_ruta VARCHAR(100), IN p_descripcion VARCHAR(200))
BEGIN
    INSERT INTO rutas (nombre_ruta, descripcion) VALUES (p_nombre_ruta, p_descripcion);
    SELECT LAST_INSERT_ID() AS id_generado;
END$$

CREATE PROCEDURE sp_ruta_listar()
BEGIN
    SELECT id_ruta, nombre_ruta, descripcion, estado
    FROM rutas
    WHERE estado = 'ACTIVO'
    ORDER BY nombre_ruta;
END$$

CREATE PROCEDURE sp_ruta_actualizar(IN p_id INT, IN p_nombre_ruta VARCHAR(100), IN p_descripcion VARCHAR(200))
BEGIN
    UPDATE rutas SET nombre_ruta = p_nombre_ruta, descripcion = p_descripcion
    WHERE id_ruta = p_id;
END$$

CREATE PROCEDURE sp_ruta_eliminar(IN p_id INT)
BEGIN
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_ruta = p_id AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'No se puede eliminar: la ruta tiene una asignación activa.';
    END IF;
    UPDATE rutas SET estado = 'INACTIVO' WHERE id_ruta = p_id;
END$$

CREATE PROCEDURE sp_ruta_disponibles()
BEGIN
    SELECT r.id_ruta, r.nombre_ruta, r.descripcion, r.estado
    FROM rutas r
    WHERE r.estado = 'ACTIVO'
      AND r.id_ruta NOT IN (
          SELECT id_ruta FROM asignaciones WHERE estado = 'ACTIVA'
      )
    ORDER BY r.nombre_ruta;
END$$

-- ---------------------------------------------------------
-- ASIGNACIONES
-- ---------------------------------------------------------
CREATE PROCEDURE sp_asignacion_crear(IN p_id_chofer INT, IN p_id_autobus INT, IN p_id_ruta INT)
BEGIN
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_chofer = p_id_chofer AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El chofer ya tiene una asignación activa.';
    END IF;
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_autobus = p_id_autobus AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El autobús ya tiene una asignación activa.';
    END IF;
    IF EXISTS (SELECT 1 FROM asignaciones WHERE id_ruta = p_id_ruta AND estado = 'ACTIVA') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'La ruta ya está ocupada por una asignación activa.';
    END IF;

    INSERT INTO asignaciones (id_chofer, id_autobus, id_ruta)
    VALUES (p_id_chofer, p_id_autobus, p_id_ruta);
    SELECT LAST_INSERT_ID() AS id_generado;
END$$

CREATE PROCEDURE sp_asignacion_listar()
BEGIN
    SELECT a.id_asignacion,
           a.id_chofer, CONCAT(c.nombre, ' ', c.apellido) AS chofer,
           a.id_autobus, CONCAT(b.marca, ' ', b.modelo, ' (', b.placa, ')') AS autobus,
           a.id_ruta, r.nombre_ruta AS ruta,
           a.fecha_asignacion, a.estado
    FROM asignaciones a
    JOIN choferes  c ON c.id_chofer  = a.id_chofer
    JOIN autobuses b ON b.id_autobus = a.id_autobus
    JOIN rutas     r ON r.id_ruta    = a.id_ruta
    ORDER BY a.fecha_asignacion DESC;
END$$

CREATE PROCEDURE sp_asignacion_finalizar(IN p_id INT)
BEGIN
    UPDATE asignaciones SET estado = 'FINALIZADA' WHERE id_asignacion = p_id;
END$$

CREATE PROCEDURE sp_asignacion_eliminar(IN p_id INT)
BEGIN
    DELETE FROM asignaciones WHERE id_asignacion = p_id;
END$$

DELIMITER ;
