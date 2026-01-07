$(document).ready(function () {
    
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

    function formatServer(server) {
        if (!server.id) {
            return $('<span><i class="fa-solid fa-server me-2"></i> Select the servers</span>');
        }
        return $(`<span><i class="fa-solid fa-server me-2"></i> ${server.text}</span>`);
    }
    
    $('#serverDropdown').select2({
        placeholder: 'Select the servers',
        allowClear: true,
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
    
    const currentPath = window.location.pathname;
    $('.nav-link').each(function () {
        const link = $(this).attr('href');
        if (link === currentPath) {
            $(this).addClass('link-active');
        }
    });

    function showFlashMessage(message, type = "success") {
        const container = getToastContainer();
        const flashBox = document.createElement("div");
        flashBox.className = `toast-message toast-${type}`;
        Object.assign(flashBox.style, {
            backgroundColor: type === "success" ? "#0b6623" : "#b32d2e", 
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
            <span>${message}</span>
            <span style="margin-left: 15px; font-weight: bold; user-select:none;">✖</span>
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
                if (container.contains(flashBox)) container.removeChild(flashBox);
            }, 400);
        }, 4000);
    }

    function showChromeAlert(message = "Please fill in all fields before saving.") {
        const alertBox = document.getElementById("chromeStyleAlert");
        alertBox.innerHTML = `<strong>⚠ Warning:</strong> ${message} <span style="float: right; cursor: pointer;" onclick="hideChromeAlert()">✖</span>`;
        alertBox.style.display = "block";
    }

    function hideChromeAlert() {
        document.getElementById("chromeStyleAlert").style.display = "none";
    }

    function updateCreateButtonState() {
        const button = document.querySelector(".start-replication");
        const rows = document.querySelectorAll("#replicationTable tbody tr");

        let hasValidRows = false;
        let allRowsReadonly = true;

        for (const row of rows) {
            if (row.id === "controlButtonsRow") continue;

            const cells = row.querySelectorAll("td");
            if (cells.length < 6) continue;

            const isDataRow = Array.from(cells).slice(0, 6).some(cell => cell.innerText.trim() !== "");
            if (isDataRow) hasValidRows = true;

            
            for (let i = 0; i < 6; i++) {
                if (cells[i].isContentEditable) {
                    allRowsReadonly = false;
                    break;
                }
            }

            if (!allRowsReadonly) break;
        }

        button.disabled = !(hasValidRows && allRowsReadonly);
    }

    function addRow() {
        const tbody = document.getElementById("replicationTable").getElementsByTagName('tbody')[0];
        const controlRow = document.getElementById("controlButtonsRow");
        let insertIndex = 0;
        for (let i = 0; i < tbody.rows.length; i++) {
            if (tbody.rows[i] === controlRow) {
                insertIndex = i;
                break;
            }
        }
        const newRow = tbody.insertRow(insertIndex);
        for (let i = 0; i < 6; i++) {
            const cell = newRow.insertCell(i);
            if (i === 3) {
                
                cell.innerHTML = `
                    <select class="form-select form-select-sm username-dropdown">
                        <option value="kniti" selected>kniti</option>
                        <option value="supernova">supernova</option>
                    </select>
                `;
            }
            else if (i === 4) {
                cell.contentEditable = "true";
                cell.innerText = "Charlemagne@1";
            } 
            else {
                cell.contentEditable = "true";
                cell.innerText = "";
            }
        }
        const liveCell = newRow.insertCell(6);
        liveCell.innerHTML = `
            <div class="form-check form-switch d-flex justify-content-center">
                <input class="form-check-input live-data-toggle" type="checkbox" role="switch">
            </div>
        `;
        const actionCell = newRow.insertCell(7);
        actionCell.innerHTML = `
            <button class="btn btn-danger btn-sm" onclick="deleteRow(this)">
                <i class="fas fa-trash"></i>
            </button>
        `;
        updateCreateButtonState();
    }

    async function deleteRow(button) {
        const row = button.closest("tr");
        const cells = row.querySelectorAll("td");
        const dbname = cells[0]?.textContent.trim();
        const replication_name = cells[1]?.textContent.trim();
        const isIncomplete = [...cells].slice(0, 6).some(cell => cell.textContent.trim() === "");
        if (isIncomplete) {
            row.remove();
            updateCreateButtonState();
            showFlashMessage("🗑️ Incomplete row removed.", "info");
            return;
        }
        const data = {
            dbname,
            replication_name,
            machine_ip: cells[2]?.textContent.trim(),
            username: cells[3].querySelector("select")?.value || "",
            password: cells[4]?.textContent.trim(),
            machine_name: cells[5]?.textContent.trim(),
            symbolic_link: cells[6]?.querySelector("input")?.checked || false,
            
        };
        try {
            const response = await fetch('/api/delete_publication', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            const result = await response.json();
            if (result.status === 'success') {
                row.remove();
                updateCreateButtonState();
                showFlashMessage(`✅ Deleted subscription '${data.replication_name}'`, "success");
            } else {
                showFlashMessage("❌ Delete failed on server.", "error");
            }
        } catch (error) {
            console.error('Error deleting subscription:', error);
            showFlashMessage("❌ Error during deletion.", "error");
        }
    }

    function makeRowReadOnly(row) {
        const cells = row.querySelectorAll("td");
        for (let i = 0; i < 6; i++) {
            cells[i].contentEditable = "false";
        }
        const toggle = row.querySelector(".symbolic-toggle");
        if (toggle) toggle.disabled = true;
    }

    async function savePublicationData() {
        const table = document.getElementById("replicationTable");
        const rows = table.querySelectorAll("tbody tr");

        let missingFields = false;
        let savePromises = [];

        for (let row of rows) {
            if (row.id === "controlButtonsRow") continue;

            const cells = row.querySelectorAll("td");
            if (cells.length >= 6) {
                const data = {
                    dbname: cells[0].innerText.trim(),
                    replication_name: cells[1].innerText.trim(),
                    machine_ip: cells[2].innerText.trim(),
                    username: cells[3].querySelector("select")?.value || "",
                    password: cells[4].innerText.trim(),
                    machine_name: cells[5].innerText.trim(),
                    symbolic_link: cells[6]?.querySelector("input")?.checked || false
                };

                if (!data.dbname || !data.replication_name || !data.machine_ip || !data.username || !data.password || !data.machine_name) {
                    missingFields = true;
                    continue;
                }

                savePromises.push(
                    fetch('/api/save_publication', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(data)
                    })
                    .then(res => res.json())
                    .then(result => {
                        if (result.status === 'success') {
                            makeRowReadOnly(row);
                        }
                    })
                    .catch(err => {
                        console.error("Save error:", err);
                        showFlashMessage("❌ Failed to save publication.", "error");
                    })
                );
            }
        }

        if (missingFields) {
            showFlashMessage("⚠️ All fields must be filled before saving.", "error");
            return;
        }

        await Promise.all(savePromises);
        showFlashMessage("✅Row saved successfully.", "success");
        loadPublicationData();  
    }

    function loadPublicationData() {
        $.ajax({
            url: '/api/get_publication',
            method: 'GET',
            dataType: 'json',
            success: function (data) {
                const tbody = $("#replicationTable tbody");
                tbody.empty();
                if (!data || !Array.isArray(data.data)) {
                    console.error('Invalid publication data:', data);
                    showChromeAlert("Error loading publication data.");
                    updateCreateButtonState();
                    return;
                }
                data.data.forEach(replication => {
                    const newRow = $("<tr></tr>");
                    ['dbname', 'replication_name', 'machine_ip', 'username', 'password', 'machine_name'].forEach(key => {
                        let cell;
                        if (key === 'username') {
                            const selectedUser = replication[key]?.toLowerCase() === 'supernova' ? 'supernova' : 'kniti';
                            cell = $('<td></td>').html(`
                                <select class="form-select form-select-sm dropdown-bg-dark text-light" disabled>
                                    <option value="kniti" ${selectedUser === 'kniti' ? 'selected' : ''}>kniti</option>
                                    <option value="supernova" ${selectedUser === 'supernova' ? 'selected' : ''}>supernova</option>
                                </select>
                            `);
                        } else {
                            cell = $("<td></td>").text(replication[key] || "")
                                .attr("contenteditable", "false")
                                .addClass("text-light bg-dark");
                        }
                        newRow.append(cell);
                    });
                    const symbolicCell = $("<td></td>").html(`
                        <div class="form-check form-switch d-flex justify-content-center">
                            <input type="checkbox" class="form-check-input symbolic-toggle" role="switch" ${replication.symbolic_link ? 'checked' : ''} disabled>
                        </div>
                    `);
                    newRow.append(symbolicCell);
                    const actionCell = $(`
                        <td>
                            <button class="btn btn-danger btn-sm" onclick="deleteRow(this)">
                                <i class="fas fa-trash"></i>
                            </button>
                        </td>
                    `);
                    newRow.append(actionCell);
                    tbody.append(newRow);
                });
                addButtonRow();
                updateCreateButtonState();
            },
            error: function (xhr, status, error) {
                console.error('Error loading Publication data:', error);
                showChromeAlert("Failed to fetch Publication data.");
                updateCreateButtonState();
            }
        });
    }

    function addButtonRow() {
        const tbody = $("#replicationTable tbody");
        $("#controlButtonsRow").remove();

        const newRow = $(`
            <tr id="controlButtonsRow">
                <td colspan="8" class="text-center pt-3">
                    <button class="btn btn-outline-primary me-2" onclick="addRow()">
                        <i class="fas fa-plus"></i> 
                    </button>
                    <button class="btn btn-outline-success me-2" onclick="savePublicationData()">
                        <i class="fas fa-save"></i> 
                    </button>
                </td>
            </tr>
        `);
        tbody.append(newRow);
    }

    async function triggerPublicationCreation(event) {
        const btn = event.currentTarget;
        btn.disabled = true;
        const rows = Array.from(document.querySelectorAll("#replicationTable tbody tr"))
            .filter(row => row.id !== "controlButtonsRow");
        const validRows = rows.filter(row => {
            const cells = row.querySelectorAll("td");
            const isReadonly = Array.from(cells).slice(0, 6).every(cell => cell.isContentEditable === false);
            const hasData = Array.from(cells).slice(0, 6).every(cell => cell.innerText.trim() !== "");
            return isReadonly && hasData;
        });
        if (validRows.length === 0) {
            showFlashMessage("No saved rows to create publications.", "error");
            btn.disabled = false;
            return;
        }
        for (let i = 0; i < validRows.length; i++) {
            const row = validRows[i];
            const cells = row.querySelectorAll("td");
            const data = {
                dbname: cells[0].innerText.trim(),
                replication_name: cells[1].innerText.trim(),
                machine_ip: cells[2].innerText.trim(),
                username: cells[3].querySelector("select")?.value || "",
                password: cells[4].innerText.trim(),
                machine_name: cells[5].innerText.trim(),
                symbolic_link: cells[6]?.querySelector("input")?.checked || false
            };
            try {
                const createRes = await fetch("/run-publication-creation", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data),
                });
                const createResult = await createRes.json();
                if (createResult.status !== 'success') {
                    console.error("Creation failed:", data, createResult);
                    showFlashMessage(`❌ Failed to create '${data.replication_name}'.`, "error");
                    continue;
                }
                const deleteRes = await fetch('/api/delete_publication', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                const deleteResult = await deleteRes.json();
                if (deleteResult.status === 'success') {
                    showFlashMessage(`✅ Publication '${data.replication_name}' created successfully.`);
                    row.remove();
                } else {
                    console.error("Deletion after creation failed:", data, deleteResult);
                    showFlashMessage(`❌ Deletion failed for '${data.replication_name}'.`, "error");
                }
            } catch (err) {
                console.error("Error creating publication:", err);
                showFlashMessage(`❌ Error creating '${data.replication_name}'.`, "error");
            }
            if (i < validRows.length - 1) {
                await new Promise(resolve => setTimeout(resolve, 4000));
            }
        }

        btn.disabled = false;
        updateCreateButtonState();
    }

    
    window.addRow = addRow;
    window.deleteRow = deleteRow;
    window.savePublicationData = savePublicationData;
    window.loadPublicationData = loadPublicationData;
    window.hideChromeAlert = hideChromeAlert;
    window.triggerPublicationCreation = triggerPublicationCreation;
    window.showFlashMessage = showFlashMessage;

    loadPublicationData();
    $(".start-replication").on("click", triggerPublicationCreation);
    
});


