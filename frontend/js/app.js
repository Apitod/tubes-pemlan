// Navigasi mobile + konfirmasi hapus untuk JelajahNusantara
(function () {
  var sidebar = document.getElementById("sidebar");
  var toggle = document.getElementById("nav-toggle");
  var scrim = document.getElementById("scrim");
  if (!sidebar || !toggle) return;

  function setOpen(open) {
    sidebar.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  }
  toggle.addEventListener("click", function () {
    setOpen(!sidebar.classList.contains("open"));
  });
  if (scrim) scrim.addEventListener("click", function () { setOpen(false); });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") setOpen(false);
  });
})();

function confirmDelete() {
  return confirm("Yakin ingin menghapus data ini?");
}
