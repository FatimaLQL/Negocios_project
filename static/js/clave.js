document.querySelectorAll('.ojo').forEach(function (boton) {
  boton.addEventListener('click', function () {
    var campo = boton.previousElementSibling;
    var visible = campo.type === 'text';
    campo.type = visible ? 'password' : 'text';
    boton.textContent = visible ? '👁️' : '👁️‍🗨️';
  });
});