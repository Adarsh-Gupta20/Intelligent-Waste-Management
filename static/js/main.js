document.addEventListener("DOMContentLoaded", function () {
  // Confirmation dialogs for destructive or state-changing actions
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var message = form.getAttribute("data-confirm") || "Are you sure you want to proceed?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // Render Chart.js canvases configured via data attributes
  if (typeof Chart !== "undefined") {
    document.querySelectorAll("canvas[data-chart-config]").forEach(function (canvas) {
      try {
        var config = JSON.parse(canvas.getAttribute("data-chart-config"));
        new Chart(canvas.getContext("2d"), config);
      } catch (err) {
        console.error("Failed to render chart:", err);
      }
    });
  }
});
