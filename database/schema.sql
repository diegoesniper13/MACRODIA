-- Crear Tabla de Ingredientes
-- Cada fila es un ingrediente con sus valores para una cantidad de referencia
CREATE TABLE ingredientes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada ingrediente, se pone solo
    nombre TEXT NOT NULL UNIQUE,            -- nombre del ingrediente, sin repetir
    gramos REAL NOT NULL,                   -- gramos de referencia a los que corresponden los valores
    calorias REAL NOT NULL,                 -- kcal en esos gramos
    carbohidratos REAL NOT NULL,            -- gramos de carbohidratos en esos gramos
    proteinas REAL NOT NULL,                -- gramos de proteínas en esos gramos
    grasas REAL NOT NULL                    -- gramos de grasas en esos gramos
);

-- Crear Tabla Usuarios
-- Va antes que comidas porque comidas apunta a ella
CREATE TABLE usuarios(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada usuario, se pone solo
    email TEXT NOT NULL UNIQUE,             -- correo del usuario, no puede haber dos iguales
    nombre_usuario TEXT NOT NULL UNIQUE,    -- nombre con el que inicia sesión, sin repetir
    hash_contrasena TEXT NOT NULL,          -- contraseña cifrada (nunca la contraseña tal cual)

    -- Datos para calcular los objetivos (vacíos hasta que el usuario los rellene en Ajustes)
    peso REAL,                              -- peso en kg, por ejemplo 70.5
    altura REAL,                            -- altura en cm, por ejemplo 175
    edad INTEGER,                           -- edad en años
    sexo TEXT,                              -- 'hombre' o 'mujer' (la fórmula es distinta)
    actividad TEXT,                         -- 'sedentario', 'ligero', 'moderado' o 'alto'
    objetivo TEXT,                          -- 'bajar', 'mantener' o 'subir'

    -- Objetivos diarios: los calcula la app con los datos de arriba o los pone el usuario a mano.
    -- Tienen un valor por defecto para que la barra de progreso funcione desde el primer día
    objetivo_calorias INTEGER NOT NULL DEFAULT 2000,    -- kcal al día (entero)
    objetivo_proteinas INTEGER NOT NULL DEFAULT 120,    -- gramos de proteína al día (entero)
    objetivo_carbohidratos INTEGER NOT NULL DEFAULT 230, -- gramos de carbohidratos al día (entero)
    objetivo_grasas INTEGER NOT NULL DEFAULT 65         -- gramos de grasa al día (entero)
);

-- Crear Tabla Recuperaciones (para cambiar o recuperar la contraseña por email)
-- Cada fila es un enlace de cambio de contraseña que se ha enviado a un usuario
CREATE TABLE recuperaciones(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada fila, se pone solo
    usuario_id INTEGER NOT NULL,            -- id del usuario (tabla usuarios) que pidió el cambio
    hash_token TEXT NOT NULL UNIQUE,        -- hash del código secreto del enlace (nunca el código tal cual)
    caduca TEXT NOT NULL,                   -- fecha y hora en que deja de valer el enlace ('AAAA-MM-DD HH:MM:SS')
    usado INTEGER NOT NULL DEFAULT 0,       -- 0 = sin usar, 1 = ya usado (cada enlace sirve una sola vez)

    -- usuario_id tiene que ser un id que exista en la tabla usuarios
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);
 
-- Crear Tabla Comidas
-- Cada fila es una comida de un usuario (desayuno, cena...) en una fecha
CREATE TABLE comidas(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada comida, se pone solo
    usuario_id INTEGER NOT NULL,            -- id del usuario (tabla usuarios) al que pertenece la comida
    fecha TEXT NOT NULL,                    -- fecha de la comida en formato 'AAAA-MM-DD'
    tipo TEXT NOT NULL,                     -- desayuno, comida, merienda, cena...

    -- usuario_id tiene que ser un id que exista en la tabla usuarios
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- Crear Tabla Comida_Ingredientes (tabla intermedia)
-- Cada fila dice: "la comida X lleva tantos gramos del ingrediente Y"
CREATE TABLE comida_ingredientes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada fila, se pone solo
    comida_id INTEGER NOT NULL,             -- id de la comida (tabla comidas) a la que pertenece
    ingrediente_id INTEGER NOT NULL,        -- id del ingrediente (tabla ingredientes) que se ha comido
    gramos REAL NOT NULL,                   -- gramos que te has comido de ese ingrediente

    -- comida_id tiene que ser un id que exista en la tabla comidas
    FOREIGN KEY (comida_id) REFERENCES comidas(id),
    -- ingrediente_id tiene que ser un id que exista en la tabla ingredientes
    FOREIGN KEY (ingrediente_id) REFERENCES ingredientes(id)
);

-- Crear Tabla Platos (recetas guardadas)
-- Cada fila es un plato de un usuario, por ejemplo "burrito de carne"
CREATE TABLE platos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada plato, se pone solo
    usuario_id INTEGER NOT NULL,            -- id del usuario (tabla usuarios) al que pertenece el plato
    nombre TEXT NOT NULL,                   -- nombre del plato

    -- usuario_id tiene que ser un id que exista en la tabla usuarios
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

-- Crear Tabla Plato_Ingredientes (tabla intermedia de la receta)
-- Cada fila dice: "el plato X lleva tantos gramos (de base) del ingrediente Y"
CREATE TABLE plato_ingredientes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- número único de cada fila, se pone solo
    plato_id INTEGER NOT NULL,              -- id del plato (tabla platos) al que pertenece
    ingrediente_id INTEGER NOT NULL,        -- id del ingrediente (tabla ingredientes) que lleva
    gramos REAL NOT NULL,                   -- gramos de ese ingrediente en la receta (de base)

    -- plato_id tiene que ser un id que exista en la tabla platos
    FOREIGN KEY (plato_id) REFERENCES platos(id),
    -- ingrediente_id tiene que ser un id que exista en la tabla ingredientes
    FOREIGN KEY (ingrediente_id) REFERENCES ingredientes(id)
);
