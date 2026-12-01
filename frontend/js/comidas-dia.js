// comidas-dia.js
// Dibuja la lista de comidas de un día. La usan el Inicio y "Registrar comida".
//
// Uso:  pintarComidas(contenedor, comidas, alBorrar)
//   comidas  -> la lista "comidas" que devuelve GET /comidas?fecha=...
//   alBorrar -> función que se llama con el id de la comida al confirmar "Borrar".
//               Si no se pasa (en el Inicio), no aparece el botón de borrar.

function pintarComidas(contenedor, comidas, alBorrar = null) {
  contenedor.innerHTML = "";

  // Día vacío: una invitación a registrar algo
  if (comidas.length === 0) {
    const vacio = document.createElement("div");
    vacio.className = "vacio";
    const texto = document.createElement("p");
    texto.textContent = "Todavía no has registrado nada este día.";
    vacio.appendChild(texto);
    if (!alBorrar) {
      const enlace = document.createElement("a");
      enlace.className = "boton";
      enlace.href = "/registrar.html";
      enlace.textContent = "Registrar comida";
      vacio.appendChild(enlace);
    }
    contenedor.appendChild(vacio);
    return;
  }

  for (const comida of comidas) {
    const fila = document.createElement("div");
    fila.className = "comida";

    // Izquierda: tipo (desayuno, cena...) y lo que llevaba
    const texto = document.createElement("div");
    texto.className = "comida-texto";
    const tipo = document.createElement("div");
    tipo.className = "comida-tipo";
    tipo.textContent = comida.tipo;
    const ingredientes = document.createElement("div");
    ingredientes.className = "comida-ingredientes";
    ingredientes.textContent = comida.ingredientes
      .map((ingrediente) => `${ingrediente.nombre} (${entero(ingrediente.gramos)} g)`)
      .join(", ");
    texto.append(tipo, ingredientes);

    // Derecha: kcal y macros de esa comida
    const kcal = document.createElement("div");
    kcal.className = "comida-kcal numero";
    const kcalNumero = document.createElement("strong");
    kcalNumero.textContent = entero(comida.totales.calorias) + " kcal";
    const macros = document.createElement("span");
    macros.textContent = `P ${entero(comida.totales.proteinas)} · C ${entero(comida.totales.carbohidratos)} · G ${entero(comida.totales.grasas)} g`;
    kcal.append(kcalNumero, macros);

    fila.append(texto, kcal);

    // Botón de borrar, con confirmación en dos pasos (sin ventanas emergentes)
    if (alBorrar) {
      const acciones = document.createElement("div");
      acciones.className = "comida-acciones";
      const borrar = document.createElement("button");
      borrar.type = "button";
      borrar.className = "boton boton-peligro boton-pequeno";
      borrar.textContent = "Borrar";
      let confirmando = false;
      borrar.addEventListener("click", () => {
        if (!confirmando) {
          // Primer clic: pide confirmación
          confirmando = true;
          borrar.textContent = "¿Seguro? Borrar";
          // Si no vuelves a pulsar en 3 segundos, se cancela
          setTimeout(() => { confirmando = false; borrar.textContent = "Borrar"; }, 3000);
        } else {
          // Segundo clic: borra
          borrar.disabled = true;
          alBorrar(comida.id);
        }
      });
      acciones.appendChild(borrar);
      fila.appendChild(acciones);
    }

    contenedor.appendChild(fila);
  }
}
