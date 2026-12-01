// platos.js
// Crea platos (recetas) con sus ingredientes y gramos de base -> POST /platos
// y enseña la lista de platos que ya tienes -> GET /platos

const campoNombre = document.getElementById("nombre");
const campoBuscar = document.getElementById("buscar");
const campoGramos = document.getElementById("gramos");
const mensaje = document.getElementById("mensaje");
const resumen = document.getElementById("resumen");
let ingredienteElegido = null;    // { id, nombre } del buscador, o null
const anadidos = [];              // ingredientes de la receta: [{ nombre, gramos }]

// Al elegir en el buscador, se guarda y el cursor salta a los gramos
crearBuscador(campoBuscar, document.getElementById("resultados"), (ingrediente) => {
  ingredienteElegido = ingrediente;
  if (ingrediente) campoGramos.focus();
});

// Dibuja los ingredientes de la receta y el peso total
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
      anadidos.splice(posicion, 1);
      pintarAnadidos();
    });
    elemento.append(nombre, gramos, quitar);
    lista.appendChild(elemento);
  });

  // Peso de la receta entera: es el que se usará para repartir el peso al comértelo
  const total = anadidos.reduce((suma, ingrediente) => suma + ingrediente.gramos, 0);
  document.getElementById("peso-total").textContent =
    anadidos.length > 0 ? `La receta pesa ${decimal(total)} g en total.` : "";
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
    mostrarMensaje(mensaje, "Elige un ingrediente de la lista del buscador.");
    campoBuscar.focus();
    return;
  }
  if (gramos === null) {
    mostrarMensaje(mensaje, "Escribe los gramos que lleva la receta.");
    campoGramos.focus();
    return;
  }
  anadidos.push({ nombre: ingredienteElegido.nombre, gramos: gramos });
  pintarAnadidos();
  mostrarMensaje(mensaje, "");
  campoBuscar.value = "";
  campoGramos.value = "";
  ingredienteElegido = null;
  campoBuscar.focus();
}
document.getElementById("anadir").addEventListener("click", anadir);
campoGramos.addEventListener("keydown", (evento) => { if (evento.key === "Enter") anadir(); });

// Botón "Guardar plato"
document.getElementById("guardar").addEventListener("click", async () => {
  const nombre = campoNombre.value.trim();
  if (!nombre) {
    mostrarMensaje(mensaje, "Ponle un nombre al plato.");
    campoNombre.focus();
    return;
  }
  if (anadidos.length === 0) {
    mostrarMensaje(mensaje, "Añade al menos un ingrediente.");
    return;
  }

  const respuesta = await pedir("/platos", "POST", { nombre: nombre, ingredientes: anadidos });
  if (!respuesta.ok) {
    mostrarMensaje(mensaje, respuesta.datos.error || "No se ha podido guardar el plato.");
    return;
  }

  // Enseña lo que tiene la receta entera
  const totales = respuesta.datos.totales;
  mostrarMensaje(mensaje, "Plato guardado.", "ok");
  resumen.textContent = "";
  const partes = [
    ["Receta entera", decimal(totales.gramos) + " g"],
    ["Calorías", entero(totales.calorias) + " kcal"],
    ["Proteína", decimal(totales.proteinas) + " g"],
    ["Carbohidratos", decimal(totales.carbohidratos) + " g"],
    ["Grasas", decimal(totales.grasas) + " g"]
  ];
  for (const [texto, valor] of partes) {
    const parte = document.createElement("span");
    const fuerte = document.createElement("strong");
    fuerte.textContent = valor;
    parte.append(texto + ": ", fuerte);
    resumen.appendChild(parte);
  }
  resumen.classList.remove("oculto");

  // Deja el formulario vacío para el siguiente plato y actualiza la lista
  campoNombre.value = "";
  anadidos.length = 0;
  pintarAnadidos();
  cargarPlatos();
});

// Lista de tus platos
async function cargarPlatos() {
  const respuesta = await pedir("/platos");
  if (!respuesta.ok) return;
  const lista = document.getElementById("lista-platos");
  lista.innerHTML = "";
  if (respuesta.datos.platos.length === 0) {
    const vacio = document.createElement("li");
    vacio.className = "vacio";
    vacio.textContent = "Aún no tienes platos. Crea el primero con lo que comes más a menudo.";
    lista.appendChild(vacio);
    return;
  }
  for (const plato of respuesta.datos.platos) {
    const elemento = document.createElement("li");
    elemento.textContent = plato.nombre;
    lista.appendChild(elemento);
  }
}

usuarioListo.then((usuario) => { if (usuario) cargarPlatos(); });
