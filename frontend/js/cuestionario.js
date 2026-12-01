// cuestionario.js
// Enseña las preguntas de una en una, guarda las respuestas y al final las envía
// a POST /objetivos, que calcula y guarda los objetivos. Luego enseña el resultado.

const pantallas = document.querySelectorAll(".pregunta");   // todas las pantallas, en orden
const TOTAL_PREGUNTAS = 6;                                  // la 0 es la bienvenida y la 7 el resultado
let pasoActual = 0;

// Respuestas que se van rellenando
const respuestas = { sexo: null, edad: null, altura: null, peso: null, actividad: null, objetivo: null };

// Límites de las preguntas de número: [id del campo, mínimo, máximo, texto del error]
const NUMEROS = {
  2: ["edad", 14, 100, "Escribe una edad entre 14 y 100 años."],
  3: ["altura", 120, 230, "Escribe tu altura en centímetros, entre 120 y 230."],
  4: ["peso", 30, 300, "Escribe tu peso en kilos, entre 30 y 300."]
};

// ---------- Mostrar una pantalla ----------
function irA(paso) {
  pasoActual = paso;
  pantallas.forEach((pantalla) => {
    pantalla.classList.toggle("oculto", Number(pantalla.dataset.paso) !== paso);
  });

  // Barra de progreso y "Paso X de 6" (solo en las preguntas)
  const progreso = Math.min(paso, TOTAL_PREGUNTAS) / TOTAL_PREGUNTAS * 100;
  document.getElementById("progreso").style.width = progreso + "%";
  const textoPaso = paso >= 1 && paso <= TOTAL_PREGUNTAS ? `Paso ${paso} de ${TOTAL_PREGUNTAS}` : "";
  document.getElementById("paso-numero").textContent = textoPaso;

  // En las preguntas de número, pone el cursor en el campo directamente
  if (NUMEROS[paso]) document.getElementById(NUMEROS[paso][0]).focus();
}

// ---------- Preguntas de número (edad, altura, peso) ----------
// Comprueba el número escrito; si está bien lo guarda y devuelve true
function guardarNumero(paso) {
  const [id, minimo, maximo, error] = NUMEROS[paso];
  const campo = document.getElementById(id);
  // Acepta la coma española (72,5) cambiándola por un punto
  const valor = Number(campo.value.replace(",", "."));
  const mensaje = pantallas[paso].querySelector(".mensaje");

  const esValido = campo.value !== "" && !Number.isNaN(valor) && valor >= minimo && valor <= maximo;
  // La edad tiene que ser un número entero
  if (!esValido || (id === "edad" && !Number.isInteger(valor))) {
    mostrarMensaje(mensaje, error);
    return false;
  }
  mostrarMensaje(mensaje, "");
  respuestas[id] = valor;
  return true;
}

// ---------- Botones "Siguiente" y "Atrás" ----------
document.querySelectorAll("[data-accion]").forEach((boton) => {
  boton.addEventListener("click", () => {
    if (boton.dataset.accion === "atras") {
      irA(pasoActual - 1);
    } else if (!NUMEROS[pasoActual] || guardarNumero(pasoActual)) {
      irA(pasoActual + 1);
    }
  });
});

// Enter en un campo de número = "Siguiente"
Object.values(NUMEROS).forEach(([id]) => {
  document.getElementById(id).addEventListener("keydown", (evento) => {
    if (evento.key === "Enter" && guardarNumero(pasoActual)) irA(pasoActual + 1);
  });
});

// ---------- Preguntas de elegir (sexo, actividad, objetivo) ----------
document.querySelectorAll(".opciones").forEach((grupo) => {
  const dato = grupo.dataset.dato;    // "sexo", "actividad" u "objetivo"
  grupo.querySelectorAll(".opcion").forEach((opcion) => {
    opcion.addEventListener("click", () => {
      // Marca la opción elegida y desmarca las demás
      grupo.querySelectorAll(".opcion").forEach((otra) => otra.setAttribute("aria-pressed", "false"));
      opcion.setAttribute("aria-pressed", "true");
      respuestas[dato] = opcion.dataset.valor;

      // Pasa sola a la siguiente pregunta, con una pequeña pausa para que se vea lo elegido.
      // En la última pregunta, en vez de pasar, envía las respuestas
      setTimeout(() => {
        if (dato === "objetivo") enviar();
        else irA(pasoActual + 1);
      }, 250);
    });
  });
});

// ---------- Enviar y enseñar el resultado ----------
async function enviar() {
  const respuesta = await pedir("/objetivos", "POST", respuestas);
  if (!respuesta.ok) {
    const mensaje = pantallas[TOTAL_PREGUNTAS].querySelector(".mensaje");
    mostrarMensaje(mensaje, respuesta.datos.error || "No se han podido guardar tus respuestas.");
    return;
  }

  irA(TOTAL_PREGUNTAS + 1);
  const objetivos = respuesta.datos.objetivos;
  document.getElementById("resultado-proteinas").textContent = objetivos.proteinas + " g";
  document.getElementById("resultado-carbohidratos").textContent = objetivos.carbohidratos + " g";
  document.getElementById("resultado-grasas").textContent = objetivos.grasas + " g";
  contarHasta(document.getElementById("resultado-kcal"), objetivos.calorias);
}

// Animación del número de calorías: sube de 0 a su valor en algo más de un segundo
function contarHasta(elemento, final) {
  // Si la persona prefiere menos movimiento, se pone el número directamente
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    elemento.textContent = entero(final);
    return;
  }
  const duracion = 1100;
  const inicio = performance.now();
  function fotograma(ahora) {
    const avance = Math.min((ahora - inicio) / duracion, 1);
    const suavizado = 1 - Math.pow(1 - avance, 3);     // empieza rápido y frena al final
    elemento.textContent = entero(final * suavizado);
    if (avance < 1) requestAnimationFrame(fotograma);
  }
  requestAnimationFrame(fotograma);
}

// ---------- Al abrir la página ----------
// Comprueba que hay sesión (si no, pedir() lleva al login) y rellena lo que ya hubiera respondido
async function empezar() {
  const respuesta = await pedir("/usuario");
  if (!respuesta.ok) return;
  const usuario = respuesta.datos;
  for (const id of ["edad", "altura", "peso"]) {
    if (usuario[id] !== null) document.getElementById(id).value = usuario[id];
  }
  irA(0);
}

empezar();
