// privacidad.js
// El enlace "Volver" lleva a la página de la que vienes (por ejemplo, Ajustes o Crear cuenta).
// Si se abrió directamente, va a index.html, que decide adónde ir.

document.getElementById("volver").addEventListener("click", (evento) => {
  if (history.length > 1) {
    evento.preventDefault();
    history.back();
  }
});
