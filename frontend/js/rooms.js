let selectedRoom = null;
let selectedSlot = null;

async function loadRooms() {
  const container = document.getElementById("rooms-grid");
  container.innerHTML = '<div class="col-12 text-muted">Se încarcă sălile disponibile...</div>';

  try {
    const data = await apiRequest("/rooms");
    if (!data.rooms.length) {
      container.innerHTML = '<div class="col-12 text-muted">Nu există săli active momentan.</div>';
      return;
    }

    container.innerHTML = data.rooms.map((room) => `
      <div class="col-md-6 col-lg-4">
        <div class="bms-card p-4 h-100 d-flex flex-column justify-content-between">
          <div>
            <div class="text-muted small mb-1">${room.location} · ${room.capacity} locuri</div>
            <h5 class="fw-semibold mb-2">${room.name}</h5>
            <p class="text-secondary small mb-3">${room.description || "Fără descriere suplimentară."}</p>
          </div>
          <div class="d-flex align-items-center justify-content-between pt-3 border-top">
            <span class="fw-semibold">${room.price_per_hour} RON/oră</span>
            <button class="btn btn-primary btn-sm" onclick='openBooking(${JSON.stringify(room)})'>
              Verifică orele
            </button>
          </div>
        </div>
      </div>
    `).join("");
  } catch (err) {
    container.innerHTML = `<div class="col-12"><div class="alert alert-danger">Nu s-au putut încărca sălile: ${err.message}</div></div>`;
  }
}

function openBooking(room) {
  selectedRoom = room;
  selectedSlot = null;
  document.getElementById("booking-panel").classList.remove("d-none");
  document.getElementById("selected-room-title").textContent = room.name;
  document.getElementById("selected-room-meta").textContent =
    `${room.location} · ${room.capacity} locuri · ${room.price_per_hour} RON/oră`;
  const dateInput = document.getElementById("booking-date");
  if (!dateInput.value) dateInput.value = formatDateInput();
  loadAvailability();
  document.getElementById("booking-panel").scrollIntoView({ behavior: "smooth" });
}

async function loadAvailability() {
  if (!selectedRoom) return;
  const date = document.getElementById("booking-date").value;
  const slotsContainer = document.getElementById("slots-grid");
  selectedSlot = null;
  document.getElementById("confirm-btn").disabled = true;
  slotsContainer.innerHTML = '<div class="text-muted small">Se verifică disponibilitatea...</div>';

  try {
    const data = await apiRequest(`/availability?room_id=${selectedRoom.id}&date=${date}`);
    slotsContainer.innerHTML = data.slots.map((slot) => `
      <div class="col-6 col-sm-4 col-md-3">
        <button
          type="button"
          class="slot-btn w-100"
          ${slot.available ? "" : "disabled"}
          onclick="selectSlot(this, '${slot.start_time}', '${slot.end_time}')"
        >
          ${slot.start_time} – ${slot.end_time}
          <div class="small ${slot.available ? "text-success" : "text-muted"}">
            ${slot.available ? "Liber" : "Rezervat"}
          </div>
        </button>
      </div>
    `).join("");
  } catch (err) {
    slotsContainer.innerHTML = `<div class="alert alert-danger">${err.message}</div>`;
  }
}

function selectSlot(button, startTime, endTime) {
  document.querySelectorAll(".slot-btn").forEach((b) => b.classList.remove("selected"));
  button.classList.add("selected");
  selectedSlot = { start_time: startTime, end_time: endTime };
  document.getElementById("confirm-btn").disabled = false;
}

async function submitReservation(event) {
  event.preventDefault();
  if (!selectedRoom || !selectedSlot) return;

  const userName = document.getElementById("user-name").value.trim();
  const userEmail = document.getElementById("user-email").value.trim();
  const date = document.getElementById("booking-date").value;

  try {
    const created = await apiRequest("/reservations", {
      method: "POST",
      body: JSON.stringify({
        room_id: selectedRoom.id,
        date,
        start_time: selectedSlot.start_time,
        user_name: userName,
        user_email: userEmail,
      }),
    });
    localStorage.setItem("bms_last_email", userEmail);
    showAlert(
      "booking-alert",
      `Rezervare confirmată (#${created.id.slice(-6)}): <strong>${created.room_name}</strong> pe ${created.date}, ${created.start_time}–${created.end_time}.`,
      "success"
    );
    await loadAvailability();
  } catch (err) {
    const type = err.status === 409 ? "warning" : "danger";
    showAlert("booking-alert", err.message, type);
    await loadAvailability();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadRooms();
  const lastEmail = localStorage.getItem("bms_last_email");
  if (lastEmail) {
    const input = document.getElementById("user-email");
    if (input) input.value = lastEmail;
  }
  const dateInput = document.getElementById("booking-date");
  if (dateInput) dateInput.addEventListener("change", loadAvailability);
  const form = document.getElementById("booking-form");
  if (form) form.addEventListener("submit", submitReservation);
});
