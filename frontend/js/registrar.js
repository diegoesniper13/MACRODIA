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
const campoBuscar = document.getElementById("buscar");
const campoGramos = document.getElementById("gramos");
const mensajeIngredientes = document.getElementById("mensaje-ingredientes");
let ingredienteElegido = null;    // { id, nombre } del buscador, o null
const anadidos = [];              // ingredientes de la comida: [{ nombre, gramos }]

// Al elegir en el buscador, se guarda y el cursor salta a los gramos
crearBuscador(campoBuscar, document.getElementById("resultados"), (ingrediente) => {
  ingredienteElegido = ingrediente;
  if (ingrediente) campoGramos.focus();
});

// Dibuja la lista de ingredientes añadidos, cada uno con su botón para quitarlo
function pintarAnadidos() {
  const lista = document.getElementById("anadidos");
  lista.innerHTML = "";
  anadidos.forEach((ingrediente, posicion) => {
    const elemento = document.createElement("li");
    const nombre = document.createElement("span");
    nombre.textContent = ingrediente.nombre;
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
      pintarAnadidos();
    });
    elemento.append(nombre, gramos, quitar);
    lista.appendChild(elemento);
  });
}

// Lee un número de gramos (acepta la coma española); devuelve null si no es válido
function leerGramos(campo) {
  const valor = Number(campo.value.replace(",", "."));
  return campo.value !== "" && valor > 0 && valor <= 10000 ? valor : null;
}

// Botón "Añadir" (o Enter en los gramos)
function anadir() {
  const gramos = leerGramos(campoGramos);
  if (!ingredienteElegido) {
    mostrarMensaje(mensajeIngredientes, "Elige un ingrediente de la lista del buscador.");
    campoBuscar.focus();
    return;
  }
  if (gramos === null) {
    mostrarMensaje(mensajeIngredientes, "Escribe los gramos que has comido.");
    campoGramos.focus();
    return;
  }
  anadidos.push({ nombre: ingredienteElegido.nombre, gramos: gramos });
  pintarAnadidos();
  mostrarMensaje(mensajeIngredientes, "");
  // Deja el buscador listo para el siguiente ingrediente
  campoBuscar.value = "";
  campoGramos.value = "";
  ingredienteElegido = null;
  campoBuscar.focus();
}
document.getElementById("anadir").addEventListener("click", anadir);
campoGramos.addEventListener("keydown", (evento) => { if (evento.key === "Enter") anadir(); });

// Botón "Guardar comida"
document.getElementById("guardar-ingredientes").addEventListener("click", async () => {
  if (anadidos.length === 0) {
    mostrarMensaje(mensajeIngredientes, "Añade al menos un ingrediente.");
    return;
  }
  const respuesta = await pedir("/comidas", "POST", {
    fecha: campoFecha.value,
    tipo: campoTipo.value,
    ingredientes: anadidos
  });
  if (!respuesta.ok) {
    mostrarMensaje(mensajeIngredientes, respuesta.datos.error || "No se ha podido guardar la comida.");
    return;
  }
  mostrarMensaje(mensajeIngredientes, "Comida guardada.", "ok");
  mostrarResumen(respuesta.datos.totales);
  anadidos.length = 0;      // vacía la lista para la siguiente comida
  pintarAnadidos();
  cargarComidasDia();
});

// ---------- Forma 2: un plato guardado ----------
const campoPlato = document.getElementById("plato");
const campoGramosPlato = document.getElementById("gramos-plato");
const mensajePlato = document.getElementById("mensaje-plato");

// Rellena el desplegable con tus platos (o enseña cómo crear uno si no tienes)
async function cargarPlatos() {
  const respuesta = await pedir("/platos");
  if (!respuesta.ok) return;
  const platos = respuesta.datos.platos;
  document.getElementById("sin-platos").classList.toggle("oculto", platos.length > 0);
  document.getElementById("con-platos").classList.toggle("oculto", platos.length === 0);
  campoPlato.innerHTML = "";
  for (const plato of platos) {
    const opcion = document.createElement("option");
    opcion.value = plato.id;
    opcion.textContent = plato.nombre;
    campoPlato.appendChild(opcion);
  }
}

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
