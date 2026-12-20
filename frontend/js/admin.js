function getToken() {
  const val = document.getElementById("admin-token").value.trim();
  if (val) localStorage.setItem("bms_admin_token", val);
  return val || localStorage.getItem("bms_admin_token") || "demo-admin-token";
}

async function loadAdminDashboard() {
  const headers = getAdminHeaders(getToken());
  try {
    const [stats, roomsRes, bookingsRes] = await Promise.all([
      apiRequest("/admin/stats", { headers }),
      apiRequest("/rooms?include_inactive=true"),
      apiRequest("/reservations"),
    ]);

    document.getElementById("stat-rooms").textContent = `${stats.rooms.active} / ${stats.rooms.total}`;
    document.getElementById("stat-confirmed").textContent = stats.reservations.confirmed;
    document.getElementById("stat-cancelled").textContent = stats.reservations.cancelled;
    document.getElementById("stat-fault").textContent = stats.fault_injection.enabled
      ? `Activ (${stats.fault_injection.delay_seconds}s)`
      : "Oprit";

    document.getElementById("admin-rooms-body").innerHTML = roomsRes.rooms.map((r) => `
      <tr>
        <td class="fw-medium">${r.name}</td>
        <td>${r.location}</td>
        <td class="text-end">${r.capacity}</td>
        <td class="text-end">${r.price_per_hour} RON</td>
        <td>${r.is_active ? "Activă" : "Inactivă"}</td>
        <td class="text-end">
          ${r.is_active
            ? `<button class="btn btn-outline-danger btn-sm" onclick="deactivateRoom('${r.id}')">Dezactivează</button>`
            : '<span class="text-muted small">Inactivă</span>'}
        </td>
      </tr>
    `).join("");

    document.getElementById("admin-reservations-body").innerHTML = bookingsRes.reservations.map((b) => `
      <tr>
        <td>${b.room_name}</td>
        <td>${b.user_email}</td>
        <td class="font-monospace">${b.date} ${b.start_time}</td>
        <td>
          <select class="form-select form-select-sm" onchange="updateStatus('${b.id}', this.value)">
            <option value="confirmed" ${b.status === "confirmed" ? "selected" : ""}>confirmed</option>
            <option value="completed" ${b.status === "completed" ? "selected" : ""}>completed</option>
            <option value="cancelled" ${b.status === "cancelled" ? "selected" : ""}>cancelled</option>
          </select>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    showAlert("admin-alert", err.message, "danger");
  }
}

async function addRoom(event) {
  event.preventDefault();
  const payload = {
    name: document.getElementById("room-name").value.trim(),
    location: document.getElementById("room-location").value.trim(),
    capacity: Number(document.getElementById("room-capacity").value),
    price_per_hour: Number(document.getElementById("room-price").value),
    description: document.getElementById("room-desc").value.trim(),
  };
  try {
    await apiRequest("/rooms", {
      method: "POST",
      headers: getAdminHeaders(getToken()),
      body: JSON.stringify(payload),
    });
    event.target.reset();
    showAlert("admin-alert", "Sala a fost adăugată.", "success");
    loadAdminDashboard();
  } catch (err) {
    showAlert("admin-alert", err.message, "danger");
  }
}

async function deactivateRoom(id) {
  try {
    await apiRequest(`/rooms/${id}`, {
      method: "DELETE",
      headers: getAdminHeaders(getToken()),
    });
    showAlert("admin-alert", "Sala a fost dezactivată.", "success");
    loadAdminDashboard();
  } catch (err) {
    showAlert("admin-alert", err.message, "danger");
  }
}

async function updateStatus(id, status) {
  try {
    await apiRequest(`/admin/reservations/${id}/status`, {
      method: "PATCH",
      headers: getAdminHeaders(getToken()),
      body: JSON.stringify({ status }),
    });
    showAlert("admin-alert", "Statusul rezervării a fost actualizat.", "success");
    loadAdminDashboard();
  } catch (err) {
    showAlert("admin-alert", err.message, "danger");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("admin-token").value = localStorage.getItem("bms_admin_token") || "demo-admin-token";
  document.getElementById("load-admin-btn").addEventListener("click", loadAdminDashboard);
  document.getElementById("add-room-form").addEventListener("submit", addRoom);
  loadAdminDashboard();
});
