
try {
  var box = document.getElementById("view-detail");
  if (location.hash === "#detailed") box.checked = true;
  box.addEventListener("change", function () {
    history.replaceState(null, "", box.checked ? "#detailed" : location.pathname + location.search);
  });
} catch (e) {}
