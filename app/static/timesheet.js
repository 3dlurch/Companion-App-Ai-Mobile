/* Timesheet & Swipe Logic */

// --- Global State ---
let currentMonth = new Date().getMonth() + 1; // 1-12
let currentYear = new Date().getFullYear();
let touchStartX = 0;
let touchEndX = 0;
let currentDayIndex = 0; // Index of day in monthlyStats.days list
let monthlyStats = null;

// --- Elements ---
const views = {
    dashboard: document.getElementById('view-dashboard'),
    timesheet: document.getElementById('view-timesheet'),
    data: document.getElementById('view-data')
};
const bottomNav = document.querySelectorAll('.nav-item');
const monthLabel = document.getElementById('monthLabel');
const statsOvertime = document.getElementById('statsOvertime');
const statsTarget = document.getElementById('statsTarget');
const statsActual = document.getElementById('statsActual');
const daySwipeContainer = document.getElementById('daySwipeContainer');

// --- Navigation ---
bottomNav.forEach(item => {
    item.addEventListener('click', () => {
        // Active visual
        bottomNav.forEach(n => n.classList.remove('active'));
        item.classList.add('active');

        // Hide all views
        Object.values(views).forEach(v => v.style.display = 'none');

        // Show target view
        const targetId = 'view-' + item.dataset.target; // Fix: ID convention is view-xyz
        if (views[item.dataset.target]) {
            views[item.dataset.target].style.display = 'block';
        }

        if (item.dataset.target === 'timesheet') {
            loadMonthlyStats(currentYear, currentMonth);
        }
    });
});

// --- API ---
async function loadMonthlyStats(year, month) {
    daySwipeContainer.innerHTML = '<div class="loader">Lade Daten...</div>';

    try {
        const res = await fetch(`/api/time/stats/${year}/${month}`);
        if (!res.ok) throw new Error('Failed to load stats');

        monthlyStats = await res.json();
        renderStatsHeader();

        // Render Days Loop
        renderDayCard(currentDayIndex); // Initially show first day or today

        // Find today index if first load or logic requires it
        // Only jump to today if we haven't navigated
        // Simple Logic: Try to find today in updated list
        const todayStr = new Date().toISOString().split('T')[0];
        const todayIdx = monthlyStats.days.findIndex(d => d.date === todayStr);
        if (todayIdx !== -1) {
            currentDayIndex = todayIdx;
            renderDayCard(currentDayIndex);
        } else {
            // Safe fallback
            if (currentDayIndex >= monthlyStats.days.length) currentDayIndex = 0;
            renderDayCard(currentDayIndex);
        }

    } catch (e) {
        daySwipeContainer.innerHTML = `<p style="color:var(--danger-color)">Fehler: ${e.message}</p>`;
    }
}

// --- Helper: Format Decimal Hours to HH:MM ---
function formatHours(decimal) {
    if (!decimal && decimal !== 0) return "--";
    const sign = decimal < 0 ? "-" : "";
    const abs = Math.abs(decimal);
    const h = Math.floor(abs);
    const m = Math.round((abs - h) * 60);
    // Handle rounding edge case (e.g. 0.999 -> 60 min -> 1h 00)
    if (m === 60) {
        return `${sign}${h + 1}:00h`;
    }
    return `${sign}${h}:${m.toString().padStart(2, '0')}h`;
}

function renderStatsHeader() {
    const monthNames = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
    monthLabel.textContent = `${monthNames[monthlyStats.month - 1]} ${monthlyStats.year}`;

    // Stats Header
    statsActual.textContent = formatHours(monthlyStats.total_actual_hours);
    statsTarget.textContent = "/ " + formatHours(monthlyStats.total_target_hours);

    const ot = monthlyStats.total_overtime; // Backend will deliver Cumulative Balance here!
    statsOvertime.textContent = (ot > 0 ? "+" : "") + formatHours(ot);

    statsOvertime.style.color = (ot >= 0 && ot < 1000) ? "var(--success-color)" : (ot < 0 ? "var(--danger-color)" : "var(--accent-color)");
}

function renderDayCard(index) {
    if (!monthlyStats || !monthlyStats.days[index]) return;
    const day = monthlyStats.days[index];

    // Helper Format Date
    const dateObj = new Date(day.date);
    const dayName = dateObj.toLocaleDateString('de-DE', { weekday: 'long' });
    const dateStr = dateObj.toLocaleDateString('de-DE', { day: '2-digit', month: 'long' });

    let holidayBadge = day.is_holiday ? `<span class="badge badge-holiday">${day.holiday_name}</span>` : '';
    let weekendBadge = (!day.is_holiday && !day.is_workday) ? `<span class="badge badge-weekend">Wochenende</span>` : '';

    // SPLIT DESIGN: Function to create a "Sub Card"

    // 1. WORK CARD
    let workCardHtml = '';

    // Always show Work Card if it's a workday OR if there are entries. 
    // If Weekend and no entries, maybe show just header? 
    // Let's stick to one main container logic but split the visual boxes inside.

    const workEntries = (day.entries && day.entries.length > 0)
        ? day.entries.map(e => renderEntryRow(e)).join('')
        : '<p style="color:var(--text-secondary); font-style:italic; font-size:0.8rem;">Keine Einträge</p>';

    workCardHtml = `
        <div class="day-card" style="margin-bottom: 20px;">
            <div class="day-header">
                <h3>${dayName} <span style="font-size:0.8em; opacity:0.7">Job</span></h3>
                 <div>
                    ${renderDayActions(day)}
                    <!-- <span class="date-sub">${dateStr}</span> -->
                </div>
            </div>
             <div class="day-badges">${holidayBadge} ${weekendBadge}</div>
             
             <!-- Work Stats Single Row -->
             <div class="day-stats-row" style="padding: 8px;">
                 <div class="stat-box"><span class="label">Soll</span><span class="val">${formatHours(day.target_hours)}</span></div>
                 <div class="stat-box"><span class="label">Ist</span><span class="val">${formatHours(day.actual_hours)}</span></div>
                 <div class="stat-box"><span class="label">Konto</span><span class="val" style="color:${day.balance >= 0 ? 'var(--success-color)' : 'var(--danger-color)'}">${formatHours(day.balance)}</span></div>
             </div>

             <div class="entries-list">
                ${workEntries}
             </div>
        </div>
    `;

    // 2. PRIVATE CARD (Only if entries or intentionally viewing private?)
    // User Requirement: "Die Private Arbeit soll 'Täglichezeit' Gesamtzeitalle Privaterarbeit”"
    // Let's always show it below so user can add entries easily.

    const privateEntries = (day.private_entries && day.private_entries.length > 0)
        ? day.private_entries.map(e => renderEntryRow(e)).join('')
        : '<p style="color:var(--text-secondary); font-style:italic; font-size:0.8rem;">Keine Privateinträge</p>';

    const privateCardHtml = `
        <div class="day-card" style="border-left: 4px solid var(--accent-color);">
            <div class="day-header">
                <h3 style="color:var(--accent-color)">Privat</h3>
                <div>
                     <button class="btn-icon-small" onclick="openEditModal(null, '${day.date}', 'PRIVATE')" style="color:var(--text-primary); border:1px solid #334155; border-radius:4px;">
                        <ion-icon name="add-outline"></ion-icon>
                     </button>
                </div>
            </div>
            
            <div class="day-stats-row" style="padding: 8px; background: rgba(6, 182, 212, 0.1);">
                 <div class="stat-box"><span class="label">Heute</span><span class="val" style="color:var(--accent-color)">${formatHours(day.private_hours)}</span></div>
            </div>

            <div class="entries-list">
                ${privateEntries}
            </div>
        </div>
    `;

    // Combine wrapper
    const html = `
        <div id="activeDayWrapper" style="padding-bottom: 20px;">
            <div style="text-align:center; margin-bottom:10px; font-weight:bold; color:var(--text-secondary)">
                ${dateStr} <span style="font-weight:normal; font-size:0.8rem">(${index + 1}/${monthlyStats.days.length})</span>
            </div>
            
            ${workCardHtml}
            ${privateCardHtml}
        </div>
    `;

    daySwipeContainer.innerHTML = html;

    // Add Swipe & Touch Listeners to Wrapper
    const wrapper = document.getElementById('activeDayWrapper');
    wrapper.addEventListener('touchstart', e => { touchStartX = e.changedTouches[0].screenX; });
    wrapper.addEventListener('touchend', e => { touchEndX = e.changedTouches[0].screenX; handleSwipe(); });
}

function renderDayActions(day) {
    // Check if any entries exist
    const hasEntries = (day.entries && day.entries.length > 0) || (day.private_entries && day.private_entries.length > 0);

    // Check if it's a leave day
    const isLeave = day.entries.some(e => ['VACATION', 'SICK', 'GLAZ'].includes(e.project_tag));

    if (isLeave) {
        return `<span style="font-size:0.8rem; font-weight:bold; color:var(--text-secondary); border:1px solid var(--text-secondary); padding:2px 6px; border-radius:4px;">Abwesend</span>`;
    }

    // If empty, show Leave Options + Add
    if (!hasEntries) {
        return `
            <button class="btn-icon-small" onclick="createLeaveEntry('VACATION', '${day.date}')" style="margin-right:4px;" title="Urlaub">☀️</button>
            <button class="btn-icon-small" onclick="createLeaveEntry('SICK', '${day.date}')" style="margin-right:4px;" title="Krank">💊</button>
            <button class="btn-icon-small" onclick="createLeaveEntry('GLAZ', '${day.date}')" style="margin-right:8px;" title="Überstundenfrei">⏳</button>
            <button class="btn-icon-small" onclick="openEditModal(null, '${day.date}', 'WORK')" style="color:var(--text-primary); border:1px solid #334155; border-radius:4px;">
                <ion-icon name="add-outline"></ion-icon>
            </button>
        `;
    }

    // If entries exist but not leave, only show Add
    return `
        <button class="btn-icon-small" onclick="openEditModal(null, '${day.date}', 'WORK')" style="color:var(--text-primary); border:1px solid #334155; border-radius:4px;">
            <ion-icon name="add-outline"></ion-icon>
        </button>
    `;
}

async function createLeaveEntry(type, dateStr) {
    if (!confirm(`Tag als ${type} markieren?`)) return;

    // Default 8h for calc logic to work (start/end required by schema mostly)
    // 09:00 - 17:00
    const payload = {
        start_time: `${dateStr}T09:00:00`,
        end_time: `${dateStr}T17:00:00`,
        description: null, // Backend sets text
        project_tag: type
    };

    try {
        const res = await fetch('/api/time/manual', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || "Fehler");
        }

        loadMonthlyStats(currentYear, currentMonth);
    } catch (e) {
        alert(e.message);
    }
}

function renderEntryRow(e) {
    return `
        <div class="entry-row" onclick="openEditModal(${e.id})">
            <div>
                <span style="display:block; font-weight:bold;">${new Date(e.start_time + "Z").toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' })} 
                - ${e.end_time ? new Date(e.end_time + "Z").toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit' }) : '...'}</span>
                <span style="font-size:0.85rem; color:var(--text-secondary);">${e.description || 'Ohne Text'}</span>
            </div>
            
            <div style="text-align:right">
                <div style="font-weight:bold; margin-bottom:4px;">${e.duration_str || 'läuft'}</div>
                <button class="btn-icon-small delete-btn" onclick="event.stopPropagation(); deleteEntry(${e.id})">
                    <ion-icon name="trash-outline"></ion-icon>
                </button>
            </div>
        </div>
    `;
}

// --- Edit Modal Logic ---
const editModal = document.getElementById('editModal');
let currentEditingId = null;
let currentEditingDate = null; // For new entries

window.openEditModal = async function (id, dateStr) {
    editModal.style.display = 'flex';
    currentEditingId = id;
    currentEditingDate = dateStr;

    if (id) {
        // Edit existing: Fetch details via API or find in local stats?
        // Finding in local stats is faster but we don't have full ISO strings easily available for input
        // Let's assume we find it in monthlyStats
        let entry = null;
        for (let d of monthlyStats.days) {
            entry = d.entries.find(x => x.id === id) || d.private_entries.find(x => x.id === id);
            if (entry) break;
        }

        if (entry) {
            document.getElementById('editDesc').value = entry.description || "";
            // We need proper Tag detection. Simple hack: check which list it was in? 
            // Better: Backend sends project_tag in TimeEntryRead. We should add project_tag to TimeEntryRead schema.
            // Assuming we added it implicitly or it's available. 
            // Wait, schema update didn't include project_tag in TimeEntryRead explicitly? 
            // Check schemas.py. Need to verify. TimeEntryRead only had id, times, desc.
            // -> We might need to fetch the single entry to get the tag!
            // OR simply infer: if it was in private_entries list -> PRIVATE.
            // Let's infer for now.

            // To fill date inputs we need ISO slice. Problem: input is local.
            // entry.start_time is UTC string e.g. "2026-02-04T07:00:00"
            // We need to convert this to local ISO string for datetime-local input
            const startD = new Date(entry.start_time + "Z");
            startD.setMinutes(startD.getMinutes() - startD.getTimezoneOffset());
            document.getElementById('editStart').value = startD.toISOString().slice(0, 16);

            if (entry.end_time) {
                const endD = new Date(entry.end_time + "Z");
                endD.setMinutes(endD.getMinutes() - endD.getTimezoneOffset());
                document.getElementById('editEnd').value = endD.toISOString().slice(0, 16);
            } else {
                document.getElementById('editEnd').value = "";
            }

            // Infer type
            // Actually tricky to know if we don't scan...
            // Let's reset type selector based on context
            let isPrivate = false;
            monthlyStats.days.forEach(d => {
                if (d.private_entries.find(x => x.id === id)) isPrivate = true;
            });
            document.getElementById('editType').value = isPrivate ? "PRIVATE" : "";
        }
    } else {
        // New Entry
        document.getElementById('editDesc').value = "";
        document.getElementById('editType').value = "";
        // Pre-fill date with clicked day + 09:00 - 17:00
        const dateBase = dateStr;
        document.getElementById('editStart').value = `${dateBase}T09:00`;
        document.getElementById('editEnd').value = `${dateBase}T17:00`;
    }
}

// Auto-Switch Logic: Text Input -> Private
document.getElementById('editDesc').addEventListener('input', (e) => {
    const val = e.target.value;
    const typeSelect = document.getElementById('editType');
    if (val && val !== "Arbeitszeit" && val.length > 2) {
        typeSelect.value = "PRIVATE";
    } else if (!val || val === "Arbeitszeit") {
        // Optional: switch back? Maybe better not to force switch back
        // typeSelect.value = ""; 
    }
});

document.getElementById('closeModalBtn').addEventListener('click', () => {
    editModal.style.display = 'none';
});

document.getElementById('saveEntryBtn').addEventListener('click', async () => {
    const start = document.getElementById('editStart').value;
    const end = document.getElementById('editEnd').value;
    const desc = document.getElementById('editDesc').value;
    const type = document.getElementById('editType').value;

    if (!start) return alert("Startzeit erforderlich");

    const payload = {
        start_time: new Date(start).toISOString(),
        end_time: end ? new Date(end).toISOString() : null,
        description: desc,
        project_tag: type || null
    };

    try {
        if (currentEditingId) {
            // Update
            await fetch(`/api/time/${currentEditingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        } else {
            // Create New
            // Need to map structure to TimeEntry (SQLModel) expected by manual endpoint
            // Endpoint expects TimeEntry. 
            // We should match schemas. 
            await fetch('/api/time/manual', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        }
        editModal.style.display = 'none';
        loadMonthlyStats(currentYear, currentMonth); // Reload UI
    } catch (e) { console.error(e); alert("Fehler beim Speichern"); }
});

function handleSwipe() {
    const threshold = 50;
    if (touchEndX < touchStartX - threshold) {
        // Swipe Left -> Next Day
        if (currentDayIndex < monthlyStats.days.length - 1) {
            currentDayIndex++;
            renderDayCard(currentDayIndex);
        }
    }

    if (touchEndX > touchStartX + threshold) {
        // Swipe Right -> Prev Day
        if (currentDayIndex > 0) {
            currentDayIndex--;
            renderDayCard(currentDayIndex);
        }
    }
}

async function deleteEntry(id) {
    if (!confirm("Eintrag löschen?")) return;
    try {
        await fetch(`/api/time/${id}`, { method: 'DELETE' });
        // Reload Stats
        loadMonthlyStats(currentYear, currentMonth);
    } catch (e) { console.error(e); }
}

// Month Navigation
document.getElementById('prevMonthBtn').addEventListener('click', () => {
    if (currentMonth === 1) { currentMonth = 12; currentYear--; } else { currentMonth--; }
    loadMonthlyStats(currentYear, currentMonth);
});

document.getElementById('nextMonthBtn').addEventListener('click', () => {
    if (currentMonth === 12) { currentMonth = 1; currentYear++; } else { currentMonth++; }
    loadMonthlyStats(currentYear, currentMonth);
});
