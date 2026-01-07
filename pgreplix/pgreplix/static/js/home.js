$(document).ready(function () {

    var replicationDetailsId = [];

    $("#createReplicationBtn").prop("disabled", true);

    const currentPath = window.location.pathname;
    $('.nav-link').each(function () {
        const link = $(this).attr('href');
        if (link === currentPath) {
            $(this).addClass('link-active');
        }
    });

    function getToastContainer() {
        let container = document.getElementById("flashMessageContainer");
        if (!container) {
            container = document.createElement("div");
            container.id = "flashMessageContainer";
            Object.assign(container.style, {
                position: "fixed",
                top: "1rem",
                right: "1rem",
                zIndex: 9999,
                display: "flex",
                flexDirection: "column",
                gap: "10px",
                maxWidth: "320px",
                fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
            });
            document.body.appendChild(container);
        }
        return container;
    }

    function showToast(message, type = "success") {
        const container = getToastContainer();
        const COLORS = {
            success: "#0b6623",
            error: "#b32d2e",
            info: "#234E70",
            warning: "#ff9900"
        };
        const ICONS = {
            success: "✅",
            error: "❌",
            info: "ℹ️",
            warning: "⚠️"
        };

        const flashBox = document.createElement("div");
        flashBox.className = `toast-message toast-${type}`;
        Object.assign(flashBox.style, {
            backgroundColor: COLORS[type] || COLORS.success,
            color: "white",
            padding: "12px 18px",
            borderRadius: "6px",
            boxShadow: "0 3px 8px rgba(0,0,0,0.15)",
            opacity: "0",
            transform: "translateX(100%)",
            transition: "opacity 0.4s ease, transform 0.4s ease",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontWeight: "600",
            fontSize: "14px",
        });

        flashBox.innerHTML = `
            <span>${ICONS[type] || ICONS.success} ${message}</span>
            <span style="margin-left: 15px; font-weight: bold; user-select: none;">✖</span>
        `;

        flashBox.onclick = () => {
            flashBox.style.opacity = "0";
            flashBox.style.transform = "translateX(100%)";
            setTimeout(() => container.removeChild(flashBox), 400);
        };

        container.appendChild(flashBox);
        requestAnimationFrame(() => {
            flashBox.style.opacity = "1";
            flashBox.style.transform = "translateX(0)";
        });

        setTimeout(() => {
            flashBox.style.opacity = "0";
            flashBox.style.transform = "translateX(100%)";
            setTimeout(() => {
                if (flashBox.parentNode === container) {
                    container.removeChild(flashBox);
                }
            }, 400);
        }, 4000);
    }

    function formatServer(server) {
        if (!server.id) {
            return $('<span><i class="fa-solid fa-server me-2"></i> Select the servers</span>');
        }
        return $(`<span><i class="fa-solid fa-server me-2"></i> ${server.text}</span>`);
    }

    function initializeServerDropdown(selector) {
        $(selector).select2({
            placeholder: 'Select the servers',
            allowClear: true,
            width: '100%',
            templateResult: formatServer,
            templateSelection: formatServer,
            ajax: {
                url: '/api/get_servers',
                dataType: 'json',
                processResults: function (data) {
                    return {
                        results: data.map(server => ({
                            id: server.server_ip,
                            text: `${server.server_name} - ${server.server_ip}`
                        }))
                    };
                }
            }
        });
    }

    function addRow() {
        const table = document.getElementById("replicationTable").getElementsByTagName('tbody')[0];
        const newRow = table.insertRow(table.rows.length - 1);

        for (let i = 0; i < 9; i++) {
            const cell = newRow.insertCell(i);

            if (i === 3) {
                cell.innerHTML = `
                    <select class="form-select form-select-sm username-dropdown">
                        <option value="kniti" selected>kniti</option>
                        <option value="supernova">supernova</option>
                    </select>`;
            } else if (i === 4) {
                cell.contentEditable = "true";
                cell.innerText = "Charlemagne@1";
            } else if (i === 7) {
                cell.contentEditable = "true";
                cell.innerText = "0";
            } else if (i === 8) {
                const selectId = 'serverDropdown_' + Math.random().toString(36).substr(2, 9);
                cell.innerHTML = `<select class="form-select form-select-sm server-dropdown" id="${selectId}" style="width: 100%;"></select>`;
                initializeServerDropdown(`#${selectId}`);
            } else {
                cell.contentEditable = "true";
                cell.innerText = "";
            }
        }

        newRow.insertCell(9).innerHTML = `
            <div class="form-check form-switch d-flex justify-content-center">
                <input class="form-check-input live-toggle" type="checkbox" role="switch">
            </div>`;

        newRow.insertCell(10).innerHTML = `
            <div class="form-check form-switch d-flex justify-content-center">
                <input class="form-check-input symbolic-toggle" type="checkbox" role="switch">
            </div>`;

        newRow.insertCell(11).innerHTML = `
            <button class="btn btn-danger btn-sm">
                <i class="fas fa-trash"></i>
            </button>`;
    }

    async function saveReplicationData() {
        const table = document.getElementById("replicationTable");
        const rows = table.querySelectorAll("tbody tr");
        let rowsSaved = 0;
        let savePromises = [];

        $("#saveBtn").prop("disabled", true);

        for (let row of rows) {
            if (row.id === "controlButtonsRow") continue;

            const cells = row.querySelectorAll("td");
            if (cells.length >= 11) {
                const progressValue = cells[7].innerText.trim();

                const data = {
                    dbname: cells[0].innerText.trim(),
                    replication_name: cells[1].innerText.trim(),
                    machine_ip: cells[2].innerText.trim(),
                    username: cells[3].querySelector("select")?.value || "",
                    password: cells[4].innerText.trim(),
                    machine_name: cells[5].innerText.trim(),
                    db_version: cells[6].innerText.trim(),
                    progress: progressValue,
                    server_ip: cells[8].querySelector("select")?.value || "",
                    live_data: cells[9]?.querySelector("input")?.checked || false,
                    symbolic_link: cells[10]?.querySelector("input")?.checked || false
                };

                const isComplete = Object.values(data).slice(0, 8).every(val => val !== "");

                if (!data.server_ip) {
                    row.style.backgroundColor = "#552222";
                    row.style.color = "white";
                    showToast("Please select a server.", "warning");
                    continue;
                }

                if (!isComplete) {
                    row.style.backgroundColor = "#552222";
                    row.style.color = "white";
                    showToast("All fields must be filled before saving.", "error");
                    continue;
                }

                savePromises.push(
                    fetch('/api/save_replication', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(data)
                    })
                        .then(res => res.json())
                        .then(result => {
                            if (result.status === 'success') {
                                makeRowReadOnly(row);
                                row.classList.add("saved");
                                rowsSaved++;
                            } else {
                                showToast("Save failed for a row.", "error");
                            }
                        })
                        .catch(err => {
                            console.error("Save error:", err);
                            showToast("Failed to save replication.", "error");
                        })
                );
            }
        }

        await Promise.all(savePromises);

        const savedRows = table.querySelectorAll("tbody tr.saved");
        if (savedRows.length > 0) {
            showToast("Saved successfully");
            $("#createReplicationBtn").prop("disabled", false);
        } else {
            $("#createReplicationBtn").prop("disabled", true);
        }

        $("#saveBtn").prop("disabled", false);

        if (rowsSaved > 0) loadReplicationData();
    }

    function makeRowReadOnly(row) {
        const cells = row.querySelectorAll("td");
        for (let i = 0; i < cells.length; i++) {
            const cell = cells[i];

            if (i === 3 || i === 8) {
                const select = cell.querySelector("select");
                if (select) {
                    $(select).prop("disabled", true);
                }
            } else if (i === 9 || i === 10) {
                const checkbox = cell.querySelector("input[type='checkbox']");
                if (checkbox) checkbox.disabled = true;
            } else if (i < 9) {
                cell.contentEditable = "false";
            }

            cell.style.color = "#ffffff";
        }
    }

    function addButtonRow() {
        const tbody = $("#replicationTable tbody");
        $("#controlButtonsRow").remove();
        const newRow = $(`
            <tr id="controlButtonsRow">
                <td colspan="12" class="text-center pt-3">
                    <button class="btn btn-outline-primary me-2" id="addRowBtn"><i class="fas fa-plus"></i></button>
                    <button class="btn btn-outline-success me-2" id="saveBtn"><i class="fas fa-save"></i></button>
                </td>
            </tr>
        `);
        tbody.append(newRow);
    }

    async function loadReplicationData() {
        try {
            await $.ajax({
                url: '/api/get_replication',
                method: 'GET',
                dataType: 'json',
                success: function (data) {
                    const tbody = $("#replicationTable tbody");
                    tbody.empty();

                    data.data.forEach(replication => {
                        replicationDetailsId.push(replication["id"]);
                        const newRow = $("<tr class='saved'></tr>");
                        const keys = ['dbname', 'replication_name', 'machine_ip', 'username', 'password', 'machine_name', 'db_version', 'progress', 'server_ip'];

                        keys.forEach((key, i) => {
                            let cell;

                            if (key === 'username') {
                                const selectedUser = replication[key] === 'supernova' ? 'supernova' : 'kniti';
                                cell = $(`
                                    <td>
                                        <select class="form-select form-select-sm username-dropdown" disabled>
                                            <option value="kniti" ${selectedUser === 'kniti' ? 'selected' : ''}>kniti</option>
                                            <option value="supernova" ${selectedUser === 'supernova' ? 'selected' : ''}>supernova</option>
                                        </select>
                                    </td>
                                `);
                            }
                            else if (key === 'server_ip') {
                                cell = $(`<td><select disabled class="form-select form-select-sm"><option>${replication[key]}</option></select></td>`);
                            } else if (key === 'progress') {
                                cell = $(`<td id=${replication["id"]}></td>`).text(replication[key] || "").attr("contenteditable", "false");
                            } else {
                                cell = $("<td></td>").text(replication[key] || "").attr("contenteditable", "false");
                            }
                            newRow.append(cell);
                        });

                        newRow.append(`
                            <td><div class="form-check form-switch d-flex justify-content-center">
                                <input type="checkbox" class="form-check-input" role="switch" ${replication.live_data ? 'checked' : ''} disabled>
                            </div></td>
                            <td><div class="form-check form-switch d-flex justify-content-center">
                                <input type="checkbox" class="form-check-input" role="switch" ${replication.symbolic_link ? 'checked' : ''} disabled>
                            </div></td>
                            <td><button class="btn btn-danger btn-sm">
                                <i class="fas fa-trash"></i>
                            </button></td>
                        `);

                        newRow.css("background-color", "#223322");
                        tbody.append(newRow);
                    });

                    addButtonRow();
                    $("#createReplicationBtn").prop("disabled", data.data.length === 0);
                    updateProgressData();
                },
                error: function () {
                    showToast("Failed to fetch replication data.", "error");
                }
            });
        } catch (error) {
            console.error("❌ Unexpected error fetching replication data:", error);
            showToast("Unexpected error occurred while loading replication data.", "error");
        }
    }

    async function updateProgressData() {
        $.ajax({
            url: '/api/update_progress_data',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ replication_ids: replicationDetailsId }),
            success: function (response) {
                const progressData = response.data;

                progressData.forEach(item => {
                    document.getElementById(item.id).textContent = item.progress;
                });

                setTimeout(updateProgressData, 5000);
            },
            error: function (xhr, status, error) {
                console.error("❌ Error updating progress data:", error);
                setTimeout(updateProgressData, 5000);
            }
        });
    }

    async function deleteRow(button) {
        const row = button.closest("tr");
        const cells = row.querySelectorAll("td");

        const data = {
            dbname: cells[0]?.innerText.trim() || "",
            replication_name: cells[1]?.innerText.trim() || "",
            machine_ip: cells[2]?.innerText.trim() || "",
            username: cells[3]?.querySelector("select")?.value || "",
            password: cells[4]?.innerText.trim() || "",
            machine_name: cells[5]?.innerText.trim() || "",
            db_version: cells[6]?.innerText.trim() || "",
            progress: parseInt(cells[7]?.innerText.trim()) || 0,
            server_ip: cells[8]?.querySelector("select")?.value || "",
            live_data: cells[9]?.querySelector("input")?.checked || false,
            symbolic_link: cells[10]?.querySelector("input")?.checked || false
        };

        if (!data.dbname || !data.replication_name) {
            row.remove();
            showToast("Row removed.", "success");
            return;
        }

        try {
            await $.ajax({
                url: '/api/delete_replication',
                method: 'POST',
                contentType: 'application/json',
                data: JSON.stringify(data),
                success: function (response) {
                    if (response.status === 'success') {
                        showToast("Deleted successfully");
                        loadReplicationData();
                    } else {
                        showToast("Delete failed.", "error");
                    }
                },
                error: function (xhr, status, error) {
                    console.error('❌ AJAX error deleting replication:', error);
                    showToast("Failed to delete replication.", "error");
                }
            });
        } catch (err) {
            console.error('❌ Unexpected error deleting replication:', err);
            showToast("Unexpected error occurred.", "error");
        }
    }

    $(document).on('click', '.btn-danger', function () { deleteRow(this); });
    $(document).on('click', '#addRowBtn', function () { addRow(); });
    $(document).on('click', '#saveBtn', function () { saveReplicationData(); });

    loadReplicationData();
    $(document).off('click', '.start-replication').on('click', '.start-replication', function () {
        const table = document.getElementById("replicationTable");

        if (table.querySelectorAll("tbody tr.saved").length === 0) {
            showToast("No saved rows to configure.", "warning");
            return;
        }

        $("#createReplicationBtn").prop("disabled", true);

        async function processNextRow() {
            const savedRows = table.querySelectorAll("tbody tr.saved");

            if (savedRows.length === 0) {
                $("#createReplicationBtn").prop("disabled", false);
                showToast("All replications processed.", "success");
                return;
            }

            const row = savedRows[0];
            const cells = row.querySelectorAll("td");

            const payload = {
                dbname: cells[0].innerText.trim(),
                replication_name: cells[1].innerText.trim(),
                machine_ip: cells[2].innerText.trim(),
                username: cells[3].querySelector("select")?.value || "",
                password: cells[4].innerText.trim(),
                machine_name: cells[5].innerText.trim(),
                db_version: cells[6].innerText.trim(),
                progress: parseInt(cells[7].innerText.trim()) || 0,
                server_ip: cells[8].querySelector("select")?.value || "",
                live_data: cells[9]?.querySelector("input")?.checked || false,
                symbolic_link: cells[10]?.querySelector("input")?.checked || false
            };

            try {
                await new Promise((resolve) => {
                    $.ajax({
                        url: '/run-replication-configuration',
                        method: 'POST',
                        contentType: 'application/json',
                        data: JSON.stringify(payload),
                        success: async function (response) {
                            let updatedProgress = null;

                            if (response.status === 'success') {
                                const updatedRow = response.updated.find(r => r.replication_name === payload.replication_name);
                                if (updatedRow && updatedRow.progress !== undefined) {
                                    updatedProgress = parseInt(updatedRow.progress);
                                    cells[7].innerText = updatedProgress;
                                }

                                showToast(`✅ ${payload.replication_name} completed. Progress: ${updatedProgress ?? '—'}`, "success");

                                if (updatedProgress === 5) {
                                    const deleteRes = await fetch('/api/delete_replication', {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({
                                            dbname: payload.dbname,
                                            replication_name: payload.replication_name
                                        })
                                    });

                                    const deleteResult = await deleteRes.json();
                                    if (deleteResult.status === 'success') {
                                        row.remove();
                                        showToast(`🗑️ Deleted ${payload.replication_name} from UI & DB.`, "success");
                                    } else {
                                        showToast(`⚠️ Deletion failed for ${payload.replication_name}.`, "warning");
                                    }
                                } else {
                                    row.classList.remove("saved");
                                }
                            } else {
                                showToast(`❌ Failed for ${payload.replication_name}`, "error");
                            }

                            resolve();
                        },
                        error: function () {
                            showToast(`❌ Request failed for ${payload.replication_name}`, "error");
                            resolve();
                        }
                    });
                });
            } catch (error) {
                console.error("❌ Unexpected error:", error);
                showToast(`Unexpected error for ${payload.replication_name}`, "error");
            }

            setTimeout(processNextRow, 300);
        }

        processNextRow();
    });

});
