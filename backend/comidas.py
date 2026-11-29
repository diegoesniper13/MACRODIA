"""Cálculos de las comidas: macros de cada ingrediente y totales de una comida.
Aquí no se usa la base de datos ni Flask, solo se hacen cuentas."""


def macros_ingrediente(ingrediente: dict, gramos: float) -> dict:
    """Calcula las kcal y macros de un ingrediente según los gramos que te comes.

    ingrediente: diccionario con las claves nombre, gramos (de referencia),
                 calorias, carbohidratos, proteinas y grasas (como en la tabla).
    gramos: gramos que te comes de ese ingrediente.

    Devuelve un diccionario nuevo con las mismas claves, pero con los valores
    para los gramos que te comes (y en gramos, los gramos comidos).
    No redondea: el redondeo se hace al final, en macros_totales."""
    # Cuántas veces comes la cantidad de referencia (150 g de 100 g -> 1.5)
    factor: float = gramos / ingrediente["gramos"]

    # Diccionario nuevo (no se modifica el original) con cada valor multiplicado por el factor
    macros_ajustados: dict = {
        "nombre": ingrediente["nombre"],
        "gramos": gramos,
        "calorias": ingrediente["calorias"] * factor,
        "carbohidratos": ingrediente["carbohidratos"] * factor,
        "proteinas": ingrediente["proteinas"] * factor,
        "grasas": ingrediente["grasas"] * factor,
    }
    return macros_ajustados


def macros_totales(ingredientes: list[dict]) -> dict:
    """Suma las kcal y macros de una lista de ingredientes ya calculados
    con macros_ingrediente.

    Devuelve un diccionario con los gramos totales de la comida y sus
    calorias, carbohidratos, proteinas y grasas, redondeados a un decimal."""
    # Totales: empiezan en 0 y se van sumando
    calorias: float = 0
    proteinas: float = 0
    carbohidratos: float = 0
    grasas: float = 0
    gramos: float = 0

    # Suma los valores de cada ingrediente
    for ingrediente in ingredientes:
        calorias += ingrediente["calorias"]
        proteinas += ingrediente["proteinas"]
        carbohidratos += ingrediente["carbohidratos"]
        grasas += ingrediente["grasas"]
        gramos += ingrediente["gramos"]

    # Redondea solo aquí, al final, para no acumular errores
    macros: dict = {
        "gramos": round(gramos, 1),
        "calorias": round(calorias, 1),
        "carbohidratos": round(carbohidratos, 1),
        "proteinas": round(proteinas, 1),
        "grasas": round(grasas, 1),
    }
    return macros


# Prueba: solo se ejecuta con "python3 comidas.py", no al importarlo desde app.py
if __name__ == "__main__":
    # Dos ingredientes de ejemplo, con sus valores por 100 g
    arroz: dict = {"nombre": "arroz", "gramos": 100, "calorias": 360,
                   "carbohidratos": 79, "proteinas": 6.6, "grasas": 0.6}
    pollo: dict = {"nombre": "pollo", "gramos": 100, "calorias": 120,
                   "carbohidratos": 0, "proteinas": 22.5, "grasas": 2.6}

    # 150 g de arroz y 200 g de pollo
    comida: list[dict] = [macros_ingrediente(arroz, 150), macros_ingrediente(pollo, 200)]

    # Debería salir: 350 g, 780 kcal, 118.5 carbohidratos, 54.9 proteínas, 6.1 grasas
    print(macros_totales(comida))
