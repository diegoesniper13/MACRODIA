"""Cálculo de los objetivos diarios (kcal y macros) a partir de los datos del usuario.
Aquí no se usa la base de datos ni Flask, solo se hacen cuentas.
Es una estimación (fórmula de Mifflin-St Jeor): cada cuerpo es distinto."""


def calcular_objetivo(peso: float, altura: float, edad: int, sexo: str,
                      actividad: str, objetivo: str) -> dict:
    """Calcula las kcal y macros que debería comer al día un usuario.

    peso: en kg. altura: en cm. edad: en años.
    sexo: "hombre" o "mujer".
    actividad: "sedentario", "ligero", "moderado" o "alto".
    objetivo: "bajar", "mantener" o "subir".

    Devuelve un diccionario con calorias, proteinas, carbohidratos y grasas,
    todos en números enteros (no hace falta ser tan exacto)."""
    # 1. Gasto en reposo: lo que gasta el cuerpo sin hacer nada
    gasto_en_reposo: float = 10 * peso + 6.25 * altura - 5 * edad
    if sexo == "mujer":
        gasto_en_reposo = gasto_en_reposo - 161
    else:
        gasto_en_reposo = gasto_en_reposo + 5

    # 2. Se multiplica por lo que se mueve la persona al día
    if actividad == "sedentario":
        gasto_en_reposo = gasto_en_reposo * 1.2
    elif actividad == "ligero":
        gasto_en_reposo = gasto_en_reposo * 1.375
    elif actividad == "moderado":
        gasto_en_reposo = gasto_en_reposo * 1.55
    else:
        gasto_en_reposo = gasto_en_reposo * 1.725

    # 3. Se ajusta según el objetivo (para mantener se queda igual)
    if objetivo == "bajar":
        gasto_en_reposo = gasto_en_reposo * 0.85
    elif objetivo == "subir":
        gasto_en_reposo = gasto_en_reposo * 1.10

    # Calorías del día, en número entero
    calorias: int = round(gasto_en_reposo)

    # 4. Reparto de las macros (todas en gramos y en número entero)
    # Proteína: 2 g por cada kilo de peso
    proteina: int = round(2 * peso)

    # Grasas: el 25 % de las calorías. Cada gramo de grasa tiene 9 kcal,
    # así que las kcal de grasa se dividen entre 9 para pasarlas a gramos
    grasas: int = round(calorias * 0.25 / 9)

    # Carbohidratos: las calorías que sobran después de la proteína y las grasas.
    # Cada gramo de proteína tiene 4 kcal y cada gramo de grasa 9 kcal;
    # lo que queda se divide entre 4, porque cada gramo de carbohidrato tiene 4 kcal.
    # max(0, ...) evita un número negativo si la proteína ocupa casi todas las calorías
    kcal_restantes: int = calorias - proteina * 4 - grasas * 9
    carbohidratos: int = max(0, round(kcal_restantes / 4))

    # Mismos nombres que las columnas objetivo_... de la tabla usuarios (sin el "objetivo_")
    objetivos: dict = {
        "calorias": calorias,
        "proteinas": proteina,
        "carbohidratos": carbohidratos,
        "grasas": grasas,
    }
    return objetivos


# Prueba: solo se ejecuta con "python3 objetivos.py", no al importarlo desde app.py
if __name__ == "__main__":
    # Hombre de 70 kg, 175 cm y 25 años, con actividad moderada, que quiere mantener su peso
    # Debería salir: {'calorias': 2594, 'proteinas': 140, 'carbohidratos': 346, 'grasas': 72}
    print(calcular_objetivo(70, 175, 25, "hombre", "moderado", "mantener"))
