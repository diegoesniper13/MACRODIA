// registrar.js
// Registra una comida de dos formas:
//   1. Con ingredientes sueltos (buscador + gramos)      -> POST /comidas
//   2. Con un plato guardado y el peso que te has comido  -> POST /comer_plato
// Debajo enseña las comidas de ese día, con un botón para borrarlas (POST /eliminar_comida).

const campoFecha = document.getElementById("fecha");
const campoTipo = document.getElementById("tipo");
const resumen = document.getElementById("resumen");

// ---------- Día y tipo de comida ----------
// El día empieza en el de la URL (registrar.html?fecha=...) o en hoy. No se puede elegir un día futuro
campoFecha.value = new URLSearchParams(location.search).get("fecha") || hoy();
campoFecha.max = hoy();

// Propone el tipo de comida según la hora (se puede cambiar)
function tipoPorHora() {
  const hora = new Date().getHours();
  if (hora < 11) return "desayuno";
  if (hora < 13) return "almuerzo";
  if (hora < 16) return "comida";
  if (hora < 20) return "merienda";
  return "cena";
}
campoTipo.value = tipoPorHora();

// Al cambiar de día se recarga la lista de abajo
campoFecha.addEventListener("change", cargarComidasDia);

// ---------- Interruptor entre las dos formas ----------
const botonIngredientes = document.getElementById("modo-ingredientes");
const botonPlato = document.getElementById("modo-plato");

function cambiarModo(conPlato) {
  botonIngredientes.setAttribute("aria-pressed", String(!conPlato));
  botonPlato.setAttribute("aria-pressed", String(conPlato));
  document.getElementById("panel-ingredientes").classList.toggle("oculto", conPlato);
  document.getElementById("panel-plato").classList.toggle("oculto", !conPlato);
  resumen.classList.add("oculto");
}
botonIngredientes.addEventListener("click", () => cambiarModo(false));
botonPlato.addEventListener("click", () => cambiarModo(true));

// ---------- Forma 1: ingredientes sueltos ----------
// El buscador, la ficha del ingrediente y la lista de añadidos vienen de lista-ingredientes.js
const mensajeIngredientes = document.getElementById("mensaje-ingredientes");
const comida = crearListaIngredientes({
  buscar: document.getElementById("buscar"),
  gramos: document.getElementById("gramos"),
  resultados: document.getElementById("resultados"),
  anadir: document.getElementById("anadir"),
  ficha: document.getElementById("ficha"),
  lista: document.getElementById("anadidos"),
  total: document.getElementById("total"),
  mensaje: mensajeIngredientes,
  textoTotal: "La comida"
});

// Botón "Guardar comida"
document.getElementById("guardar-ingredientes").addEventListener("click", async () => {
  // Añade el ingrediente que esté a medias y comprueba que hay al menos uno
  if (!comida.prepararParaGuardar()) return;
  const respuesta = await pedir("/comidas", "POST", {
    fecha: campoFecha.value,
    tipo: campoTipo.value,
    ingredientes: comida.obtener()
  });
  if (!respuesta.ok) {
    mostrarMensaje(mensajeIngredientes, respuesta.datos.error || "No se ha podido guardar la comida.");
    return;
  }
  mostrarMensaje(mensajeIngredientes, "Comida guardada.", "ok");
  mostrarResumen(respuesta.datos.totales);
  comida.vaciar();      // vacía la lista para la siguiente comida
  cargarComidasDia();
});

// ---------- Forma 2: un plato guardado ----------
const campoPlato = document.getElementById("plato");
const campoGramosPlato = document.getElementById("gramos-plato");
const mensajePlato = document.getElementById("mensaje-plato");

let platos = [];      // tus platos, con sus ingredientes y los totales de la receta entera

// Rellena el desplegable con tus platos (o enseña cómo crear uno si no tienes)
async function cargarPlatos() {
  const respuesta = await pedir("/platos");
  if (!respuesta.ok) return;
  platos = respuesta.datos.platos;
  document.getElementById("sin-platos").classList.toggle("oculto", platos.length > 0);
  document.getElementById("con-platos").classList.toggle("oculto", platos.length === 0);
  campoPlato.innerHTML = "";
  for (const plato of platos) {
    const opcion = document.createElement("option");
    opcion.value = plato.id;
    opcion.textContent = plato.nombre;
    campoPlato.appendChild(opcion);
  }
  pintarFichaPlato();
}

// Debajo del desplegable: qué lleva el plato elegido, sus macros por 100 g
// y, si has puesto los gramos, las macros de lo que te has comido
function pintarFichaPlato() {
  const ficha = document.getElementById("ficha-plato");
  ficha.textContent = "";
  const plato = platos.find((p) => String(p.id) === campoPlato.value);
  if (!plato) return;

  const ingredientes = document.createElement("p");
  ingredientes.className = "ficha-titulo";
  ingredientes.textContent = "Lleva " + plato.ingredientes
    .map((ingrediente) => ingrediente.nombre + " " + decimal(ingrediente.gramos) + " g")
    .join(", ");
  ficha.appendChild(ingredientes);

  // Una fila de la ficha: etiqueta a la izquierda y macros a la derecha
  function fila(texto, macros, destacada) {
    const elemento = document.createElement("div");
    elemento.className = destacada ? "ficha-fila destacada" : "ficha-fila";
    const etiqueta = document.createElement("span");
    etiqueta.className = "ficha-etiqueta";
    etiqueta.textContent = texto;
    const cifras = document.createElement("span");
    pintarCifras(cifras, macros);
    elemento.append(etiqueta, cifras);
    ficha.appendChild(elemento);
  }

  // La receta entera tratada como un solo "ingrediente" de plato.totales.gramos gramos
  fila("Receta entera (" + decimal(plato.totales.gramos) + " g)", plato.totales, false);
  const gramos = leerGramos(campoGramosPlato);
  if (gramos !== null) fila("En " + decimal(gramos) + " g", escalarMacros(plato.totales, gramos), true);
}
campoPlato.addEventListener("change", pintarFichaPlato);
campoGramosPlato.addEventListener("input", pintarFichaPlato);

document.getElementById("guardar-plato").addEventListener("click", async () => {
  const gramos = leerGramos(campoGramosPlato);
  if (gramos === null) {
    mostrarMensaje(mensajePlato, "Escribe los gramos que has comido de ese plato.");
    return;
  }
  const respuesta = await pedir("/comer_plato", "POST", {
    plato_id: Number(campoPlato.value),
    gramos: gramos,
    fecha: campoFecha.value,
    tipo: campoTipo.value
  });
  if (!respuesta.ok) {
    mostrarMensaje(mensajePlato, respuesta.datos.error || "No se ha podido guardar la comida.");
    return;
  }
  mostrarMensaje(mensajePlato, "Comida guardada.", "ok");
  mostrarResumen(respuesta.datos.totales);
  campoGramosPlato.value = "";
  pintarFichaPlato();
  cargarComidasDia();
});

// ---------- Resumen de la comida guardada ----------
function mostrarResumen(totales) {
  resumen.innerHTML = "";
  const partes = [
    ["Calorías", entero(totales.calorias) + " kcal"],
    ["Proteína", decimal(totales.proteinas) + " g"],
    ["Carbohidratos", decimal(totales.carbohidratos) + " g"],
    ["Grasas", decimal(totales.grasas) + " g"]
  ];
  for (const [nombre, valor] of partes) {
    const parte = document.createElement("span");
    const fuerte = document.createElement("strong");
    fuerte.textContent = valor;
    parte.append(nombre + ": ", fuerte);
    resumen.appendChild(parte);
  }
  resumen.classList.remove("oculto");
}

// ---------- Comidas del día, con borrar ----------
async function cargarComidasDia() {
  const fecha = campoFecha.value;
  document.getElementById("titulo-dia").textContent =
    fecha === hoy() ? "Comidas de hoy" : "Comidas del " + textoAFecha(fecha).toLocaleDateString("es-ES", { day: "numeric", month: "long" });
  const respuesta = await pedir("/comidas?fecha=" + fecha);
  if (!respuesta.ok) return;
  pintarComidas(document.getElementById("lista-comidas"), respuesta.datos.comidas, async (comidaId) => {
    await pedir("/eliminar_comida", "POST", { comida_id: comidaId });
    cargarComidasDia();
  });
}

// ---------- Al abrir la página ----------
usuarioListo.then((usuario) => {
  if (!usuario) return;
  cargarPlatos();
  cargarComidasDia();
});
