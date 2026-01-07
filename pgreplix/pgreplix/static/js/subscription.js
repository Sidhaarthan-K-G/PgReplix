$(document).ready(function () {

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

    function showChromeAlert(message) {
        const alertBox = document.getElementById("chromeStyleAlert");
        alertBox.innerHTML = `<strong>⚠ Warning:</strong> ${message} <span style="float: right; cursor: pointer;" onclick="hideChromeAlert()">✖</span>`;
        alertBox.style.display = "block";
        setTimeout(() => hideChromeAlert(), 4000);
    }

    function hideChromeAlert() {
        document.getElementById("chromeStyleAlert").style.display = "none";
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

    function updateCreateButtonState() {
        const button = document.querySelector(".start-replication");
        if (!button) return;

        const rows = document.querySelectorAll("#replicationTable tbody tr");
        let hasValidRows = false;
        let allRowsReadonly = true;

        for (const row of rows) {
            if (row.id === "controlButtonsRow") continue;

            const cells = row.querySelectorAll("td");
            if (cells.length < 6) continue;

            const isDataRow = Array.from(cells).slice(0, 6).some(cell => cell.innerText.trim() !== "");
            if (isDataRow) hasValidRows = true;

            const hasEditable = Array.from(cells).slice(0, 6).some(cell => cell.isContentEditable);
            if (hasEditable) {
                allRowsReadonly = false;
                break;
            }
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
            else if(i===4){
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

        const serverCell = newRow.insertCell(7);
        const selectId = 'serverDropdown_' + Math.random().toString(36).substr(2, 9);
        serverCell.innerHTML = `<select class="form-select form-select-sm server-dropdown" id="${selectId}" style="width: 100%;"></select>`;
        initializeServerDropdown(`#${selectId}`);

        const actionCell = newRow.insertCell(8);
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

        const dbname = cells[0]?.innerText.trim();
        const replication_name = cells[1]?.innerText.trim();

        if (!dbname && !replication_name) {
            row.remove();
            updateCreateButtonState();
            showFlashMessage("🗑️ Empty row removed.", "info");
            return;
        }

        const data = {
            dbname,
            replication_name,
            machine_ip: cells[2]?.innerText.trim(),
            username: cells[3].querySelector("select")?.value || "",
            password: cells[4]?.innerText.trim(),
            machine_name: cells[5]?.innerText.trim(),
            live_data: cells[6]?.querySelector("input")?.checked || false,
            server_ip: cells[7]?.querySelector("select")?.value || ""
        };

        try {
            const response = await fetch('/api/delete_subscription', {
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

        for (let i = 0; i < cells.length; i++) {
            const cell = cells[i];

            if (i === 3 || i === 7) {
                const select = cell.querySelector("select");
                if (select) {
                    select.disabled = true;
                    select.style.backgroundColor = "#2c2c2c";
                    select.style.color = "#ffffff";
                    select.style.border = "1px solid #555";
                }
            } else if (i === 6) {
                const toggle = cell.querySelector("input[type='checkbox']");
                if (toggle) {
                    toggle.disabled = true;
                    toggle.checked = false;
                    cell.style.opacity = 0.3;
                }
            } else if (i < 6) {
                cell.contentEditable = "false";
            }

            cell.style.color = "#ffffff";
        }
    }

    async function saveSubscriptionData() {
        const rows = document.querySelectorAll("#replicationTable tbody tr");
        let savePromises = [];
        let hasError = false;

        for (const row of rows) {
            if (row.id === "controlButtonsRow") continue;

            const cells = row.querySelectorAll("td");

            const data = {
                dbname: cells[0]?.innerText.trim(),
                replication_name: cells[1]?.innerText.trim(),
                machine_ip: cells[2]?.innerText.trim(),
                username: cells[3].querySelector("select")?.value || "",
                password: cells[4]?.innerText.trim(),
                machine_name: cells[5]?.innerText.trim(),
                live_data: cells[6]?.querySelector("input")?.checked || false,
                server_ip: cells[7]?.querySelector("select")?.value || ""
            };

            const isReadOnly = Array.from(cells).slice(0, 6).every(td => td.contentEditable === "false");
            if (isReadOnly) continue;

            const requiredFields = ['dbname', 'replication_name', 'machine_ip', 'username', 'password', 'machine_name'];
            const missingField = requiredFields.find(key => !data[key] || data[key].trim() === "");
            const serverMissing = !data.server_ip;

            if (missingField || serverMissing) {
                if (serverMissing) {
                    showFlashMessage("⚠️ Please select a server.", "error");
                } else {
                    showFlashMessage("⚠️ All fields must be filled.", "error");
                }
                hasError = true;
                continue;
            }

            savePromises.push(
                fetch('/api/save_subscription', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                })
                .then(res => res.json())
                .then(result => {
                    if (result.status === 'success') {
                        makeRowReadOnly(row);
                        updateCreateButtonState();  
                    } else {
                        showFlashMessage(`❌ Save failed for '${data.replication_name}'`, "error");
                        hasError = true;
                    }
                })
                .catch(err => {
                    console.error("Save error:", err);
                    showFlashMessage("❌ Failed to save subscription.", "error");
                    hasError = true;
                })
            );
        }

        if (savePromises.length === 0 && !hasError) {
            return; 
        }

        await Promise.all(savePromises);

        if (!hasError) {
            showFlashMessage("✅ Row(s) saved successfully.", "success");
            loadSubscriptionData();
        }
    }

    function loadSubscriptionData() {
        $.ajax({
            url: '/api/get_subscription',
            method: 'GET',
            dataType: 'json',
            success: function (data) {
                const tbody = $("#replicationTable tbody");
                tbody.empty();

                if (!data || !Array.isArray(data.data)) {
                    showFlashMessage("❌ Error loading subscription data.", "error");
                    return;
                }

                data.data.forEach(item => {
                    const row = $("<tr></tr>");

                    ['dbname', 'replication_name', 'machine_ip', 'username', 'password', 'machine_name'].forEach(key => {
                        let cell;

                        if (key === 'username') {
                            const selectedUser = item[key]?.toLowerCase() === 'supernova' ? 'supernova' : 'kniti';
                            cell = $(`
                                <td>
                                    <select class="form-select form-select-sm username-dropdown" disabled>
                                        <option value="kniti" ${selectedUser === 'kniti' ? 'selected' : ''}>kniti</option>
                                        <option value="supernova" ${selectedUser === 'supernova' ? 'selected' : ''}>supernova</option>
                                    </select>
                                </td>
                            `);
                        } else {
                            cell = $("<td></td>").text(item[key] || "").attr("contenteditable", "false");
                        }

                        row.append(cell);
                    });

                    const toggle = $("<td></td>").html(`
                        <div class="form-check form-switch d-flex justify-content-center">
                            <input type="checkbox" class="form-check-input live-data-toggle" role="switch" ${item.live_data ? "checked" : ""} disabled>
                        </div>
                    `);
                    row.append(toggle);

                    const serverCell = $("<td></td>").html(`
                        <select class="form-select form-select-sm server-dropdown" disabled>
                            <option selected>${item.server_ip}</option>
                        </select>
                    `);
                    row.append(serverCell);

                    const actions = $(`
                        <td>
                            <button class="btn btn-danger btn-sm" onclick="deleteRow(this)">
                                <i class="fas fa-trash"></i>
                            </button>
                        </td>
                    `);
                    row.append(actions);

                    tbody.append(row);
                });

                addButtonRow();
                updateCreateButtonState();
            },
            error: function () {
                showFlashMessage("❌ Failed to fetch subscription data.", "error");
            }
        });
    }

    function addButtonRow() {
        const tbody = $("#replicationTable tbody");
        $("#controlButtonsRow").remove();
        const row = $(`
            <tr id="controlButtonsRow">
                <td colspan="9" class="text-center pt-3">
                    <button class="btn btn-outline-primary me-2" onclick="addRow()"><i class="fas fa-plus"></i></button>
                    <button class="btn btn-outline-success me-2" onclick="saveSubscriptionData()"><i class="fas fa-save"></i></button>
                </td>
            </tr>
        `);
        tbody.append(row);
    }

    async function triggerSubscriptionCreation(event) {
        const btn = event.currentTarget;
        const rows = Array.from(document.querySelectorAll("#replicationTable tbody tr")).filter(row => row.id !== "controlButtonsRow");

        const validRows = rows.filter(row => {
            const cells = row.querySelectorAll("td");
            const allFilled = Array.from(cells).slice(0, 6).every(cell => cell.innerText.trim() !== "");
            return allFilled;
        });

        if (validRows.length === 0) {
            showFlashMessage("❗ No valid rows to process.", "error");
            return;
        }

        btn.disabled = true;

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
                live_data: cells[6]?.querySelector("input")?.checked || false,
                server_ip: cells[7]?.querySelector("select")?.value || ""
            };

            try {
                const res = await fetch("/run-subscription-creation", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });

                const result = await res.json();
                if (result.status !== "success") {
                    showFlashMessage(`❌ Failed to create '${data.replication_name}'.`, "error");
                    continue;
                }

                const delRes = await fetch("/api/delete_subscription", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(data)
                });

                const delResult = await delRes.json();
                if (delResult.status === "success") {
                    showFlashMessage(`✅ Subscription '${data.replication_name}' created.`, "success");
                    row.remove();
                } else {
                    showFlashMessage(`❌ Deletion failed for '${data.replication_name}'.`, "error");
                }
            } catch (error) {
                console.error(error);
                showFlashMessage(`❌ Error creating '${data.replication_name}'.`, "error");
            }

            if (i < validRows.length - 1) {
                await new Promise(resolve => setTimeout(resolve, 4000));
            }
        }

        updateCreateButtonState();
    }


    window.addRow = addRow;
    window.deleteRow = deleteRow;
    window.saveSubscriptionData = saveSubscriptionData;
    window.loadSubscriptionData = loadSubscriptionData;
    window.triggerSubscriptionCreation = triggerSubscriptionCreation;
    window.hideChromeAlert = hideChromeAlert;
    loadSubscriptionData();
    updateCreateButtonState();  
    $(".start-replication").on("click", triggerSubscriptionCreation);

});
