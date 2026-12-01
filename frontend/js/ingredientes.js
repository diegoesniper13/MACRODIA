// ingredientes.js
// Página "Ingredientes": tabla con todos los ingredientes y sus macros (GET /ingredientes/todos).
// Se filtra por nombre según escribes, se ordena pulsando en las columnas
// y las cifras se pueden calcular para otros gramos (por defecto, 100 g).

const campoFiltro = document.getElementById("filtro");
const campoGramos = document.getElementById("gramos-tabla");
const cuerpo = document.getElementById("filas");
const cuantos = document.getElementById("cuantos");

let ingredientes = [];                       // todos, tal como llegan del servidor
let orden = { columna: "nombre", subiendo: true };

// Quita tildes y mayúsculas para comparar: "Plátano" y "platano" son lo mismo
function normalizar(texto) {
  return texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

// Gramos para los que se calcula la tabla (si el campo no es válido, 100)
function gramosTabla() {
  const valor = Number(campoGramos.value.replace(",", "."));
  return valor > 0 && valor <= 10000 ? valor : 100;
}

// Dibuja la tabla con el filtro, el orden y los gramos actuales
function pintar() {
  const texto = normalizar(campoFiltro.value.trim());
  const gramos = gramosTabla();

  // 1. Filtra por nombre
  const visibles = ingredientes.filter((ingrediente) => normalizar(ingrediente.nombre).includes(texto));

  // 2. Ordena: los nombres alfabéticamente y las cifras de mayor a menor (o al revés)
  visibles.sort((a, b) => {
    const resultado = orden.columna === "nombre"
      ? a.nombre.localeCompare(b.nombre, "es")
      : a[orden.columna] / a.gramos - b[orden.columna] / b.gramos;   // por gramo, por si alguno no viene por 100 g
    return orden.subiendo ? resultado : -resultado;
  });

  // 3. Dibuja las filas (textContent: nunca se interpreta como HTML)
  cuerpo.textContent = "";
  for (const ingrediente of visibles) {
    const factor = gramos / ingrediente.gramos;
    const fila = document.createElement("tr");
    const nombre = document.createElement("td");
    nombre.textContent = ingrediente.nombre;
    fila.appendChild(nombre);
    const cifras = [
      entero(ingrediente.calorias * factor),
      decimal(ingrediente.proteinas * factor) + " g",
      decimal(ingrediente.carbohidratos * factor) + " g",
      decimal(ingrediente.grasas * factor) + " g"
    ];
    for (const cifra of cifras) {
      const celda = document.createElement("td");
      celda.className = "cifra numero";
      celda.textContent = cifra;
      fila.appendChild(celda);
    }
    cuerpo.appendChild(fila);
  }

  // 4. Cuántos se ven
  cuantos.textContent = visibles.length === 0
    ? "No hay ningún ingrediente con ese nombre."
    : `${visibles.length} de ${ingredientes.length} ingredientes, con las cifras para ${decimal(gramos)} g.`;

  // 5. Marca la columna por la que se ordena (aria-sort lo leen los lectores de pantalla)
  for (const boton of document.querySelectorAll("th button")) {
    const th = boton.parentElement;
    if (boton.dataset.columna === orden.columna) th.setAttribute("aria-sort", orden.subiendo ? "ascending" : "descending");
    else th.removeAttribute("aria-sort");
  }
}

// Pulsar una columna: si ya era esa, da la vuelta al orden; si no, ordena por ella
// (los nombres empiezan de la A a la Z y las cifras de más a menos)
for (const boton of document.querySelectorAll("th button")) {
  boton.addEventListener("click", () => {
    const columna = boton.dataset.columna;
    if (orden.columna === columna) orden.subiendo = !orden.subiendo;
    else orden = { columna: columna, subiendo: columna === "nombre" };
    pintar();
  });
}

campoFiltro.addEventListener("input", pintar);
campoGramos.addEventListener("input", pintar);

// Al abrir la página: pide todos los ingredientes una vez y luego todo se hace en el navegador
usuarioListo.then(async (usuario) => {
  if (!usuario) return;
  const respuesta = await pedir("/ingredientes/todos");
  if (!respuesta.ok) {
    cuantos.textContent = "No se han podido cargar los ingredientes.";
    return;
  }
  ingredientes = respuesta.datos.ingredientes;
  pintar();
  campoFiltro.focus();
});
