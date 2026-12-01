// platos.js
// Crea platos (recetas) con sus ingredientes y gramos de base -> POST /platos
// y enseña la lista de platos que ya tienes, con lo que llevan y sus macros -> GET /platos
// El buscador, la ficha del ingrediente y la lista de añadidos vienen de lista-ingredientes.js

const campoNombre = document.getElementById("nombre");
const mensaje = document.getElementById("mensaje");
const resumen = document.getElementById("resumen");

// Buscador + gramos + Añadir, con la ficha de macros y el total de la receta
const receta = crearListaIngredientes({
  buscar: document.getElementById("buscar"),
  gramos: document.getElementById("gramos"),
  resultados: document.getElementById("resultados"),
  anadir: document.getElementById("anadir"),
  ficha: document.getElementById("ficha"),
  lista: document.getElementById("anadidos"),
  total: document.getElementById("total"),
  mensaje: mensaje,
  textoTotal: "La receta"
});

// Botón "Guardar plato"
document.getElementById("guardar").addEventListener("click", async () => {
  const nombre = campoNombre.value.trim();
  if (!nombre) {
    mostrarMensaje(mensaje, "Ponle un nombre al plato.");
    campoNombre.focus();
    return;
  }
  // Añade el ingrediente que esté a medias y comprueba que hay al menos uno
  if (!receta.prepararParaGuardar()) return;

  const respuesta = await pedir("/platos", "POST", { nombre: nombre, ingredientes: receta.obtener() });
  if (!respuesta.ok) {
    mostrarMensaje(mensaje, respuesta.datos.error || "No se ha podido guardar el plato.");
    return;
  }

  // Enseña lo que tiene la receta entera
  const totales = respuesta.datos.totales;
  mostrarMensaje(mensaje, "Plato guardado.", "ok");
  resumen.textContent = "";
  const etiqueta = document.createElement("span");
  etiqueta.className = "total-etiqueta";
  etiqueta.textContent = "Receta entera: " + decimal(totales.gramos) + " g";
  const cifras = document.createElement("span");
  pintarCifras(cifras, totales);
  resumen.append(etiqueta, cifras);
  resumen.classList.remove("oculto");

  // Deja el formulario vacío para el siguiente plato y actualiza la lista
  campoNombre.value = "";
  receta.vaciar();
  cargarPlatos();
});

// Lista de tus platos: nombre, peso y macros de la receta entera, y qué lleva
async function cargarPlatos() {
  const respuesta = await pedir("/platos");
  if (!respuesta.ok) return;
  const lista = document.getElementById("lista-platos");
  lista.textContent = "";
  if (respuesta.datos.platos.length === 0) {
    const vacio = document.createElement("li");
    vacio.className = "vacio";
    vacio.textContent = "Aún no tienes platos. Crea el primero con lo que comes más a menudo.";
    lista.appendChild(vacio);
    return;
  }
  for (const plato of respuesta.datos.platos) {
    const elemento = document.createElement("li");

    // Nombre y peso de la receta
    const cabecera = document.createElement("div");
    cabecera.className = "plato-cabecera";
    const nombre = document.createElement("span");
    nombre.className = "plato-nombre";
    nombre.textContent = plato.nombre;          // textContent: lo escribió el usuario
    const peso = document.createElement("span");
    peso.className = "gramos numero";
    peso.textContent = decimal(plato.totales.gramos) + " g";
    cabecera.append(nombre, peso);

    // Macros de la receta entera
    const cifras = document.createElement("div");
    pintarCifras(cifras, plato.totales);

    // Qué lleva: "pan blanco 80 g, mortadela 40 g"
    const ingredientes = document.createElement("p");
    ingredientes.className = "plato-ingredientes";
    ingredientes.textContent = plato.ingredientes
      .map((ingrediente) => ingrediente.nombre + " " + decimal(ingrediente.gramos) + " g")
      .join(", ");

    elemento.append(cabecera, cifras, ingredientes);
    lista.appendChild(elemento);
  }
}

usuarioListo.then((usuario) => { if (usuario) cargarPlatos(); });
