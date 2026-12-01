// inicio.js
// Pantalla principal: barra de calorías del día, las macros y la lista de comidas.
// Se puede ir a otros días con las flechas (la fecha va en la URL: inicio.html?fecha=2026-12-01).

// Día que se está viendo: el de la URL o, si no hay, hoy
const parametros = new URLSearchParams(location.search);
let fecha = parametros.get("fecha") || hoy();

// Pone el ancho de una barra (en %), sin pasar del 100 %
function anchoBarra(elemento, valor, objetivo) {
  const porcentaje = objetivo > 0 ? Math.min(valor / objetivo * 100, 100) : 0;
  elemento.style.width = porcentaje + "%";
  return porcentaje;
}

async function cargarDia() {
  // Espera a tener los datos del usuario (sus objetivos), que carga menu.js
  const usuario = await usuarioListo;
  if (!usuario) return;

  // Saludo y día
  document.getElementById("saludo").textContent = `Hola, ${usuario.nombre_usuario}`;
  document.getElementById("dia").textContent = fechaBonita(fecha);
  document.getElementById("subtitulo-dia").textContent =
    textoAFecha(fecha).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  // No se puede ir al futuro
  document.getElementById("dia-siguiente").disabled = fecha >= hoy();

  // Comidas de ese día
  const respuesta = await pedir("/comidas?fecha=" + fecha);
  if (!respuesta.ok) return;
  const total = respuesta.datos.total_dia;

  // ---- Calorías ----
  const objetivoKcal = usuario.objetivo_calorias;
  document.getElementById("kcal-comidas").textContent = entero(total.calorias);
  document.getElementById("kcal-objetivo").textContent = `de ${entero(objetivoKcal)} kcal`;
  document.getElementById("marca-final").textContent = entero(objetivoKcal) + " kcal";

  const restan = objetivoKcal - total.calorias;
  const textoRestan = document.getElementById("kcal-restan");
  const barra = document.getElementById("barra-calorias");
  if (restan >= 0) {
    textoRestan.innerHTML = "Te quedan <strong></strong>";
    textoRestan.querySelector("strong").textContent = entero(restan) + " kcal";
    textoRestan.classList.remove("pasado");
    barra.classList.remove("pasado");
  } else {
    textoRestan.innerHTML = "Te has pasado <strong></strong>";
    textoRestan.querySelector("strong").textContent = entero(-restan) + " kcal";
    textoRestan.classList.add("pasado");
    barra.classList.add("pasado");
  }

  // La barra y el muslito avanzan a la vez (el retraso deja ver la animación al abrir)
  requestAnimationFrame(() => {
    const porcentaje = anchoBarra(document.getElementById("relleno-calorias"), total.calorias, objetivoKcal);
    document.getElementById("muslito").style.left = porcentaje + "%";
    barra.setAttribute("aria-valuenow", Math.round(porcentaje));
  });

  // ---- Macros ----
  for (const macro of ["proteinas", "carbohidratos", "grasas"]) {
    const objetivo = usuario["objetivo_" + macro];
    document.getElementById(macro + "-comidas").textContent = entero(total[macro]);
    document.getElementById(macro + "-objetivo").textContent = entero(objetivo);
    requestAnimationFrame(() => anchoBarra(document.getElementById("barra-" + macro), total[macro], objetivo));
  }

  // ---- Lista de comidas (sin botón de borrar: eso está en "Registrar comida") ----
  pintarComidas(document.getElementById("lista-comidas"), respuesta.datos.comidas);
}

// Flechas para cambiar de día: cambian la URL y recargan los datos
function cambiarDia(dias) {
  fecha = sumarDias(fecha, dias);
  history.replaceState(null, "", "?fecha=" + fecha);
  cargarDia();
}
document.getElementById("dia-anterior").addEventListener("click", () => cambiarDia(-1));
document.getElementById("dia-siguiente").addEventListener("click", () => cambiarDia(1));

cargarDia();
