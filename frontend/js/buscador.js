// buscador.js
// Buscador de ingredientes que se usa en "Registrar comida" y en "Mis platos".
// Según escribes, pregunta al servidor (GET /ingredientes?buscar=...) y enseña hasta 10 resultados.
// Se puede usar con el ratón o con el teclado (flechas arriba/abajo, Enter y Escape).
//
// Uso:  crearBuscador(campoDeTexto, listaDeResultados, (ingrediente) => { ... });
// La función del final se llama cuando eliges un ingrediente, con { id, nombre } y sus macros
// por 100 g (gramos, calorias, carbohidratos, proteinas, grasas).
// Necesita lista-ingredientes.js cargado antes (usa pintarCifras).

function crearBuscador(campo, lista, alElegir) {
  let resultados = [];        // los ingredientes que se están enseñando
  let elegido = -1;           // posición del resultado marcado con el teclado (-1 = ninguno)
  let temporizador = null;    // para esperar a que dejes de escribir un momento
  let ultimaBusqueda = "";    // para no enseñar resultados de una búsqueda antigua

  // Enseña la lista de resultados
  function pintar() {
    lista.innerHTML = "";
    if (campo.value.trim() === "") {
      lista.classList.add("oculto");
      return;
    }

    if (resultados.length === 0) {
      const vacio = document.createElement("li");
      vacio.className = "sin-resultados";
      vacio.textContent = "No hay ningún ingrediente con ese nombre";
      lista.appendChild(vacio);
    }

    resultados.forEach((ingrediente, posicion) => {
      const elemento = document.createElement("li");
      const boton = document.createElement("button");
      boton.type = "button";
      // Nombre y, debajo, sus macros por 100 g (si el servidor las manda)
      const nombre = document.createElement("span");
      nombre.className = "resultado-nombre";
      nombre.textContent = ingrediente.nombre;    // textContent: nunca se interpreta como HTML
      boton.appendChild(nombre);
      if (ingrediente.calorias !== undefined) {
        const cifras = document.createElement("span");
        pintarCifras(cifras, ingrediente);          // está en lista-ingredientes.js
        boton.appendChild(cifras);
      }
      if (posicion === elegido) boton.classList.add("elegido");
      // mousedown en vez de click: así se elige antes de que el campo pierda el foco
      boton.addEventListener("mousedown", (evento) => {
        evento.preventDefault();
        elegir(posicion);
      });
      elemento.appendChild(boton);
      lista.appendChild(elemento);
    });
    lista.classList.remove("oculto");
  }

  // Elige un resultado: rellena el campo, cierra la lista y avisa a la página
  function elegir(posicion) {
    const ingrediente = resultados[posicion];
    if (!ingrediente) return;
    campo.value = ingrediente.nombre;
    resultados = [];
    elegido = -1;
    lista.classList.add("oculto");
    alElegir(ingrediente);
  }

  // Pregunta al servidor por lo que hay escrito
  async function buscar() {
    const texto = campo.value.trim();
    ultimaBusqueda = texto;
    if (texto === "") {
      resultados = [];
      pintar();
      return;
    }
    // encodeURIComponent: para que espacios, tildes o "&" viajen bien en la URL
    const respuesta = await pedir("/ingredientes?buscar=" + encodeURIComponent(texto));
    if (texto !== ultimaBusqueda) return;    // mientras tanto has seguido escribiendo
    resultados = respuesta.ok ? respuesta.datos.ingredientes : [];
    elegido = -1;
    pintar();
  }

  // Al escribir: espera 180 ms sin teclear antes de buscar (para no preguntar por cada letra)
  campo.addEventListener("input", () => {
    alElegir(null);     // lo escrito ya no coincide con el ingrediente elegido antes
    clearTimeout(temporizador);
    temporizador = setTimeout(buscar, 180);
  });

  // Teclado: flechas para moverse, Enter para elegir, Escape para cerrar
  campo.addEventListener("keydown", (evento) => {
    if (lista.classList.contains("oculto") || resultados.length === 0) return;
    if (evento.key === "ArrowDown") {
      evento.preventDefault();
      elegido = Math.min(elegido + 1, resultados.length - 1);
      pintar();
    } else if (evento.key === "ArrowUp") {
      evento.preventDefault();
      elegido = Math.max(elegido - 1, 0);
      pintar();
    } else if (evento.key === "Enter") {
      evento.preventDefault();
      elegir(elegido >= 0 ? elegido : 0);
    } else if (evento.key === "Escape") {
      lista.classList.add("oculto");
    }
  });

  // Al salir del campo se cierra la lista
  campo.addEventListener("blur", () => lista.classList.add("oculto"));
  lista.classList.add("oculto");
}
