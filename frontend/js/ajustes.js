// ajustes.js
// - Tus datos: al guardarlos se recalculan los objetivos  -> POST /objetivos
// - Objetivos diarios escritos a mano                      -> POST /objetivos/manual
// - Cuenta: cambiar contraseña (próximamente por email), privacidad y cerrar sesión

const DATOS = ["peso", "altura", "edad", "sexo", "actividad", "objetivo"];
const MACROS = ["calorias", "proteinas", "carbohidratos", "grasas"];

// Rellena los formularios con lo que hay guardado
function rellenar(usuario) {
  for (const dato of DATOS) {
    if (usuario[dato] !== null) document.getElementById(dato).value = usuario[dato];
  }
  for (const macro of MACROS) {
    document.getElementById(macro).value = usuario["objetivo_" + macro];
  }
  document.getElementById("cuenta-usuario").textContent = usuario.nombre_usuario;
  document.getElementById("cuenta-email").textContent = usuario.email;
}

// Lee un número de un campo (acepta la coma española)
function leerNumero(id) {
  const campo = document.getElementById(id);
  return campo.value === "" ? null : Number(campo.value.replace(",", "."));
}

// ---------- Tus datos -> recalcular ----------
document.getElementById("guardar-datos").addEventListener("click", async () => {
  const mensaje = document.getElementById("mensaje-datos");
  const datos = {
    peso: leerNumero("peso"),
    altura: leerNumero("altura"),
    edad: leerNumero("edad"),
    sexo: document.getElementById("sexo").value,
    actividad: document.getElementById("actividad").value,
    objetivo: document.getElementById("objetivo").value
  };
  if (datos.peso === null || datos.altura === null || datos.edad === null) {
    mostrarMensaje(mensaje, "Rellena tu peso, tu altura y tu edad.");
    return;
  }

  const respuesta = await pedir("/objetivos", "POST", datos);
  if (!respuesta.ok) {
    mostrarMensaje(mensaje, respuesta.datos.error || "No se han podido guardar tus datos.");
    return;
  }

  // Pone los objetivos nuevos en el formulario de abajo
  const objetivos = respuesta.datos.objetivos;
  for (const macro of MACROS) document.getElementById(macro).value = objetivos[macro];
  mostrarMensaje(mensaje, `Objetivos recalculados: ${entero(objetivos.calorias)} kcal al día.`, "ok");
});

// ---------- Objetivos a mano ----------
document.getElementById("guardar-objetivos").addEventListener("click", async () => {
  const mensaje = document.getElementById("mensaje-objetivos");
  const objetivos = {};
  for (const macro of MACROS) {
    const valor = leerNumero(macro);
    if (valor === null || !Number.isInteger(valor)) {
      mostrarMensaje(mensaje, "Escribe números enteros en los cuatro objetivos.");
      return;
    }
    objetivos[macro] = valor;
  }

  const respuesta = await pedir("/objetivos/manual", "POST", objetivos);
  if (!respuesta.ok) {
    mostrarMensaje(mensaje, respuesta.datos.error || "No se han podido guardar los objetivos.");
    return;
  }
  mostrarMensaje(mensaje, "Objetivos guardados.", "ok");
});

// ---------- Cuenta ----------
// Cambiar contraseña: el envío del email se añadirá cuando esté lista la cuenta de correo
document.getElementById("cambiar-contrasena").addEventListener("click", () => {
  document.getElementById("aviso-contrasena").textContent =
    "Esta opción estará disponible muy pronto: te llegará un email para cambiarla.";
});

document.getElementById("salir").addEventListener("click", async () => {
  await pedir("/logout", "POST");
  location.href = "/login.html";
});

usuarioListo.then((usuario) => { if (usuario) rellenar(usuario); });
