(function () {
    const DB_NAME = 'usps_attendance_db';
    const DB_VERSION = 1;
    const ROSTER_STORE = 'rosters';
    const PENDING_STORE = 'pending_sync';

    function openDB() {
        return new Promise((resolve, reject) => {
            const req = indexedDB.open(DB_NAME, DB_VERSION);
            req.onupgradeneeded = (e) => {
                const db = e.target.result;
                if (!db.objectStoreNames.contains(ROSTER_STORE)) {
                    db.createObjectStore(ROSTER_STORE, { keyPath: 'class_id' });
                }
                if (!db.objectStoreNames.contains(PENDING_STORE)) {
                    db.createObjectStore(PENDING_STORE, { keyPath: 'key' });
                }
            };
            req.onsuccess = () => resolve(req.result);
            req.onerror = () => reject(req.error);
        });
    }

    async function saveRoster(roster) {
        if (!roster || !roster.class_id) return;
        const db = await openDB();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(ROSTER_STORE, 'readwrite');
            tx.objectStore(ROSTER_STORE).put(roster);
            tx.oncomplete = () => resolve();
            tx.onerror = () => reject(tx.error);
        });
    }

    async function getRoster(classId) {
        const db = await openDB();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(ROSTER_STORE, 'readonly');
            const req = tx.objectStore(ROSTER_STORE).get(Number(classId));
            req.onsuccess = () => resolve(req.result || null);
            req.onerror = () => reject(req.error);
        });
    }

    async function savePending(item) {
        const db = await openDB();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(PENDING_STORE, 'readwrite');
            tx.objectStore(PENDING_STORE).put(item);
            tx.oncomplete = () => resolve();
            tx.onerror = () => reject(tx.error);
        });
    }

    async function getAllPending() {
        const db = await openDB();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(PENDING_STORE, 'readonly');
            const req = tx.objectStore(PENDING_STORE).getAll();
            req.onsuccess = () => resolve(req.result || []);
            req.onerror = () => reject(req.error);
        });
    }

    async function deletePending(key) {
        const db = await openDB();
        return new Promise((resolve, reject) => {
            const tx = db.transaction(PENDING_STORE, 'readwrite');
            tx.objectStore(PENDING_STORE).delete(key);
            tx.oncomplete = () => resolve();
            tx.onerror = () => reject(tx.error);
        });
    }

    function getCsrfToken() {
        const el = document.querySelector('input[name="csrfmiddlewaretoken"]');
        return el ? el.value : '';
    }

    window.USPSOfflineAttendance = {
        init: async function (config) {
            const offlineBanner = document.getElementById('offline-banner');
            const pendingCountEl = document.getElementById('pending-sync-count');
            const syncBtn = document.getElementById('sync-now-btn');
            const syncFeedback = document.getElementById('sync-feedback');
            const conflictBox = document.getElementById('conflict-box');
            const form = document.getElementById('attendance-form');
            const classSelect = document.getElementById('class_id');
            const dateInput = document.getElementById('date');

            if (config.roster && config.roster.class_id) {
                try {
                    await saveRoster(config.roster);
                } catch (err) {
                    console.warn('Could not cache roster:', err);
                }
            }

            function updateNetworkUI() {
                if (!offlineBanner) return;
                if (navigator.onLine) {
                    offlineBanner.classList.add('d-none');
                } else {
                    offlineBanner.classList.remove('d-none');
                }
            }

            async function refreshPendingUI() {
                const pending = await getAllPending();
                if (pendingCountEl) {
                    pendingCountEl.textContent = String(pending.length);
                }
                if (syncBtn) {
                    syncBtn.disabled = pending.length === 0;
                }
            }

            function updateLiveSummary() {
                const p = document.querySelectorAll('input.status-present:checked').length;
                const a = document.querySelectorAll('input.status-absent:checked').length;
                const l = document.querySelectorAll('input.status-leave:checked').length;
                const pEl = document.getElementById('summary-present');
                const aEl = document.getElementById('summary-absent');
                const lEl = document.getElementById('summary-leave');
                if (pEl) pEl.textContent = String(p);
                if (aEl) aEl.textContent = String(a);
                if (lEl) lEl.textContent = String(l);
            }

            function showFeedback(type, msg) {
                if (!syncFeedback) return;
                syncFeedback.className = 'alert alert-' + type + ' mt-3 mb-0';
                syncFeedback.textContent = msg;
                syncFeedback.classList.remove('d-none');
            }

            function renderConflicts(pendingItem, data) {
                if (!conflictBox) return;
                const rows = (data.conflicts || [])
                    .map(c => `<li><strong>${c.student_name}</strong>: Server has <code>${c.existing_status}</code> (by ${c.existing_by}), Offline has <code>${c.incoming_status}</code></li>`)
                    .join('');

                const resolveBtnHtml = config.canResolveConflicts
                    ? `<button type="button" class="btn btn-sm btn-danger me-2" id="force-resolve-btn">Overwrite Server with Offline</button>`
                    : `<span class="text-danger small fw-semibold me-2">Ask Principal or Office Staff to resolve this conflict.</span>`;

                conflictBox.innerHTML = `
                    <div class="alert alert-warning border-warning mt-3 mb-0">
                        <h6 class="fw-bold mb-2"><i class="bi bi-exclamation-triangle-fill me-1"></i>Attendance Conflict Detected (${pendingItem.date})</h6>
                        <ul class="small mb-3">${rows}</ul>
                        <div class="d-flex flex-wrap gap-2 align-items-center">
                            ${resolveBtnHtml}
                            <button type="button" class="btn btn-sm btn-outline-secondary" id="discard-pending-btn">Keep Server &amp; Discard Offline</button>
                        </div>
                    </div>
                `;
                conflictBox.classList.remove('d-none');

                const discardBtn = document.getElementById('discard-pending-btn');
                if (discardBtn) {
                    discardBtn.addEventListener('click', async () => {
                        await deletePending(pendingItem.key);
                        conflictBox.classList.add('d-none');
                        await refreshPendingUI();
                        showFeedback('info', 'Kept existing server attendance and discarded conflicting offline batch.');
                    });
                }

                const forceBtn = document.getElementById('force-resolve-btn');
                if (forceBtn) {
                    forceBtn.addEventListener('click', async () => {
                        await syncOne(pendingItem, true);
                    });
                }
            }

            async function syncOne(item, forceOverwrite = false) {
                const resp = await fetch(config.syncUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken(),
                    },
                    body: JSON.stringify({
                        class_id: item.class_id,
                        date: item.date,
                        records: item.records,
                        force_overwrite: forceOverwrite,
                    }),
                });
                const data = await resp.json();
                if (resp.ok && data.status === 'ok') {
                    await deletePending(item.key);
                    if (conflictBox) conflictBox.classList.add('d-none');
                    await refreshPendingUI();
                    showFeedback('success', `Synced ${data.saved} attendance record(s) for ${item.date}.`);
                    return true;
                }
                if (resp.status === 409 && data.status === 'conflict') {
                    renderConflicts(item, data);
                    return false;
                }
                showFeedback('danger', data.message || 'Sync failed.');
                return false;
            }

            async function syncAllPending() {
                if (!navigator.onLine) {
                    showFeedback('warning', 'You are currently offline. Attendance will sync automatically when connected.');
                    return;
                }
                const pending = await getAllPending();
                for (const item of pending) {
                    try {
                        await syncOne(item, false);
                    } catch (err) {
                        showFeedback('danger', 'Network error while syncing. Will retry when online.');
                        break;
                    }
                }
            }

            if (form) {
                form.addEventListener('change', updateLiveSummary);
                form.addEventListener('submit', async (e) => {
                    if (navigator.onLine) {
                        return; // Normal online POST submission
                    }
                    e.preventDefault();
                    const classId = Number(form.querySelector('input[name="class_id"]').value);
                    const targetDate = form.querySelector('input[name="date"]').value;
                    const records = [];
                    form.querySelectorAll('tr[data-student-id]').forEach((tr) => {
                        const sid = Number(tr.getAttribute('data-student-id'));
                        const checked = tr.querySelector('input[type="radio"]:checked');
                        const remarksEl = tr.querySelector('input[type="text"]');
                        records.push({
                            student_id: sid,
                            status: checked ? checked.value : 'P',
                            remarks: remarksEl ? remarksEl.value.trim() : '',
                        });
                    });
                    await savePending({
                        key: `${classId}_${targetDate}`,
                        class_id: classId,
                        date: targetDate,
                        records: records,
                        saved_at: new Date().toISOString(),
                    });
                    await refreshPendingUI();
                    showFeedback('warning', `Saved offline for ${targetDate}. Pending sync will upload automatically when online.`);
                });
            }

            if (classSelect) {
                classSelect.addEventListener('change', async (e) => {
                    if (navigator.onLine) {
                        classSelect.form.submit();
                        return;
                    }
                    const cached = await getRoster(classSelect.value);
                    if (!cached) {
                        showFeedback('warning', 'This class roster has not been cached for offline use yet.');
                        return;
                    }
                    const tbody = document.getElementById('attendance-tbody');
                    if (tbody && cached.students) {
                        tbody.innerHTML = cached.students.map((s) => `
                            <tr data-student-id="${s.id}">
                                <td class="fw-bold text-primary">#${s.roll_number}</td>
                                <td>
                                    <div class="fw-semibold">${s.full_name}</div>
                                    <small class="text-muted">${s.admission_number}</small>
                                </td>
                                <td>
                                    <div class="btn-group" role="group">
                                        <input type="radio" class="btn-check status-present" name="status_${s.id}" id="p_${s.id}" value="P" ${s.status === 'P' ? 'checked' : ''}>
                                        <label class="btn btn-outline-success fw-semibold" for="p_${s.id}">Present</label>
                                        <input type="radio" class="btn-check status-absent" name="status_${s.id}" id="a_${s.id}" value="A" ${s.status === 'A' ? 'checked' : ''}>
                                        <label class="btn btn-outline-danger fw-semibold" for="a_${s.id}">Absent</label>
                                        <input type="radio" class="btn-check status-leave" name="status_${s.id}" id="l_${s.id}" value="L" ${s.status === 'L' ? 'checked' : ''}>
                                        <label class="btn btn-outline-warning fw-semibold" for="l_${s.id}">Leave</label>
                                    </div>
                                </td>
                                <td><input type="text" name="remarks_${s.id}" value="${s.remarks || ''}" class="form-control"></td>
                            </tr>
                        `).join('');
                        form.querySelector('input[name="class_id"]').value = String(cached.class_id);
                        updateLiveSummary();
                        showFeedback('info', `Loaded cached offline roster for ${cached.class_name}.`);
                    }
                });
            }

            if (syncBtn) {
                syncBtn.addEventListener('click', syncAllPending);
            }

            window.addEventListener('online', () => {
                updateNetworkUI();
                syncAllPending();
            });
            window.addEventListener('offline', updateNetworkUI);

            updateNetworkUI();
            updateLiveSummary();
            await refreshPendingUI();
        }
    };
})();
