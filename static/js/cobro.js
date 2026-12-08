(function () {
  var form = document.getElementById('form-cobro');
  if (!form) return;

  var total = parseFloat(form.dataset.total) || 0;
  var monto = document.getElementById('id_monto');
  var cambio = document.getElementById('cambio');
  var aviso = document.getElementById('aviso-monto');

  function actualizar() {
    var recibido = parseFloat(monto.value);
    if (isNaN(recibido)) {
      cambio.textContent = '$0.00';
      aviso.hidden = true;
      return;
    }
    var diferencia = recibido - total;
    if (diferencia < 0) {
      cambio.textContent = '$0.00';
      aviso.hidden = false;
    } else {
      cambio.textContent = '$' + diferencia.toFixed(2);
      aviso.hidden = true;
    }
  }

  monto.addEventListener('input', actualizar);
})();