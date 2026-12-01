// registro.js
// Crea la cuenta con POST /registro y, si sale bien, inicia sesión directamente
// y lleva al cuestionario, para no tener que escribir otra vez el usuario y la contraseña.

const formulario = document.getElementById("formulario");
const mensaje = document.getElementById("mensaje");
const boton = document.getElementById("boton");

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const email = document.getElementById("email").value.trim();
  const usuario = document.getElementById("usuario").value.trim();
  const contrasena = document.getElementById("contrasena").value;
  const repetir = document.getElementById("repetir").value;

  // Comprobaciones rápidas antes de molestar al servidor (el servidor las vuelve a hacer)
  if (!email || !usuario || !contrasena) {
    mostrarMensaje(mensaje, "Rellena todos los campos.");
    return;
  }
  if (contrasena.length < 8) {
    mostrarMensaje(mensaje, "La contraseña debe tener al menos 8 caracteres.");
    return;
  }
  if (contrasena !== repetir) {
    mostrarMensaje(mensaje, "Las dos contraseñas no coinciden.");
    return;
  }

  boton.disabled = true;
  const respuesta = await pedir("/registro", "POST", { email: email, usuario: usuario, contrasena: contrasena });

  if (!respuesta.ok) {
    boton.disabled = false;
    // El servidor explica qué ha fallado (email no válido, usuario repetido...)
    const errores = {
      409: "Ya hay una cuenta con ese usuario o ese email.",
      429: "Demasiados intentos. Prueba otra vez dentro de un rato."
    };
    mostrarMensaje(mensaje, errores[respuesta.estado] || respuesta.datos.error || "No se ha podido crear la cuenta.");
    return;
  }

  // Cuenta creada: inicia sesión y al cuestionario
  await pedir("/login", "POST", { usuario: usuario, contrasena: contrasena });
  location.href = "/cuestionario.html";
});
