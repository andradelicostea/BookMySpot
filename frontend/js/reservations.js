async function loadReservations(event) {
  if (event) event.preventDefault();
  const email = document.getElementById("filter-email").value.trim();
  const tbody = document.getElementById("reservations-body");
  tbody.innerHTML = '<tr><td colspan="6" class="text-muted">Se încarcă...</td></tr>';

  try {
    const query = email ? `?email=${encodeURIComponent(email)}` : "";
    const data = await apiRequest(`/reservations${query}`);
    if (!data.reservations.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-muted">Nu există rezervări pentru filtrul selectat.</td></tr>';
      return;
    }

    tbody.innerHTML = data.reservations.map((r) => `
      <tr>
        <td class="fw-medium">${r.room_name}</td>
        <td>${r.user_email}</td>
        <td class="font-monospace">${r.date}</td>
        <td class="font-monospace">${r.start_time} – ${r.end_time}</td>
        <td>${r.status === "confirmed" ? "Confirmată" : r.status === "cancelled" ? "Anulată" : "Finalizată"}</td>
        <td class="text-end">
          ${r.status === "confirmed"
            ? `<button class="btn btn-outline-danger btn-sm" onclick="cancelBooking('${r.id}')">Anulează</button>`
            : '<span class="text-muted small">—</span>'}
        </td>
      </tr>
    `).join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="text-danger">${err.message}</td></tr>`;
  }
}

async function cancelBooking(id) {
  try {
    await apiRequest(`/reservations/${id}/cancel`, { method: "PATCH" });
    showAlert("reservations-alert", "Rezervarea a fost anulată.", "success");
    loadReservations();
  } catch (err) {
    showAlert("reservations-alert", err.message, "danger");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const emailInput = document.getElementById("filter-email");
  const lastEmail = localStorage.getItem("bms_last_email");
  if (lastEmail && emailInput) emailInput.value = lastEmail;
  document.getElementById("filter-form").addEventListener("submit", loadReservations);
  loadReservations();
});
