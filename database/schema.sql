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
    hash_contrasena TEXT NOT NULL           -- contraseña cifrada (nunca la contraseña tal cual)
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

CREATE TABLE platos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
);

CREATE TABLE plato_ingredientes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plato_id INTEGER NOT NULL,
    ingrediente_id INTEGER NOT NULL,
    gramos REAL NOT NULL,

    FOREIGN KEY (plato_id) REFERENCES platos(id),

    FOREIGN KEY (ingrediente_id) REFERENCES ingredientes(id)

);