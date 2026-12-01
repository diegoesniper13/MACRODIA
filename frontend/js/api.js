// api.js
// Funciones que usan todas las páginas: hablar con el servidor (fetch),
// trabajar con fechas y escribir números bonitos.
// Se carga la primera en cada página, antes que el resto de scripts.

// ---------------------------------------------------------------
// 1. Hablar con el servidor
// ---------------------------------------------------------------
// Uso:  const respuesta = await pedir("/comidas?fecha=2026-12-01");
//       const respuesta = await pedir("/comidas", "POST", { fecha: ..., tipo: ... });
// Devuelve { ok, estado, datos }:
//   ok     -> true si el servidor respondió con un código 2xx (todo bien)
//   estado -> el código (200, 400, 401...)
//   datos  -> el JSON de la respuesta ya convertido en objeto
async function pedir(url, metodo = "GET", cuerpo = null) {
  const opciones = { method: metodo, headers: {} };

  // Todas las peticiones que cambian datos van con JSON (lo exige la protección CSRF del servidor),
  // aunque no lleven nada: entonces se envía un objeto vacío {}
  if (metodo !== "GET") {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(cuerpo ?? {});
  }

  let respuesta;
  try {
    respuesta = await fetch(url, opciones);
  } catch (error) {
    // Si el servidor está apagado, fetch falla antes de recibir nada
    return { ok: false, estado: 0, datos: { error: "No se puede conectar con MacroDía. ¿Está el servidor encendido?" } };
  }

  // Intenta leer el JSON; si la respuesta no trae JSON, deja un objeto vacío
  let datos = {};
  try {
    datos = await respuesta.json();
  } catch (error) {
    datos = {};
  }

  // 401 = no hay sesión (o ha caducado). Si no estamos ya en el login o el registro, vamos al login
  const paginaDeAcceso = ["/login.html", "/registro.html"].includes(location.pathname);
  if (respuesta.status === 401 && !paginaDeAcceso && url !== "/login") {
    location.href = "/login.html";
  }

  return { ok: respuesta.ok, estado: respuesta.status, datos: datos };
}

// ---------------------------------------------------------------
// 2. Fechas
// ---------------------------------------------------------------
// El servidor guarda las fechas como texto "AAAA-MM-DD".
// Ojo: toISOString() usa la hora de Londres (UTC) y a medianoche daría el día equivocado,
// así que construimos el texto a mano con la fecha local del ordenador.
function fechaATexto(fecha) {
  const anio = fecha.getFullYear();
  const mes = String(fecha.getMonth() + 1).padStart(2, "0");   // los meses empiezan en 0
  const dia = String(fecha.getDate()).padStart(2, "0");
  return `${anio}-${mes}-${dia}`;
}

// "2026-12-01" -> objeto Date (a las 12 del mediodía, para evitar líos con los cambios de hora)
function textoAFecha(texto) {
  const [anio, mes, dia] = texto.split("-").map(Number);
  return new Date(anio, mes - 1, dia, 12);
}

// La fecha de hoy en formato "AAAA-MM-DD"
function hoy() {
  return fechaATexto(new Date());
}

// Suma (o resta, con números negativos) días a una fecha en texto
function sumarDias(texto, dias) {
  const fecha = textoAFecha(texto);
  fecha.setDate(fecha.getDate() + dias);
  return fechaATexto(fecha);
}

// "2026-12-01" -> "Hoy", "Ayer" o "lunes, 30 de noviembre"
function fechaBonita(texto) {
  if (texto === hoy()) return "Hoy";
  if (texto === sumarDias(hoy(), -1)) return "Ayer";
  return textoAFecha(texto).toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long" });
}

// ---------------------------------------------------------------
// 3. Números
// ---------------------------------------------------------------
// 1234.56 -> "1.235" (sin decimales y con el punto de los miles, como en España)
function entero(numero) {
  return Math.round(numero).toLocaleString("es-ES");
}

// 12.345 -> "12,3" (un decimal como mucho)
function decimal(numero) {
  return (Math.round(numero * 10) / 10).toLocaleString("es-ES");
}

// ---------------------------------------------------------------
// 4. Mensajes debajo de los formularios
// ---------------------------------------------------------------
// tipo: "error" (en rojo) u "ok" (en verde). Con texto vacío, el mensaje desaparece
function mostrarMensaje(elemento, texto, tipo = "error") {
  elemento.textContent = texto;   // textContent (y no innerHTML): así nunca se interpreta como HTML
  elemento.classList.remove("mensaje-error", "mensaje-ok");
  if (texto) elemento.classList.add(tipo === "ok" ? "mensaje-ok" : "mensaje-error");
}
