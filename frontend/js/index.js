// index.js
// Lo primero que se abre. Mira si hay sesión y lleva a la página que toca:
//   - sin sesión              -> login (lo hace pedir() al recibir un 401)
//   - sin hacer el cuestionario -> cuestionario
//   - con todo hecho          -> inicio

async function decidir() {
  const respuesta = await pedir("/usuario");
  if (!respuesta.ok) {
    // Si el error no es de sesión (por ejemplo, el servidor está apagado), también al login
    if (respuesta.estado !== 401) location.href = "/login.html";
    return;
  }
  location.href = respuesta.datos.cuestionario_hecho ? "/inicio.html" : "/cuestionario.html";
}

decidir();
