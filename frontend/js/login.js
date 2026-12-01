// login.js
// Envía el usuario y la contraseña a POST /login. Si son correctos, va a index.html,
// que decide si toca el cuestionario o el inicio.

const formulario = document.getElementById("formulario");
const mensaje = document.getElementById("mensaje");
const boton = document.getElementById("boton");

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();    // que el navegador no recargue la página
  const usuario = document.getElementById("usuario").value.trim();
  const contrasena = document.getElementById("contrasena").value;

  if (!usuario || !contrasena) {
    mostrarMensaje(mensaje, "Escribe tu usuario y tu contraseña.");
    return;
  }

  // Desactiva el botón mientras espera, para no enviarlo dos veces
  boton.disabled = true;
  const respuesta = await pedir("/login", "POST", { usuario: usuario, contrasena: contrasena });
  boton.disabled = false;

  if (respuesta.ok) {
    location.href = "/index.html";
  } else if (respuesta.estado === 401) {
    mostrarMensaje(mensaje, "El usuario o la contraseña no son correctos.");
  } else {
    mostrarMensaje(mensaje, respuesta.datos.error || "No se ha podido iniciar sesión.");
  }
});

// "¿Has olvidado tu contraseña?": de momento solo avisa (el email se añadirá más adelante)
document.getElementById("olvide").addEventListener("click", () => {
  document.getElementById("aviso-olvide").classList.remove("oculto");
});
