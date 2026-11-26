-- Crear Tabla de Ingredientes
CREATE TABLE ingredientes(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    gramos REAL NOT NULL,
    calorias REAL NOT NULL,
    carbohidratos REAL NOT NULL,
    proteinas REAL NOT NULL,
    grasas REAL NOT NULL
);
-- Crear Tabla Comidas
CREATE TABLE comidas(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    tipo TEXT NOT NULL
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
