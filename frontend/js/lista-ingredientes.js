// lista-ingredientes.js
// Piezas que comparten "Registrar comida" y "Mis platos":
//   - escalarMacros: calcula las macros de un ingrediente para unos gramos
//   - pintarCifras: escribe una línea de kcal, proteína, carbohidratos y grasas
//   - crearListaIngredientes: el buscador + gramos + botón Añadir, con la ficha del
//     ingrediente elegido, la lista de lo añadido y el total
//
// Las macros de los ingredientes llegan del servidor por cada 100 g (en "gramos" viene 100).

// Macros de un ingrediente para los gramos que se ponen.
// ingrediente: { gramos, calorias, carbohidratos, proteinas, grasas } con sus valores de referencia
function escalarMacros(ingrediente, gramos) {
  const factor = gramos / ingrediente.gramos;   // 150 g de algo que viene por 100 g -> 1.5
  return {
    gramos: gramos,
    calorias: ingrediente.calorias * factor,
    proteinas: ingrediente.proteinas * factor,
    carbohidratos: ingrediente.carbohidratos * factor,
    grasas: ingrediente.grasas * factor
  };
}

// Suma las macros de una lista (cada elemento con calorias, proteinas, carbohidratos, grasas y gramos)
function sumarMacros(lista) {
  const total = { gramos: 0, calorias: 0, proteinas: 0, carbohidratos: 0, grasas: 0 };
  for (const elemento of lista) {
    for (const clave of Object.keys(total)) total[clave] += elemento[clave];
  }
  return total;
}

// Vacía el contenedor y escribe: "165 kcal  P 31 g  C 0 g  G 3,6 g".
// Cada macro lleva su clase (proteinas, carbohidratos, grasas) para pintar su puntito de color.
function pintarCifras(contenedor, macros) {
  contenedor.textContent = "";
  contenedor.classList.add("cifras-macros");

  const kcal = document.createElement("span");
  kcal.className = "kcal";
  const numero = document.createElement("strong");
  numero.textContent = entero(macros.calorias);
  kcal.append(numero, " kcal");
  contenedor.appendChild(kcal);

  const partes = [
    ["proteinas", "Proteína", macros.proteinas],
    ["carbohidratos", "Carbohidratos", macros.carbohidratos],
    ["grasas", "Grasas", macros.grasas]
  ];
  for (const [clase, nombre, valor] of partes) {
    const parte = document.createElement("span");
    parte.className = clase;
    parte.title = nombre;                       // al pasar el ratón por encima se ve el nombre entero
    parte.textContent = nombre.charAt(0) + " " + decimal(valor) + " g";
    contenedor.appendChild(parte);
  }
}

// Lee un número de gramos (acepta la coma española); devuelve null si no es válido
function leerGramos(campo) {
  const valor = Number(campo.value.replace(",", "."));
  return campo.value !== "" && valor > 0 && valor <= 10000 ? valor : null;
}

// Monta el buscador + gramos + Añadir de una página.
// Recibe los elementos de la página en un objeto:
//   buscar, gramos, resultados, anadir   -> campos del formulario y botón Añadir
//   ficha                                -> donde se enseñan las macros del ingrediente elegido
//   lista, total                         -> la lista de lo añadido y la línea del total
//   mensaje                              -> para avisar de errores
//   textoTotal                           -> "La comida" o "La receta", para la línea del total
// Devuelve { obtener, prepararParaGuardar, vaciar }.
function crearListaIngredientes(elementos) {
  let elegido = null;       // ingrediente elegido en el buscador (con sus macros por 100 g), o null
  const anadidos = [];      // [{ nombre, gramos, macros }]

  // Ficha del ingrediente elegido: sus macros por 100 g y, si hay gramos, las de esos gramos
  function pintarFicha() {
    const ficha = elementos.ficha;
    ficha.textContent = "";
    if (!elegido) {
      ficha.classList.add("oculto");
      return;
    }
    const titulo = document.createElement("p");
    titulo.className = "ficha-titulo";
    titulo.textContent = elegido.nombre;
    ficha.appendChild(titulo);

    // Fila "Por 100 g"
    const filaReferencia = document.createElement("div");
    filaReferencia.className = "ficha-fila";
    const etiquetaReferencia = document.createElement("span");
    etiquetaReferencia.className = "ficha-etiqueta";
    etiquetaReferencia.textContent = "Por " + decimal(elegido.gramos) + " g";
    const cifrasReferencia = document.createElement("span");
    pintarCifras(cifrasReferencia, elegido);
    filaReferencia.append(etiquetaReferencia, cifrasReferencia);
    ficha.appendChild(filaReferencia);

    // Fila "En 80 g" (solo si ya hay gramos escritos y no son justo los de referencia)
    const gramos = leerGramos(elementos.gramos);
    if (gramos !== null && gramos !== elegido.gramos) {
      const filaGramos = document.createElement("div");
      filaGramos.className = "ficha-fila destacada";
      const etiquetaGramos = document.createElement("span");
      etiquetaGramos.className = "ficha-etiqueta";
      etiquetaGramos.textContent = "En " + decimal(gramos) + " g";
      const cifrasGramos = document.createElement("span");
      pintarCifras(cifrasGramos, escalarMacros(elegido, gramos));
      filaGramos.append(etiquetaGramos, cifrasGramos);
      ficha.appendChild(filaGramos);
    }
    ficha.classList.remove("oculto");
  }

  // Lista de lo añadido (cada línea con sus macros) y el total
  function pintarLista() {
    const lista = elementos.lista;
    lista.textContent = "";
    anadidos.forEach((ingrediente, posicion) => {
      const elemento = document.createElement("li");

      const texto = document.createElement("div");
      texto.className = "anadido-texto";
      const nombre = document.createElement("span");
      nombre.className = "anadido-nombre";
      nombre.textContent = ingrediente.nombre;    // textContent: nunca se interpreta como HTML
      const cifras = document.createElement("span");
      pintarCifras(cifras, ingrediente.macros);
      texto.append(nombre, cifras);

      const gramos = document.createElement("span");
      gramos.className = "gramos numero";
      gramos.textContent = decimal(ingrediente.gramos) + " g";

      const quitar = document.createElement("button");
      quitar.type = "button";
      quitar.className = "quitar";
      quitar.textContent = "×";
      quitar.setAttribute("aria-label", "Quitar " + ingrediente.nombre);
      quitar.addEventListener("click", () => {
        anadidos.splice(posicion, 1);   // lo quita de la lista
        pintarLista();
      });

      elemento.append(texto, gramos, quitar);
      lista.appendChild(elemento);
    });

    // Línea del total: "La receta: 120 g   336 kcal  P 18 g ..."
    const total = elementos.total;
    total.textContent = "";
    if (anadidos.length === 0) {
      total.classList.add("oculto");
      return;
    }
    const suma = sumarMacros(anadidos.map((ingrediente) => ingrediente.macros));
    const etiqueta = document.createElement("span");
    etiqueta.className = "total-etiqueta";
    etiqueta.textContent = elementos.textoTotal + ": " + decimal(suma.gramos) + " g";
    const cifras = document.createElement("span");
    pintarCifras(cifras, suma);
    total.append(etiqueta, cifras);
    total.classList.remove("oculto");
  }

  // Añade el ingrediente elegido con sus gramos. Devuelve true si lo ha añadido.
  function anadir() {
    const gramos = leerGramos(elementos.gramos);
    if (!elegido) {
      mostrarMensaje(elementos.mensaje, "Elige un ingrediente de la lista del buscador.");
      elementos.buscar.focus();
      return false;
    }
    if (gramos === null) {
      mostrarMensaje(elementos.mensaje, "Escribe los gramos de " + elegido.nombre + ".");
      elementos.gramos.focus();
      return false;
    }
    anadidos.push({ nombre: elegido.nombre, gramos: gramos, macros: escalarMacros(elegido, gramos) });
    pintarLista();
    mostrarMensaje(elementos.mensaje, "");
    // Deja el buscador listo para el siguiente ingrediente
    elegido = null;
    elementos.buscar.value = "";
    elementos.gramos.value = "";
    pintarFicha();
    elementos.buscar.focus();
    return true;
  }

  // ¿Hay un ingrediente elegido y con gramos que aún no se ha añadido con el botón?
  function hayPendiente() {
    return elegido !== null && leerGramos(elementos.gramos) !== null;
  }

  // Buscador: al elegir, se guarda el ingrediente, se enseña su ficha y el cursor salta a los gramos
  crearBuscador(elementos.buscar, elementos.resultados, (ingrediente) => {
    elegido = ingrediente;
    pintarFicha();
    if (ingrediente) elementos.gramos.focus();
  });

  // Si eliges un ingrediente, pones los gramos y vuelves al buscador sin pulsar "Añadir",
  // se añade solo: así no se pierde al buscar el siguiente
  elementos.buscar.addEventListener("focus", () => {
    if (hayPendiente()) anadir();
  });

  // Al escribir los gramos, la ficha calcula las macros de esos gramos
  elementos.gramos.addEventListener("input", pintarFicha);
  elementos.gramos.addEventListener("keydown", (evento) => { if (evento.key === "Enter") anadir(); });
  elementos.anadir.addEventListener("click", anadir);

  return {
    // Lo que se envía al servidor: [{ nombre, gramos }]
    obtener: () => anadidos.map((ingrediente) => ({ nombre: ingrediente.nombre, gramos: ingrediente.gramos })),

    // Antes de guardar: añade lo que esté a medias y comprueba que hay algo.
    // Devuelve true si se puede guardar.
    prepararParaGuardar() {
      if (hayPendiente()) anadir();
      else if (elegido !== null) {
        // Hay un ingrediente elegido pero sin gramos: mejor avisar que guardar sin él
        mostrarMensaje(elementos.mensaje, "Escribe los gramos de " + elegido.nombre + " o bórralo del buscador.");
        elementos.gramos.focus();
        return false;
      }
      if (anadidos.length === 0) {
        mostrarMensaje(elementos.mensaje, "Añade al menos un ingrediente.");
        return false;
      }
      return true;
    },

    // Deja la lista vacía (después de guardar)
    vaciar() {
      anadidos.length = 0;
      pintarLista();
    }
  };
}
