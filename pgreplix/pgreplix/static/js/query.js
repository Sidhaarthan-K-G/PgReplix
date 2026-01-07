$(document).ready(function () {
    const currentPath = window.location.pathname;
    $('.nav-link').each(function () {
        setTimeout(() => {
            if ($(this).attr('href') === currentPath) {
            $(this).addClass('link-active');
            }
        }, 0);
    });

    function formatDatabaseOption(state) {
        if (!state.id) {
            return $('<span><i class="fa fa-circle-question me-2"></i> --Select a Database--</span>');
        }
        const icon = $(state.element).data('icon') || 'fa-database';
        return $(`<span><i class="fa ${icon} me-2"></i> ${state.text}</span>`);
    }

    function formatServerOption(server) {
        if (!server.id) {
            return $('<span><i class="fa-solid fa-server me-2"></i> Select the servers</span>');
        }
        return $(`<span><i class="fa-solid fa-server me-2"></i> ${server.text}</span>`);
    }

    function formatFilterOption(state) {
        if (!state.id) {
            return state.text;
        }
        const iconClass = 'fa-clock';
        return $(`<span><i class="fa ${iconClass} me-2"></i> ${state.text}</span>`);
    }

    $('#filterDropdown').select2({
        minimumResultsForSearch: Infinity,
        templateResult: formatFilterOption,
        templateSelection: formatFilterOption,
        width: '100%'
    });

    $('#serverDropdown').select2({
        placeholder: 'Select the servers',
        allowClear: true,
        templateResult: formatServerOption,
        templateSelection: formatServerOption,
        ajax: {
            url: '/api/get_servers',
            dataType: 'json',
            processResults: function (data) {
                return {
                    results: data.map(server => ({
                        id: server.server_id,
                        text: `${server.server_name} - ${server.server_ip}`
                    }))
                };
            }
        }
    });

    $('#databaseDropdown').select2({
        templateResult: formatDatabaseOption,
        templateSelection: formatDatabaseOption,
        minimumResultsForSearch: Infinity,
        width: '100%'
    });

    let selectedServerIP = null;
    let selectedDatabase = null;
    let selectedHours = 24;  

    $('#serverDropdown').on('select2:select', function (e) {
        const selectedText = e.params.data.text;
        selectedServerIP = selectedText.split(' - ')[1].trim();
        selectedDatabase = null;
        $('#databaseDropdown')
            .html('<option value="" selected disabled data-icon="fa-circle-question">--Select a Database--</option>')
            .trigger('change');
        clearTableBody('#queryProcessingTable');
        clearTableBody('#repeatedQueryTable');
        $.ajax({
            url: '/api/get_dbname',
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({ ip: selectedServerIP }),
            success: function (response) {
                let optionsHtml = '<option value="" selected disabled data-icon="fa-circle-question">--Select a Database--</option>';
                if (response.status === 'success' && Array.isArray(response.dbname)) {
                    optionsHtml += `<option value="postgres" data-icon="fa-database">All</option>`;
                    response.dbname.forEach(db => {
                        optionsHtml += `<option value="${db}" data-icon="fa-database">${db}</option>`;
                    });
                } else {
                    optionsHtml = '<option disabled selected data-icon="fa-circle-exclamation">-- No DB Found --</option>';
                }
                $('#databaseDropdown').html(optionsHtml).trigger('change');
            },
            error: function () {
                $('#databaseDropdown').html('<option disabled selected data-icon="fa-circle-exclamation">-- Error loading DBs --</option>').trigger('change');
            }
        });
    })

    $('#databaseDropdown').on('select2:select', function (e) {
        selectedDatabase = e.params.data.id || e.params.data.text;
        const activeTab = $('#tabMenu button.nav-link.active').data('choice');
        if (selectedServerIP && selectedDatabase) {
            if (activeTab === 1) {
                loadQueryProcessingTable(selectedServerIP, selectedDatabase);
            } else if (activeTab === 2) {
                loadRepeatedQueryTable(selectedServerIP, selectedDatabase, selectedHours);  
            }
        }
    });

    $('#tabMenu button').click(function () {
        $('#tabMenu button').removeClass('active').attr('aria-selected', 'false');
        $(this).addClass('active').attr('aria-selected', 'true');
        const choice = $(this).data('choice');
        $('#queryProcessingTable').toggle(choice === 1);
        $('#repeatedQueryTable').toggle(choice === 2);
        if (choice === 2) {
            $('#filterDropdownContainer').show();
        } else {
            $('#filterDropdownContainer').hide();
        }
        if (selectedServerIP && selectedDatabase) {
            if (choice === 1) {
                loadQueryProcessingTable(selectedServerIP, selectedDatabase);
            } else if (choice === 2) {
                loadRepeatedQueryTable(selectedServerIP, selectedDatabase, selectedHours); 
            }
        }
    });

    $('#filterDropdown').on('change', function () {
        const selectedHour = $(this).val();
        selectedHours = selectedHour;  
        if (selectedServerIP && selectedDatabase) {
            loadRepeatedQueryTable(selectedServerIP, selectedDatabase, selectedHours); 
        }
    });

    function showSpinnerInTable(tableSelector, colspan) {
        const tbody = $(`${tableSelector} tbody`);
        tbody.html(`
            <tr>
                <td colspan="${colspan}" class="text-center py-4">
                    <div class="spinner-wrapper">
                        <div class="spinner-border text-light" role="status">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <div class="mt-2 text-white">Loading data...</div>
                    </div>
                </td>
            </tr>
        `);
        tbody[0].offsetHeight;
        requestAnimationFrame(() => {});
    }

    function clearTableBody(tableSelector) {
        $(`${tableSelector} tbody`).empty();
    }

    function loadQueryProcessingTable(serverIP, database) {
        const tableSelector = '#queryProcessingTable';
        const tbody = $(`${tableSelector} tbody`);
        clearTableBody(tableSelector);
        showSpinnerInTable(tableSelector, 5);
        tbody[0].offsetHeight;
        setTimeout(() => {
            $.ajax({
                url: '/api/get_query_processing',
                type: 'POST',
                contentType: 'application/json',
                data: JSON.stringify({ db: database, server_ip: serverIP }),
                success: function (response) {
                    if (response.status === 'success' && Array.isArray(response.data) && response.data.length > 0) {
                        let rows = '';
                        response.data.forEach(item => {
                            rows += `
                                <tr>
                                    <td>${item.pid || ''}</td>
                                    <td>${item.database || ''}</td>
                                    <td>${item.query || ''}</td>
                                    <td>${item.cpu_percent != null ? item.cpu_percent.toFixed(1) : ''}</td>
                                    <td>${item.memory_percent != null ? item.memory_percent.toFixed(1) : ''}</td>
                                </tr>`;
                        });
                        tbody.html(rows);
                    } else {
                        tbody.html(`<tr><td colspan="5" class="text-center violet-text">No query processing data found.</td></tr>`);

                    }
                },
                error: function () {
                    tbody.html(`<tr><td colspan="5" class="text-center violet-text">Error loading query processing data.</td></tr>`);
                }
            });
        }, 100);
    }

    function loadRepeatedQueryTable(serverIP, database) {
        const tableSelector = '#repeatedQueryTable';
        const tbody = $(`${tableSelector} tbody`);
        clearTableBody(tableSelector);
        showSpinnerInTable(tableSelector, 5);
        tbody[0].offsetHeight;
        setTimeout(() => {
            $.ajax({
                url: '/api/get_repeated_query',
                type: 'POST',
                contentType: 'application/json',
                data: JSON.stringify({
                    db: database,
                    ip: serverIP,
                    hours: selectedHours
                }),
                success: function (response) {
                    if (response.status === 'success' && Array.isArray(response.data) && response.data.length > 0) {
                        let rows = '';
                        response.data.forEach(item => {
                            rows += `
                                <tr>
                                    <td>${item.dbname || ''}</td>
                                    <td>${item.query || ''}</td>
                                    <td>${item.repeats || ''}</td>
                                    <td>${item.avg_cpu || ''}</td>
                                    <td>${item.avg_mem || ''}</td>
                                    <td>${item.recorded_at || ''}</td>
                                </tr>`;
                        });
                        tbody.html(rows);
                    } else {
                        tbody.html(`<tr><td colspan="5" class="text-center text-muted violet-text">No repeated query data found.</td></tr>`);
                    }
                },
                error: function () {
                    tbody.html(`<tr><td colspan="5" class="text-center violet-text">Error loading repeated query data.</td></tr>`);
                }
            });
        }, 100);
    }

});
